"""Known answers for the just-prs bridge.

Where the expected values come from:

- Upstream behaviour: source of the pinned packages just-prs-mcp 0.3.1 and just-prs 0.7.6 on
  PyPI. ``percentile_full`` returns ``reliable=True`` for ``method="auroc_approx"``, where the
  raw score is compared with mean 0 and SD sqrt(1 + d^2/4), d = sqrt(2) * PHI^-1(AUROC).
  ``MIN_RELIABLE_WEIGHT_MASS_COVERAGE`` is 0.20. ``compute_prs_by_trait`` infers ancestry for
  "auto" and writes the outcome only in ``summary``. ``PRSResult.variants_assumed_hom_ref``
  counts loci absent from the VCF, and they are part of ``variants_matched``.
- Chromosome 1 lengths: 249,250,621 (GRCh37) and 248,956,422 (GRCh38), Genome Reference
  Consortium; also in just_prs/vcf.py.
- VCF 4.x specification: samples start at column 10; FORMAT GT holds the genotype.
- Arithmetic is written out next to each check.
"""

from __future__ import annotations

import asyncio
import copy
import csv
import gzip
import json
import math
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

pytest.importorskip("typer", reason="needs the just-prs extra")

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR))

import just_prs_mcp_bridge as bridge  # noqa: E402

SCRIPT = SKILL_DIR / "just_prs_mcp_bridge.py"
DEMO_VCF = SKILL_DIR / "examples" / "demo_patient.vcf"


def row(pgs_id: str = "PGS000014", **changes: Any) -> dict[str, Any]:
    base = {
        "pgs_id": pgs_id, "status": "scored", "score": 0.4, "genome_build": "GRCh38",
        "variants_number": 100, "variants_matched": 95, "variants_total": 100, "match_rate": 0.95,
        "weight_mass_coverage": 0.95, "percentile": 74.0, "percentile_method": "reference_panel",
        "percentile_reliable": True, "percentile_caveat": None, "reference_panel_ancestry": "EUR",
        "quality_label": "High", "quality_summary": "x", "auroc_estimate": 0.7, "error": None,
    }
    return {**base, **changes}


def trait_report(*rows: dict[str, Any], **changes: Any) -> dict[str, Any]:
    base = {
        "trait_id": "MONDO_0005148", "label": "type 2 diabetes mellitus", "genome_build": "GRCh38",
        "detected_genome_build": "GRCh38", "build_mismatch": False, "n_requested": len(rows),
        "n_scored": len(rows), "n_failed": 0, "n_skipped": 0, "n_filtered": 0, "n_omitted": 0,
        "filter_summary": None, "summary": "Scored.", "profile": "curated", "rows": list(rows),
    }
    return {**base, **changes}


def mapped(*rows: dict[str, Any], panel: str = "EUR", risks: dict | None = None, **changes: Any) -> dict[str, Any]:
    return bridge.map_trait_report(trait_report(*rows, **changes), superpopulation=panel, absolute_risks=risks or {})


class Engine:
    """Answers as just-prs-mcp 0.3.1 does, for a given percentile reply."""

    def __init__(self, percentile: dict[str, Any], *, computed: dict | None = None, report: dict | None = None,
                 risk: dict | None = None) -> None:
        self.percentile, self.computed, self.report, self.risk = percentile, computed, report, risk
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, copy.deepcopy(arguments)))
        if name == "search_traits":
            return [{"id": "MONDO_0005148", "label": "type 2 diabetes mellitus"}]
        if name == "compute_prs":
            return copy.deepcopy(self.computed)
        if name == "compute_prs_by_trait":
            return copy.deepcopy(self.report)
        if name == "percentile":
            return copy.deepcopy(self.percentile)
        if name == "assess_quality":
            return {"quality_label": "High", "summary": "s"}
        if name == "absolute_risk":
            return self.risk or {
                "absolute_risk": 0.21, "population_prevalence": 0.12, "risk_ratio": 1.75, "method": "or_per_sd",
                "confidence": "moderate", "prevalence_source": "table", "prevalence_type": "lifetime",
                "caveats": ["cohort prevalence used"],
            }
        raise AssertionError(name)

    def named(self, tool: str) -> list[dict[str, Any]]:
        return [arguments for name, arguments in self.calls if name == tool]


