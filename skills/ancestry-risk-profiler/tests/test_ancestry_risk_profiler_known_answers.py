"""Known answers for ancestry-risk-profiler.

Where the expected values come from:

- Odds ratios and risk alleles: the bundled `data/ancestry_risk_associations.json`, whose own
  sources are listed in `data/PROVENANCE.md`. Three risk alleles were corrected in v1.5.0 against
  outside sources, and those three are pinned here:
  * rs13266634 (SLC30A8): risk allele C. Xu et al. 2018 Med Sci Monit meta-analysis
    (https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6167413/): contrast "C vs T", OR 1.23 (1.17-1.28).
  * rs1552224 (ARAP1/CENTD2): risk allele A, RAF 0.88, OR 1.14, and
  * rs8042680 (PRC1): risk allele A, RAF 0.22, OR 1.07 — DIAGRAM T2D locus table
    (https://pmc.ncbi.nlm.nih.gov/articles/PMC4070012/table/T1).
- rs1800497 has alleles C/T, with T the Taq1A A1 allele (dbSNP; SNPedia Rs1800497). Consumer files
  have reported it in both orientations, so the stored "A" is left alone and documented.
- Arithmetic: a log-additive model, so the combined OR is the product of each carried allele's OR.
  Each expected product is written out in the test.
- Wright Fst: Fst = var(p) / (p̄(1 - p̄)) over the five super-population frequencies, as in the code
  docstring; the hand value is written out where it is used.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
import ancestry_risk_profiler as arp  # noqa: E402

SCRIPT = SKILL / "ancestry_risk_profiler.py"
ASSOCIATIONS = arp.load_associations(arp.DATA_DIR / "ancestry_risk_associations.json")
PANEL = arp.load_aisnp_panel(arp.DATA_DIR / "aisnp_panel.csv")


def risks(genotypes: dict[str, str], ancestry: str) -> dict[str, arp.DiseaseRisk]:
    return {r.disease: r for r in arp.compute_disease_risks(genotypes, ancestry, ASSOCIATIONS)}


def write_23andme(path: Path, genotypes: dict[str, str]) -> Path:
    lines = ["# rsid\tchromosome\tposition\tgenotype"]
    lines += [f"{rsid}\t1\t{1000 + i}\t{gt}" for i, (rsid, gt) in enumerate(genotypes.items())]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          timeout=180, check=False)


# ── Risk alleles that were counted the wrong way round ───────────────────────


@pytest.mark.parametrize("rsid, allele, other", [("rs13266634", "C", "T"), ("rs1552224", "A", "C"),
                                                 ("rs8042680", "A", "C")])
def test_published_risk_allele_is_the_one_counted(rsid: str, allele: str, other: str) -> None:
    """Before v1.5.0 the other allele was stored, so a homozygous carrier scored nothing."""
    stored = {a["risk_allele"] for a in ASSOCIATIONS["associations"] if a["rsid"] == rsid}
    assert stored == {allele}
    carrier = risks({rsid: allele * 2}, "SAS")
    assert "Type 2 Diabetes" in carrier
    assert carrier["Type 2 Diabetes"].n_variants == 1
    assert risks({rsid: other * 2}, "SAS") == {}


def test_homozygous_slc30a8_carrier_scores_the_square_of_the_or() -> None:
    """SAS OR 1.17 per allele, two copies: 1.17 * 1.17 = 1.3689."""
    risk = risks({"rs13266634": "CC"}, "SAS")["Type 2 Diabetes"]
    assert risk.combined_or == pytest.approx(1.369, abs=0.001)
    assert risk.or_eur_combined == pytest.approx(1.15 ** 2, abs=0.001)


def test_every_risk_allele_is_one_of_the_variant_alleles_in_the_panel() -> None:
    """A letter that the variant does not have can never match, so the locus silently vanishes."""
    unknown = []
    for assoc in ASSOCIATIONS["associations"]:
        alleles = PANEL.get(assoc["rsid"])
        if alleles is None:
            continue
        if assoc["risk_allele"] not in {alleles["ref"], alleles["alt"]}:
            unknown.append((assoc["rsid"], assoc["risk_allele"], alleles["ref"], alleles["alt"]))
    assert unknown == [], f"risk allele is not an allele of the variant: {unknown}"


def test_rs1800497_orientation_is_documented_not_silently_assumed() -> None:
    """Alleles are C/T (A1 = T), but consumer files have used the A/G orientation.

    The entry keeps "A"; PROVENANCE.md must say so, because nothing in the code flips strands.
    """
    stored = {a["risk_allele"] for a in ASSOCIATIONS["associations"] if a["rsid"] == "rs1800497"}
    provenance = (arp.DATA_DIR / "PROVENANCE.md").read_text(encoding="utf-8")
    assert stored == {"A"}
    assert "rs1800497" in provenance and "orientation" in provenance


# ── Genotypes that were not fully read ───────────────────────────────────────


@pytest.mark.parametrize("genotype", ["T-", "-T", "--", "T", "", "TTT", "II", "DD", "0/1", "tt"])
def test_only_two_read_bases_count_as_a_genotype(genotype: str) -> None:
    assert arp.is_called(genotype) is (genotype == "tt")  # case is normalised, length and bases are not


def test_half_call_is_not_counted_as_one_copy() -> None:
    """A half call leaves the second copy unknown, so the number of risk alleles is unknown."""
    assert risks({"rs7903146": "T-"}, "SAS") == {}
    assert arp.usable_genotypes({"rs7903146": "T-", "rs13266634": "CC"}) == (
        {"rs13266634": "CC"}, ["rs7903146"]
    )


def test_half_called_aims_do_not_count_toward_coverage() -> None:
    """Thirty half calls at real AIMs used to pass the coverage gate and then skew the likelihood."""
    aims = [rsid for rsid, info in PANEL.items() if arp.is_aim(info)]
    genotypes = {rsid: f"{PANEL[rsid]['alt']}-" for rsid in aims}
    panel = dict(PANEL)
    # Pad with copies of a real AIM so the gate would be met if half calls counted.
    for i in range(arp.MIN_AIM_COVERAGE):
        key = f"rsPAD{i}"
        panel[key] = PANEL[aims[0]]
        genotypes[key] = f"{PANEL[aims[0]]['alt']}-"
    with pytest.raises(arp.InsufficientCoverageError):
        arp.infer_ancestry(genotypes, panel)


# ── Ancestry inference ───────────────────────────────────────────────────────


def test_coverage_gate_names_the_flag_that_unblocks_it() -> None:
    with pytest.raises(arp.InsufficientCoverageError, match="--ancestry"):
        arp.infer_ancestry({"rs1426654": "AA"}, PANEL)


def test_user_supplied_ancestry_is_not_presented_as_an_estimate(tmp_path: Path) -> None:
    result = arp.infer_ancestry({}, PANEL, ancestry_override="sas")
    assert result == {
        "inferred_ancestry": "SAS", "confidence": "user-supplied",
        "scores": {p: 0.0 for p in arp.SUPERPOPULATIONS},
        "posterior": {p: (1.0 if p == "SAS" else 0.0) for p in arp.SUPERPOPULATIONS},
        "aisnp_coverage": 0, "aisnp_low_fst_hits": 0, "aim_fst_floor": arp.MIN_AIM_FST,
        "overridden": True,
    }
    arp.generate_report([], result, tmp_path / "o", coverage_summary=None)
    text = (tmp_path / "o" / "ancestry_risk_report.md").read_text(encoding="utf-8")
    assert "No ancestry inference was performed" in text


def test_fst_of_slc24a5_clears_the_floor_and_a_flat_marker_does_not() -> None:
    """rs1426654 frequencies 0.07/0.63/0.01/0.99/0.97: p̄ = 0.534, var = 0.17943, Fst = 0.17943/0.24884 = 0.721."""
    assert arp.marker_fst(PANEL["rs1426654"]) == pytest.approx(0.721, abs=0.001)
    assert arp.wright_fst([0.4] * 5) == 0.0
    assert arp.wright_fst([1.0] * 5) == 0.0


# ── Ancestries the panel does not cover ──────────────────────────────────────


def test_an_ancestry_with_no_entries_says_so(tmp_path: Path) -> None:
    """AMR has no association rows. The empty table used to point at a note that did not exist."""
    result = arp.infer_ancestry({}, PANEL, ancestry_override="AMR")
    scored, note = arp._get_risks_with_confidence_gating({"rs7903146": "TT"}, result, ASSOCIATIONS)
    assert scored == []
    assert "no entries for AMR" in note and "not a finding about this person" in note
    arp.generate_report(scored, result, tmp_path / "o", scoring_note=note,
                        coverage_summary=arp.panel_coverage({}, "AMR", ASSOCIATIONS))
    assert note in (tmp_path / "o" / "ancestry_risk_report.md").read_text(encoding="utf-8")


def test_panel_coverage_separates_absent_from_unread() -> None:
    coverage = arp.panel_coverage({"rs7903146": "TT", "rs5219": "T-"}, "SAS", ASSOCIATIONS)
    assert coverage["read"] == 1
    assert coverage["not_read"] == ["rs5219"]
    assert "rs13266634" in coverage["absent_from_file"]
    assert coverage["panel_variants"] == len(coverage["absent_from_file"]) + 2


def test_report_says_which_panel_variants_were_missing(tmp_path: Path) -> None:
    genotypes = {"rs7903146": "TT"}
    result = arp.infer_ancestry({}, PANEL, ancestry_override="SAS")
    arp.generate_report(arp.compute_disease_risks(genotypes, "SAS", ASSOCIATIONS), result,
                        tmp_path / "o", coverage_summary=arp.panel_coverage(genotypes, "SAS", ASSOCIATIONS))
    text = (tmp_path / "o" / "ancestry_risk_report.md").read_text(encoding="utf-8")
    assert "1 of 8 panel variants were read" in text
    assert "Not in the file (7)" in text
    assert "not evidence that the person does not carry it" in text


# ── APOL1, a recessive locus ─────────────────────────────────────────────────


def test_one_apol1_allele_is_carrier_status_not_the_sevenfold_risk() -> None:
    risk = risks({"rs73885319": "AG"}, "AFR")["Chronic Kidney Disease"]
    assert risk.combined_or == pytest.approx(1.3)
    assert risk.n_variants == 1 and risk.risk_alleles == 1


@pytest.mark.parametrize("genotypes, alleles", [
    ({"rs73885319": "AG", "rs60910145": "TG"}, 2),
    ({"rs73885319": "AA"}, 2),
    ({"rs60910145": "TT"}, 2),
    ({"rs73885319": "AA", "rs60910145": "TT"}, 4),
])
def test_two_or_more_apol1_alleles_give_the_compound_risk(genotypes: dict[str, str], alleles: int) -> None:
    risk = risks(genotypes, "AFR")["Chronic Kidney Disease"]
    assert risk.combined_or == pytest.approx(7.0)
    assert risk.risk_alleles == alleles
    assert risk.n_variants == len(genotypes)


def test_apol1_is_not_scored_for_other_ancestries() -> None:
    assert risks({"rs73885319": "AA"}, "EUR") == {}


def test_a_half_called_apol1_site_is_not_a_second_allele() -> None:
    risk = risks({"rs73885319": "AG", "rs60910145": "T-"}, "AFR")["Chronic Kidney Disease"]
    assert risk.combined_or == pytest.approx(1.3)


# ── The command line ─────────────────────────────────────────────────────────


def test_demo_report_says_the_person_is_synthetic(tmp_path: Path) -> None:
    assert cli("--demo", "--ancestry", "SAS", "--output", str(tmp_path / "o")).returncode == 0
    text = (tmp_path / "o" / "ancestry_risk_report.md").read_text(encoding="utf-8")
    assert "synthetic example file, not from a person" in text
    assert json.loads((tmp_path / "o" / "ancestry_risk_result.json").read_text())["demo"] is True


def test_demo_does_not_quietly_ignore_a_real_file(tmp_path: Path) -> None:
    done = cli("--demo", "--input", str(write_23andme(tmp_path / "p.txt", {"rs7903146": "TT"})),
               "--ancestry", "SAS", "--output", str(tmp_path / "o"))
    assert done.returncode == 2 and not (tmp_path / "o").exists()


@pytest.mark.parametrize("value", ["XX", "south asian", "sas1"])
def test_an_ancestry_that_is_not_a_group_is_refused(tmp_path: Path, value: str) -> None:
    done = cli("--demo", "--ancestry", value, "--output", str(tmp_path / "o"))
    assert done.returncode == 2
    assert "Traceback" not in done.stderr and "invalid choice" in done.stderr


def test_a_file_that_is_not_a_genotype_file_is_named(tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("hello\n", encoding="utf-8")
    done = cli("--input", str(tmp_path / "x.txt"), "--ancestry", "EUR", "--output", str(tmp_path / "o"))
    assert done.returncode == 2 and "Traceback" not in done.stderr
    assert "could not be read" in done.stderr


def test_a_file_of_no_calls_is_refused(tmp_path: Path) -> None:
    done = cli("--input", str(write_23andme(tmp_path / "p.txt", {"rs7903146": "--", "rs5219": "-"})),
               "--ancestry", "SAS", "--output", str(tmp_path / "o"))
    assert done.returncode == 2
    assert "no fully called genotype" in done.stderr


def test_missing_file_is_named(tmp_path: Path) -> None:
    done = cli("--input", str(tmp_path / "nope.txt"), "--output", str(tmp_path / "o"))
    assert done.returncode == 1 and "not found" in done.stderr.lower()


def test_lowercase_ancestry_and_genotypes_are_accepted(tmp_path: Path) -> None:
    done = cli("--input", str(write_23andme(tmp_path / "p.txt", {"rs13266634": "cc"})),
               "--ancestry", "sas", "--output", str(tmp_path / "o"))
    assert done.returncode == 0
    data = json.loads((tmp_path / "o" / "ancestry_risk_result.json").read_text())
    assert data["inferred_ancestry"] == "SAS"
    assert data["risks"][0]["combined_or"] == pytest.approx(1.369, abs=0.001)


# ── Properties ───────────────────────────────────────────────────────────────

RSIDS = sorted({a["rsid"] for a in ASSOCIATIONS["associations"]})
GENOTYPES = st.dictionaries(
    st.sampled_from(RSIDS),
    st.sampled_from(["AA", "AC", "AG", "AT", "CC", "CG", "CT", "GG", "GT", "TT", "--", "A-", ""]),
    max_size=10,
)


@given(GENOTYPES, st.sampled_from(arp.SUPERPOPULATIONS))
@settings(max_examples=250, deadline=None)
def test_aes_is_the_ratio_of_the_two_combined_ors(genotypes: dict[str, str], ancestry: str) -> None:
    for risk in arp.compute_disease_risks(genotypes, ancestry, ASSOCIATIONS):
        assert risk.combined_or > 0 and risk.or_eur_combined > 0
        assert risk.aes == pytest.approx(risk.combined_or / risk.or_eur_combined, rel=0.01)
        assert 1 <= risk.n_variants <= len(genotypes)
        assert all(arp.is_called(genotypes[v["rsid"]]) for v in risk.variants_detail)
        assert all(1 <= v["dosage"] <= 2 for v in risk.variants_detail)


@given(GENOTYPES)
@settings(max_examples=100, deadline=None)
def test_no_call_sites_change_nothing(genotypes: dict[str, str]) -> None:
    called, _ = arp.usable_genotypes(genotypes)
    before = arp.compute_disease_risks(genotypes, "SAS", ASSOCIATIONS)
    after = arp.compute_disease_risks({**called, "rsZZZ1": "--", "rs7903146": "T-"}, "SAS", ASSOCIATIONS)
    assert [r.disease for r in before if r.disease != "Type 2 Diabetes"] == [
        r.disease for r in after if r.disease != "Type 2 Diabetes"
    ]
