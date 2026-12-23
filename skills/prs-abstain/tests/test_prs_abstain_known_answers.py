"""Known-answer, property and error-path tests for prs-abstain.

Expected values come from hand arithmetic on inputs written in this file, or from a cited source.
None is copied from the skill's output.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("prs_abstain_ka", SKILL / "prs_abstain.py")
pa = importlib.util.module_from_spec(_spec)
sys.modules["prs_abstain_ka"] = pa
_spec.loader.exec_module(pa)

# Ten reference people on the axes of a 4-PC space: five opposite pairs, so the centroid is the
# origin by symmetry. Distances 1,1,1,1,2,2,2,2,3,3: mean 1.8; sample variance
# (4*0.64 + 4*0.04 + 2*1.44)/9 = 5.6/9 = 0.62222, sd 0.788811; threshold 1.8 + 3*0.788811 = 4.166432.
AXES = [(1, 0, 0, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, -1, 0, 0), (0, 0, 2, 0), (0, 0, -2, 0),
        (0, 0, 0, 2), (0, 0, 0, -2), (3, 0, 0, 0), (-3, 0, 0, 0)]
HAND_THRESHOLD = 4.166432

SCORE = ("#pgs_id=PGS999999\n#trait_reported=Height\n#genome_build=GRCh37\n"
         "rsID\tchr_name\tchr_position\teffect_allele\tother_allele\teffect_weight\n")


def _panel(tmp: Path) -> Path:
    p = tmp / "panel.csv"
    rows = [f"R{i},EUR,{','.join(map(str, c))}" for i, c in enumerate(AXES)]
    rows += ["A1,AFR,20,0,0,0", "A2,AFR,21,0,0,0"]
    p.write_text("sample_id,population,PC1,PC2,PC3,PC4\n" + "\n".join(rows) + "\n")
    return p


def _people(tmp: Path, *rows: str) -> Path:
    p = tmp / "people.csv"
    p.write_text("sample_id,population,PC1,PC2,PC3,PC4,n_markers_shared,sex\n" + "\n".join(rows) + "\n")
    return p


def _record(**kw) -> dict:
    return {"pgs_id": "PGS999999", "trait": "Height", "raw_score": 1.0, "percentile": 84.0,
            "z_score": 1.0, "risk_category": "Elevated", "reference_population": "EUR",
            "variants_used": 20, "variants_total": 20, "overlap_fraction": 1.0} | kw


def _score_dir(tmp: Path, weights=None, name="PGS999999.txt", header=SCORE) -> Path:
    d = tmp / "scores"
    d.mkdir(exist_ok=True)
    weights = weights or [0.1] * 20
    body = "".join(f"rs{i + 1}\t{i % 22 + 1}\t{(i + 1) * 1_000_000}\tA\tG\t{w}\n"
                   for i, w in enumerate(weights))
    (d / name).write_text(header + body)
    return d


def _run(tmp: Path, records, people=("P1,EUR,0,0,0,1,400,female",), extra=()):
    res = tmp / "prs.json"
    res.write_text(records if isinstance(records, str) else json.dumps(records))
    out = tmp / "out"
    rc = pa.main(["--reference-panel", str(_panel(tmp)), "--individuals", str(_people(tmp, *people)),
                  "--prs-results", str(res), "--output", str(out), "--no-figures", "--no-pdf",
                  *map(str, extra)])
    result = json.loads((out / "result.json").read_text()) if (out / "result.json").exists() else None
    return rc, result, out


# ── Threshold and verdict ─────────────────────────────────────────────────────

def test_threshold_matches_hand_arithmetic(tmp_path):
    """Mean + 3 sd over the ten hand-placed people; arithmetic in the AXES comment."""
    rc, result, _ = _run(tmp_path, [_record()])
    assert rc == 0
    assert result["calibration"]["mean"] == pytest.approx(1.8)
    assert result["calibration"]["threshold"] == pytest.approx(HAND_THRESHOLD, abs=1e-4)


@pytest.mark.parametrize("pc1,verdict", [(4.16, "REPORT"), (4.17, "REFUSE_DISTANT")])
def test_verdict_changes_either_side_of_the_hand_threshold(tmp_path, pc1, verdict):
    """4.16 < 4.1664 < 4.17, measured from a centroid at the origin."""
    _, result, _ = _run(tmp_path, [_record()], people=[f"P1,EUR,{pc1},0,0,0,400,female"])
    assert result["decisions"][0]["verdict"] == verdict


def test_distance_uses_all_four_pcs(tmp_path):
    """sqrt(3^2 + 3^2 + 1^2 + 1^2) = sqrt(20) = 4.4721, outside, though PC1/PC2 alone give 4.243
    and each single PC is inside."""
    _, result, _ = _run(tmp_path, [_record()], people=["P1,EUR,3,3,1,1,400,female"])
    assert result["decisions"][0]["distance"] == pytest.approx(4.4721, abs=1e-4)
    assert result["decisions"][0]["verdict"] == "REFUSE_DISTANT"


# ── Released numbers must be numbers ──────────────────────────────────────────

@pytest.mark.parametrize("field,value", [
    ("percentile", "NaN"), ("percentile", "Infinity"), ("percentile", "150"), ("percentile", "-3"),
    ("raw_score", "NaN"), ("z_score", "-Infinity")])
def test_impossible_result_values_are_refused(tmp_path, field, value, capsys):
    """A percentile is a position from 0 to 100 by definition; NaN and infinity are not results.
    Python's json module accepts all of these literals."""
    text = json.dumps([_record(**{field: 12345.0})]).replace("12345.0", value)
    rc, result, _ = _run(tmp_path, text)
    assert rc == 2 and result is None
    assert field in capsys.readouterr().err