COMPUTED = {
    "pgs_id": "PGS000014", "score": 0.4, "variants_matched": 95, "variants_total": 100, "match_rate": 0.95,
    "weight_mass_coverage": 0.95, "genome_build": "GRCh38", "detected_genome_build": "GRCh38",
    "build_mismatch": False, "trait_reported": "Type 2 diabetes", "performance": None,
    "variants_observed": 40, "variants_assumed_hom_ref": 55, "variants_unscorable_absent": 5, "variants_no_call": 0,
}
GOOD = {"percentile": 78.0, "method": "reference_panel", "z_score": 0.772, "reliable": True, "caveat": None,
        "reference_panel_ancestry": "EUR"}


def analyse(engine: Engine, **changes: Any) -> dict[str, Any]:
    arguments = {
        "client": engine, "input_path": DEMO_VCF, "trait": None, "trait_id": None, "pgs_id": None,
        "superpopulation": "EUR", "profile": "curated", "top_n": 5, "limit": None, **changes,
    }
    return asyncio.run(bridge.analyze_with_client(**arguments))


def auroc_approx(raw: float, auroc: float) -> dict[str, Any]:
    d = math.sqrt(2) * NormalDist().inv_cdf(auroc)
    z = raw / math.sqrt(1 + d * d / 4)
    return {"percentile": round(NormalDist().cdf(z) * 100, 2), "method": "auroc_approx", "z_score": z,
            "reliable": True, "caveat": None, "reference_panel_ancestry": None}


# ── Percentiles that are not ranks ───────────────────────────────────────────


def test_auroc_approximation_is_not_a_population_rank() -> None:
    """A raw sum of 4.2 against a curve centred on 0 is always near the top, for everybody.

    AUROC 0.70: d = 1.4142 * 0.5244 = 0.7416; SD = sqrt(1.1375) = 1.0665; z = 3.94; 100th percentile.
    A sum of weights has no reason to centre on 0, so this number is not about the person.
    """
    reply = auroc_approx(4.2, 0.70)
    assert reply["percentile"] == pytest.approx(100.0, abs=0.01)
    engine = Engine(reply, computed={**COMPUTED, "score": 4.2})
    score = analyse(engine, pgs_id="PGS000014")["scores"][0]
    assert score["percentile_reliable"] is False
    assert "centred on 0" in score["percentile_caveat"]
    assert score["absolute_risk"]["status"] == "unavailable"
    assert engine.named("absolute_risk") == []


@pytest.mark.parametrize("coverage, usable", [(0.20, False), (0.55, False), (0.8999, False), (0.90, True), (1.0, True)])
def test_weight_coverage_floor(coverage: float, usable: bool) -> None:
    """The engine says reliable from 0.20; its own field text and prs-abstain say 0.90."""
    engine = Engine(GOOD, computed={**COMPUTED, "weight_mass_coverage": coverage})
    score = analyse(engine, pgs_id="PGS000014")["scores"][0]
    assert score["percentile_reliable"] is usable
    assert (score["absolute_risk"]["status"] == "available") is usable


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), -1.0, 100.5])
def test_impossible_or_absent_percentile_is_not_reliable(value: float | None) -> None:
    data = mapped(row(percentile=value))
    assert data["scores"][0]["percentile_reliable"] is False
    assert data["model_agreement"]["reliable_models"] == 0


def test_agreement_uses_only_usable_models() -> None:
    """Usable: 74 and 61, so spread 13 and mean 67.5. 99 (approximation) and 5 (35% coverage) are not."""
    agreement = mapped(
        row("PGS000001", percentile=74.0),
        row("PGS000002", percentile=61.0),
        row("PGS000003", percentile=99.0, percentile_method="auroc_approx", reference_panel_ancestry=None),
        row("PGS000004", percentile=5.0, weight_mass_coverage=0.35),
    )["model_agreement"]
    assert agreement["reliable_models"] == 2
    assert (agreement["percentile_min"], agreement["percentile_max"]) == (61.0, 74.0)
    assert agreement["percentile_spread"] == pytest.approx(13.0)
    assert agreement["percentile_mean"] == pytest.approx(67.5)


def test_one_model_has_no_spread() -> None:
    assert mapped(row())["model_agreement"]["percentile_spread"] is None


def test_percentile_from_another_panel_is_not_the_requested_one() -> None:
    data = mapped(row(reference_panel_ancestry="EUR"), panel="AFR")
    assert data["scores"][0]["percentile_reliable"] is False
    assert "EUR" in data["scores"][0]["percentile_caveat"] and "AFR" in data["scores"][0]["percentile_caveat"]


# ── Genome build ─────────────────────────────────────────────────────────────


def test_build_mismatch_withholds_the_percentile_and_the_agreement() -> None:
    data = mapped(row("PGS000001"), row("PGS000002", percentile=61.0), build_mismatch=True, detected_genome_build="GRCh37")
    assert [score["percentile"] for score in data["scores"]] == [None, None]
    assert data["model_agreement"]["reliable_models"] == 0
    assert all(score["absolute_risk"]["status"] == "withheld" for score in data["scores"])


def test_build_mismatch_asks_for_no_absolute_risk() -> None:
    engine = Engine(GOOD, computed={**COMPUTED, "build_mismatch": True, "detected_genome_build": "GRCh37"})
    score = analyse(engine, pgs_id="PGS000014")["scores"][0]
    assert engine.named("absolute_risk") == []
    assert score["percentile"] is None and score["absolute_risk"]["status"] == "withheld"


def write_vcf(path: Path, *header: str, samples: tuple[str, ...] = ("S1",), records: int = 1, gt: bool = True) -> Path:
    lines = ["##fileformat=VCFv4.2", *header]
    if gt:
        lines.append('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">')
    lines.append("\t".join(["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO", *(["FORMAT", *samples] if samples else [])]))
    lines += ["\t".join(["1", str(1000 + i), ".", "A", "G", "50", "PASS", ".", *(["GT", *["0/1"] * len(samples)] if samples else [])]) for i in range(records)]
    text = "\n".join(lines) + "\n"
    if path.suffix in {".gz", ".bgz"}:
        path.write_bytes(gzip.compress(text.encode()))
    else:
        path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("header, build", [
    ("##contig=<ID=1,length=249250621>", "GRCh37"),
    ("##contig=<ID=chr1,length=248956422>", "GRCh38"),
    ("##contig=<ID=chr1,assembly=b37,length=249250621>", "GRCh37"),
    ("##reference=file:///refs/hg19.fa", "GRCh37"),
    ("##reference=GRCh38", "GRCh38"),
    ("##contig=<ID=10,length=135534747>", None),
    ("##source=caller", None),
])
@pytest.mark.parametrize("suffix", [".vcf", ".vcf.gz"])
def test_build_is_read_from_the_header(tmp_path: Path, header: str, build: str | None, suffix: str) -> None:
    assert bridge.inspect_vcf(write_vcf(tmp_path / f"a{suffix}", header)) == build


def test_contig_length_outranks_the_reference_name(tmp_path: Path) -> None:
    path = write_vcf(tmp_path / "a.vcf", "##reference=GRCh38", "##contig=<ID=1,length=249250621>")
    assert bridge.inspect_vcf(path) == "GRCh37"


@pytest.mark.parametrize("selector, tool", [({"pgs_id": "PGS000014"}, "compute_prs"), ({"trait_id": "MONDO_0005148"}, "compute_prs_by_trait")])
def test_genome_build_reaches_the_engine(selector: dict[str, str], tool: str) -> None:
    engine = Engine(GOOD, computed=COMPUTED, report=trait_report(row()))
    analyse(engine, genome_build="GRCh37", **selector)
    assert engine.named(tool)[0]["genome_build"] == "GRCh37"


@pytest.mark.parametrize("kwargs, words", [
    ({"samples": ("MOTHER", "CHILD")}, "MOTHER, CHILD"),
    ({"samples": ()}, "no person's genotypes"),
    ({"gt": False}, "GT FORMAT"),
    ({"records": 0}, "no variant records"),
])
def test_vcf_that_cannot_give_one_score(tmp_path: Path, kwargs: dict[str, Any], words: str) -> None:
    with pytest.raises(ValueError, match=words):
        bridge.inspect_vcf(write_vcf(tmp_path / "a.vcf", **kwargs))


# ── Ancestry ─────────────────────────────────────────────────────────────────


def test_auto_reports_the_estimated_group() -> None:
    summary = "Scored 1/1 PGS ID(s); inferred ancestry SAS (93% conf) for percentiles."
    engine = Engine({**GOOD, "reference_panel_ancestry": "SAS"}, report=trait_report(row(reference_panel_ancestry="SAS"), summary=summary))
    data = analyse(engine, trait_id="MONDO_0005148", superpopulation="AUTO")
    assert data["ancestry_inference"] == {"status": "inferred", "superpopulation": "SAS", "confidence": 0.93}
    assert data["superpopulation_defaulted"] is False
    assert engine.named("percentile")[0]["superpopulation"] == "SAS"


def test_auto_that_failed_upstream_is_disclosed(tmp_path: Path) -> None:
    """The engine then labels every row EUR, exactly as if EUR had been estimated."""
    summary = "Scored 1/1 PGS ID(s); ancestry inference failed (no overlap); defaulted to EUR."
    data = analyse(Engine(GOOD, report=trait_report(row(), summary=summary)), trait_id="MONDO_0005148", superpopulation="AUTO")
    assert data["superpopulation_defaulted"] is True
    assert data["superpopulation_auto_defaulted_models"] == ["PGS000014"]
    result = bridge.write_bundle(tmp_path / "o", data, input_path=DEMO_VCF, demo=False, superpopulation="AUTO")
    assert result["summary"]["superpopulation_defaulted"] is True
    assert "EUR-referenced" in (tmp_path / "o" / "report.md").read_text(encoding="utf-8")