@pytest.mark.parametrize("text", ["[]", '{"scores": []}', '{"foo": 1}', "{}"])
def test_results_with_no_scores_are_refused_not_reported_as_reviewed(tmp_path, text, capsys):
    """Nothing was reviewed, so there must be no report that looks like a completed review."""
    rc, result, _ = _run(tmp_path, text)
    assert rc == 2 and result is None
    assert "no " in capsys.readouterr().err.lower()


def test_empty_individuals_file_is_refused(tmp_path):
    rc, result, _ = _run(tmp_path, [_record()], people=[])
    assert rc == 2 and result is None


def test_missing_input_file_is_a_clean_error(tmp_path, capsys):
    rc = pa.main(["--reference-panel", str(_panel(tmp_path)), "--individuals",
                  str(tmp_path / "nope.csv"), "--prs-results", str(tmp_path / "nope.json"),
                  "--output", str(tmp_path / "out")])
    assert rc == 2 and "nope.csv" in capsys.readouterr().err


def test_individuals_without_sample_id_column_is_a_clean_error(tmp_path, capsys):
    people = tmp_path / "p.csv"
    people.write_text("id,PC1,PC2,PC3,PC4,n_markers_shared\nP1,0,0,0,0,400\n")
    res = tmp_path / "r.json"
    res.write_text(json.dumps([_record()]))
    rc = pa.main(["--reference-panel", str(_panel(tmp_path)), "--individuals", str(people),
                  "--prs-results", str(res), "--output", str(tmp_path / "out")])
    assert rc == 2 and "sample_id" in capsys.readouterr().err


def test_score_without_percentile_is_not_described_as_reported(tmp_path):
    """gwas-prs writes percentile null when it has no reference distribution."""
    _, result, out = _run(tmp_path, [_record(percentile=None, z_score=None, risk_category=None)])
    s = result["decisions"][0]["scores"][0]
    assert s["percentile"] is None
    assert "Reported against" not in s["note"]
    assert "no percentile" in s["note"].lower()


@pytest.mark.parametrize("flag", ["--min-weight-coverage", "--min-effective-n", "--ld-window-kb", "--k-sd"])
@pytest.mark.parametrize("value", ["nan", "-1"])
def test_nonsense_threshold_flags_are_refused(tmp_path, flag, value):
    """Every comparison with NaN is false, so a NaN minimum switches its check off."""
    with pytest.raises(SystemExit) as e:
        _run(tmp_path, [_record()], extra=[f"{flag}={value}"])
    assert e.value.code == 2


TWO = ("P1,EUR,0,0,0,1,400,female", "P2,EUR,0,0,1,0,400,male")


@pytest.mark.parametrize("a,b", [((2.1, 84.1), (2.1, 15.9)), ((2.3, 15.9), (1.7, 84.1))])
def test_percentiles_that_contradict_the_raw_scores_are_withheld(tmp_path, a, b):
    """One score against one reference: equal raw scores have equal percentiles, and a higher raw score never
    has a lower percentile, because a percentile is a cumulative distribution."""
    recs = [_record(sample_id=s, raw_score=r, percentile=p, z_score=None) for s, (r, p) in zip(("P1", "P2"), (a, b))]
    _, result, _ = _run(tmp_path, recs, people=TWO)
    for d in result["decisions"]:
        assert d["scores"][0]["percentile"] is None
        assert "contradict" in d["scores"][0]["note"]


def test_consistent_percentiles_are_released(tmp_path):
    """Mean 2.0, sd 0.3: raw 2.3 is z = 1 (84.1) and raw 1.7 is z = -1 (15.9), from the normal table."""
    recs = [_record(sample_id="P1", raw_score=2.3, percentile=84.1), _record(sample_id="P2", raw_score=1.7, percentile=15.9, z_score=-1.0)]
    _, result, _ = _run(tmp_path, recs, people=TWO)
    assert [d["scores"][0]["percentile"] for d in result["decisions"]] == [84.1, 15.9]


# ── Coverage ──────────────────────────────────────────────────────────────────

def test_low_overlap_declared_in_the_results_is_withheld_without_a_genotype(tmp_path):
    """8 of 20 variants is 40%, below the documented 90% floor. The results file says so itself."""
    rec = _record(variants_used=8, variants_total=20, overlap_fraction=0.4)
    _, result, _ = _run(tmp_path, [rec])
    s = result["decisions"][0]["scores"][0]
    assert s["percentile"] is None
    assert "8 of 20" in s["note"]


def test_full_overlap_is_released_with_the_number_unchanged(tmp_path):
    _, result, _ = _run(tmp_path, [_record()], extra=["--scores", _score_dir(tmp_path)])
    assert result["decisions"][0]["scores"][0]["percentile"] == 84.0


def _genotype(tmp: Path, lines: list[str]) -> Path:
    g = tmp / "g.txt"
    g.write_text("# x\n" + "\n".join(lines) + "\n")
    return g


@pytest.mark.parametrize("missing_weight,direction", [(-0.5, "upward"), (0.5, "downward")])
def test_direction_of_missing_weight_bias_follows_its_sign(tmp_path, missing_weight, direction):
    """score = sum(dosage * w). Leaving out a negative term makes the sum larger, not smaller."""
    weights = [0.1] * 19 + [missing_weight]
    geno = _genotype(tmp_path, [f"rs{i + 1}\t1\t{i + 1}\tAG" for i in range(19)] + ["rs20\t1\t20\t--"])
    _, result, _ = _run(tmp_path, [_record()], people=["P1,EUR,0,0,0,1,19,female"],
                        extra=["--scores", _score_dir(tmp_path, weights), "--genotype", geno,
                               "--min-markers", 19, "--genotype-build", "GRCh37"])
    s = result["decisions"][0]["scores"][0]
    assert s["percentile"] is None
    assert s["weight_coverage"] == pytest.approx(1.9 / 2.4, abs=1e-6)
    assert f"biased {direction}" in s["note"]


def test_ancestrydna_two_column_no_call_is_not_coverage(tmp_path):
    """AncestryDNA puts the two alleles in separate columns and writes 0 for a no-call."""
    g = _genotype(tmp_path, ["rsid\tchromosome\tposition\tallele1\tallele2",
                             "rs1\t1\t1\tA\tG", "rs2\t1\t2\tA\tT", "rs3\t1\t3\t0\t0"])
    calls = pa.load_genotype(g)
    assert calls["rs1"] == "AG"
    assert pa._call_usable(calls["rs1"], "A", "G")
    assert not pa._call_usable(calls["rs2"], "A", "G")
    assert not pa._call_usable(calls["rs3"], "A", "G")