def test_auto_for_one_score_asks_for_an_estimate_and_uses_it() -> None:
    computed = {**COMPUTED, "sample_ancestry": {"superpopulation": "EAS", "confidence": 0.98}}
    engine = Engine({**GOOD, "reference_panel_ancestry": "EAS"}, computed=computed)
    data = analyse(engine, pgs_id="PGS000014", superpopulation="AUTO")
    assert engine.named("compute_prs")[0]["infer_ancestry"] is True
    assert engine.named("percentile")[0]["superpopulation"] == "EAS"
    assert data["superpopulation_defaulted"] is False


@pytest.mark.parametrize("answer", [None, {"superpopulation": "UNKNOWN", "confidence": 0.0}])
def test_auto_for_one_score_without_estimate_falls_back_visibly(answer: dict | None) -> None:
    data = analyse(Engine(GOOD, computed={**COMPUTED, "sample_ancestry": answer}), pgs_id="PGS000014", superpopulation="AUTO")
    assert data["superpopulation_defaulted"] is True
    assert data["scores"][0]["superpopulation_applied"] == "EUR"


# ── What the report says ─────────────────────────────────────────────────────


def report_text(tmp_path: Path, data: dict[str, Any], **kwargs: Any) -> str:
    bridge.write_bundle(tmp_path / "o", data, input_path=DEMO_VCF, demo=False, **kwargs)
    return (tmp_path / "o" / "report.md").read_text(encoding="utf-8")


def test_report_shows_assumed_genotypes_and_the_risk_baseline(tmp_path: Path) -> None:
    text = report_text(tmp_path, analyse(Engine(GOOD, computed=COMPUTED), pgs_id="PGS000014"))
    assert "55 of 95 matched variants are not in the file" in text
    assert "21.0% (lifetime risk; baseline 12.0%)" in text
    assert "cohort prevalence used" in text
    with (tmp_path / "o" / "tables" / "scores.csv").open(encoding="utf-8") as handle:
        line = next(csv.DictReader(handle))
    assert (line["absolute_risk"], line["population_prevalence"], line["prevalence_type"]) == ("0.21", "0.12", "lifetime")


def test_report_counts_what_was_left_out(tmp_path: Path) -> None:
    text = report_text(tmp_path, mapped(row(), n_skipped=30, n_omitted=7))
    assert "Not computed (`--limit`): **30**" in text
    assert "Computed but not shown (`--top-n`): **7**" in text


def test_undetected_build_is_not_reported_as_checked(tmp_path: Path) -> None:
    text = report_text(tmp_path, mapped(row(), detected_genome_build=None))
    assert "Build mismatch: **not checked" in text and "Build mismatch: **False**" not in text


def test_trait_found_under_another_name_is_named(tmp_path: Path) -> None:
    data = analyse(Engine(GOOD, report=trait_report(row())), trait="diabetes")
    assert 'You searched for "diabetes"; the scores are for "type 2 diabetes mellitus".' in report_text(tmp_path, data)


@pytest.mark.parametrize("risk", [0.0, 1.0, 1.4, -0.1, None, float("nan")])
def test_absolute_risk_must_be_a_probability(risk: float | None) -> None:
    score = analyse(Engine(GOOD, computed=COMPUTED, risk={"absolute_risk": risk}), pgs_id="PGS000014")["scores"][0]
    assert score["absolute_risk"]["status"] == "unavailable"


def test_sex_is_passed_for_the_baseline() -> None:
    engine = Engine(GOOD, computed=COMPUTED)
    analyse(engine, pgs_id="PGS000014", sex="female")
    assert engine.named("absolute_risk")[0]["sex"] == "female"


def test_synonym_identifies_one_trait() -> None:
    """'heart attack' is a synonym of one record; the other only contains the words."""
    matches = [
        {"id": "EFO_0000612", "label": "myocardial infarction", "trait_synonyms": ["Heart Attack"]},
        {"id": "X_1", "label": "heart attack survival"},
    ]
    assert bridge.resolve_trait("heart attack", matches) == "EFO_0000612"


# ── Command line ─────────────────────────────────────────────────────────────


def cli(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=60, check=False, env=env)