@pytest.mark.parametrize("call", ["A-", "-A", "A0"])
def test_half_call_is_not_coverage(call):
    """One allele unread means the dosage (0, 1 or 2) is unknown."""
    assert not pa._call_usable(call, "A", "G")


# ── Applicability ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("trait,sex", [
    ("Polycystic ovary syndrome", "female"), ("Endometriosis", "female"),
    ("Age at menarche", "female"), ("Preeclampsia", "female"), ("Uterus cancer", "female"),
    ("Benign prostatic hyperplasia", "male"), ("Testis cancer", "male"), ("Erectile dysfunction", "male")])
def test_single_sex_traits_are_withheld_from_the_other_sex(trait, sex):
    """Trait names as in the Experimental Factor Ontology; each concerns an organ or process that
    only one sex has."""
    other = {"female": "male", "male": "female"}[sex]
    assert pa.check_applicability({"trait": trait}, sex).applicable
    assert not pa.check_applicability({"trait": trait}, other).applicable
    assert not pa.check_applicability({"trait": trait}, None).applicable


@pytest.mark.parametrize("trait", ["Type 2 diabetes", "Coronary artery disease", "Height",
                                   "Schizophrenia", "Body mass index", "Atrial fibrillation"])
def test_common_traits_stay_applicable_to_everyone(trait):
    assert all(pa.check_applicability({"trait": trait}, s).applicable for s in ("male", "female", None))


def test_trait_in_the_scoring_file_also_counts(tmp_path):
    """The results file mislabels a prostate score; the scoring file's header names the trait."""
    d = _score_dir(tmp_path, header=SCORE.replace("Height", "Prostate cancer"))
    _, result, _ = _run(tmp_path, [_record(trait="Cancer")], extra=["--scores", d])
    assert result["decisions"][0]["scores"][0]["percentile"] is None


def test_declared_ancestry_that_conflicts_with_the_coordinates_is_flagged(tmp_path):
    """Declared AFR but sitting at the EUR centroid: a sample swap or a wrong projection."""
    _, result, _ = _run(tmp_path, [_record()], people=["P1,AFR,0,0,0,1,400,female"])
    s = result["decisions"][0]["scores"][0]
    assert any("declared" in c.lower() and "AFR" in c for c in s["caveats"])


# ── Scoring files ─────────────────────────────────────────────────────────────

def test_two_files_for_one_score_are_refused(tmp_path, capsys):
    """The Catalog ships each score in two builds. Keeping whichever loads last would check the
    build and weights of a file the result may not have come from."""
    _score_dir(tmp_path)
    d = _score_dir(tmp_path, name="PGS999999_b38.txt", header=SCORE.replace("GRCh37", "GRCh38"))
    rc, result, _ = _run(tmp_path, [_record()], extra=["--scores", d, "--genotype-build", "GRCh38"])
    assert rc == 2 and result is None
    assert "PGS999999" in capsys.readouterr().err


def test_gzipped_catalog_download_is_read(tmp_path):
    """The PGS Catalog distributes scoring files as .txt.gz."""
    d = _score_dir(tmp_path)
    plain = d / "PGS999999.txt"
    with gzip.open(d / "PGS999999.txt.gz", "wt") as fh:
        fh.write(plain.read_text())
    plain.unlink()
    assert len(pa.load_score_definitions(d)["PGS999999"].variants) == 20


# ── What the reader is told ───────────────────────────────────────────────────

def test_clinician_report_never_says_released_when_nothing_was(tmp_path):
    """The demo withholds all 18 percentiles, so the reader must not be told one was released."""
    out = tmp_path / "demo"
    assert pa.main(["--demo", "--output", str(out), "--no-figures", "--no-pdf"]) == 0
    text = (out / "report_clinician.md").read_text()
    row = next(l for l in text.splitlines() if l.startswith("| EUR_001 |"))
    assert row.rstrip().endswith("| 0 | 6 |")
    assert "Result released" not in text
    assert "always valid" not in text