def test_saved_report_runs_without_network(tmp_path: Path) -> None:
    saved = tmp_path / "saved.json"
    saved.write_text(json.dumps(trait_report(
        row("PGS000001", percentile=74.0), row("PGS000002", percentile=61.0),
        row("PGS000003", percentile=99.0, percentile_method="auroc_approx", reference_panel_ancestry=None),
    )), encoding="utf-8")
    done = cli("--saved-report", str(saved), "--output", str(tmp_path / "o"))
    assert done.returncode == 0, done.stderr
    result = json.loads((tmp_path / "o" / "result.json").read_text(encoding="utf-8"))
    assert result["summary"]["reliable_models"] == 2
    assert result["datasets"] == []
    text = (tmp_path / "o" / "report.md").read_text(encoding="utf-8")
    assert "Saved just-prs-mcp report" in text and "61.00–74.00" in text
    assert "--saved-report" in (tmp_path / "o" / "reproducibility" / "commands.sh").read_text(encoding="utf-8")


@pytest.mark.parametrize("content", ["not json", "[]", '{"rows": "x"}', '{"rows": [{"score": 1}]}'])
def test_saved_report_of_another_shape_is_refused(tmp_path: Path, content: str) -> None:
    saved = tmp_path / "saved.json"
    saved.write_text(content, encoding="utf-8")
    done = cli("--saved-report", str(saved), "--output", str(tmp_path / "o"))
    assert done.returncode == 2 and "Traceback" not in done.stderr
    assert not (tmp_path / "o").exists()


def test_demo_does_not_accept_a_real_file(tmp_path: Path) -> None:
    """It ignored --input and printed the invented 78th percentile for the user's file."""
    done = cli("--demo", "--input", str(DEMO_VCF), "--output", str(tmp_path / "o"))
    assert done.returncode == 2 and not (tmp_path / "o").exists()


def test_demo_says_its_numbers_are_invented(tmp_path: Path) -> None:
    assert cli("--demo", "--output", str(tmp_path / "o")).returncode == 0
    assert "Nothing was calculated from the VCF" in (tmp_path / "o" / "report.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("args", [
    ("--pgs-id", "PGS14"), ("--pgs-id", "EFO_0001360"), ("--pgs-id", "PGS000014", "--sex", "f"),
    ("--pgs-id", "PGS000014", "--genome-build", "hg19"),
])
def test_bad_options_stop_before_the_engine_starts(tmp_path: Path, args: tuple[str, ...]) -> None:
    done = cli("--input", str(DEMO_VCF), *args, "--output", str(tmp_path / "o"))
    assert done.returncode == 2 and not (tmp_path / "o").exists()


def test_missing_engine_gives_no_score(tmp_path: Path) -> None:
    done = cli("--input", str(DEMO_VCF), "--pgs-id", "PGS000014", "--output", str(tmp_path / "o"), env={"PATH": str(tmp_path)})
    assert done.returncode == 1
    assert "No score was computed" in done.stderr
    assert not (tmp_path / "o" / "report.md").exists()


# ── Properties ───────────────────────────────────────────────────────────────

METHODS = st.sampled_from(["reference_panel", "theoretical", "auroc_approx", "unavailable", None])
ROWS = st.lists(st.fixed_dictionaries({
    "percentile": st.one_of(st.none(), st.floats(-50, 150)), "percentile_method": METHODS,
    "percentile_reliable": st.sampled_from([True, False, None]),
    "weight_mass_coverage": st.one_of(st.none(), st.floats(0, 1)),
}), max_size=6)


@given(ROWS, st.booleans())
@settings(max_examples=200, deadline=None)
def test_the_bridge_is_never_laxer_than_the_engine(rows: list[dict[str, Any]], mismatch: bool) -> None:
    data = mapped(*[row(f"PGS{i:06d}", **changes) for i, changes in enumerate(rows)], build_mismatch=mismatch)
    usable = [score for score in data["scores"] if score["percentile_reliable"] is True]
    for before, after in zip(rows, data["scores"], strict=True):
        if after["percentile_reliable"] is True:
            assert before["percentile_reliable"] is True and before["percentile_method"] == "reference_panel"
            assert 0 <= before["percentile"] <= 100 and before["weight_mass_coverage"] >= 0.90 and not mismatch
        else:
            assert after["percentile_caveat"]
    agreement = data["model_agreement"]
    assert agreement["reliable_models"] == len(usable)
    if len(usable) >= 2:
        assert 0 <= agreement["percentile_min"] <= agreement["percentile_mean"] + 1e-9
        assert agreement["percentile_mean"] <= agreement["percentile_max"] + 1e-9 <= 100 + 1e-9