def test_reports_do_not_leak_input_paths(tmp_path):
    """AGENTS.md, Code Style: reports and result.json must not hold an input's absolute path."""
    _, _, out = _run(tmp_path, [_record()])
    for name in ("report.md", "report_clinician.md", "report_technical.md", "result.json"):
        assert str(tmp_path) not in (out / name).read_text(), name


def test_checksums_cover_and_match_the_outputs(tmp_path):
    _, _, out = _run(tmp_path, [_record()])
    lines = (out / "reproducibility" / "checksums.sha256").read_text().splitlines()
    named = {}
    for line in lines:
        digest, name = line.split(maxsplit=1)
        named[name] = digest
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    assert {"report.md", "result.json", "tables/gated_scores.csv"} <= set(named)


def test_gated_table_agrees_with_result_json(tmp_path):
    _, result, out = _run(tmp_path, [_record()], people=["P1,EUR,9,0,0,0,400,female"])
    rows = list(csv.DictReader((out / "tables" / "gated_scores.csv").open()))
    assert rows[0]["percentile"] == "" and result["decisions"][0]["scores"][0]["percentile"] is None
    assert float(rows[0]["raw_score"]) == 1.0


# ── Properties ────────────────────────────────────────────────────────────────

coord = st.floats(-50, 50) | st.sampled_from([math.nan, math.inf, -math.inf])


@settings(deadline=None)
@given(pcs=st.lists(coord, min_size=4, max_size=4), n=st.none() | st.integers(0, 500))
@example(pcs=[math.nan, 0, 0, 0], n=400)
def test_report_requires_markers_and_a_finite_distance_inside_the_threshold(pcs, n):
    panel = [pa.Individual(f"R{i}", "EUR", list(map(float, c)), None) for i, c in enumerate(AXES)]
    cal = pa.calibrate(panel, "EUR")
    verdict = pa.decide(pa.Individual("P", None, pcs, n), cal).verdict
    inside = all(map(math.isfinite, pcs)) and math.dist(pcs, (0, 0, 0, 0)) <= cal.threshold
    assert (verdict == "REPORT") == (inside and n is not None and n >= 30)


@settings(deadline=None)
@given(calls=st.lists(st.sampled_from(["AA", "AG", "GG", "TC", "--", "A-", "AT", "00", ""]),
                      min_size=1, max_size=15),
       weights=st.lists(st.floats(-2, 2), min_size=15, max_size=15))
def test_coverage_is_a_fraction_and_ignores_variant_order(calls, weights):
    variants = [{"rsid": f"rs{i}", "effect_allele": "A", "other_allele": "G", "weight": weights[i]}
                for i in range(len(calls))]
    geno = {f"rs{i}": c for i, c in enumerate(calls)}
    a = pa.audit_score(pa.ScoreDefinition("X", "t", None, variants), geno)
    b = pa.audit_score(pa.ScoreDefinition("X", "t", None, variants[::-1]), geno)
    assert 0 <= a.weight_coverage <= 1 + 1e-9
    assert a.weight_coverage == pytest.approx(b.weight_coverage, abs=1e-6)


# ── Found by the agent evals: sentences that were not true of the run ─────────

def test_report_does_not_mention_a_genotype_file_that_was_not_supplied(tmp_path):
    _, _, out = _run(tmp_path, [_record()], extra=["--scores", _score_dir(tmp_path)])
    text = (out / "report_clinician.md").read_text()
    assert "bound to one person" not in text
    assert "No genotype file was supplied" in text


def test_blank_marker_count_is_not_called_too_few_markers(tmp_path):
    """Nothing was entered for this person, so nothing is known about how many markers were read."""
    _, result, out = _run(tmp_path, [_record()], people=["P1,,,,,,,female"])
    assert result["decisions"][0]["verdict"] == "REFUSE_UNDETERMINABLE"
    assert result["decisions"][0]["cause"] == "markers_not_stated"
    assert "Too few ancestry markers" not in (out / "report_clinician.md").read_text()
