"""
test_invariants.py — the rules NutriGx Advisor relies on without stating them.

Each test here pins one assumption the code makes about its inputs, its tables
or its own outputs. They are listed, with their status, in
formal/invariants/nutrigx.json; the ones provable over the whole input space are
theorems in formal/lean/ClawBio/Nutrigx/Rules.lean instead, and are not repeated
here.
"""

from __future__ import annotations

import json
import importlib.util
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

# Seventeen skills ship a module named `api`, and a bare `import api` returns
# whichever one reached sys.modules first. That makes this file pass alone and
# fail when it shares a pytest worker with another skill, so load nutrigx's own
# by its path under a name no other skill uses.
_spec = importlib.util.spec_from_file_location(
    "nutrigx_api", Path(__file__).parent.parent / "api.py"
)
api = importlib.util.module_from_spec(_spec)
sys.modules["nutrigx_api"] = api
_spec.loader.exec_module(api)
from generate_report import DOMAIN_LABELS, RECOMMENDATIONS  # noqa: E402
from parse_input import clean_genotype_table, parse_23andme, parse_vcf  # noqa: E402
from score_variants import (  # noqa: E402
    LOW_MAX,
    MODERATE_MAX,
    compute_nutrient_risk_scores,
    validate_panel,
)

PANEL = json.loads((Path(__file__).parent.parent / "data" / "snp_panel.json").read_text())
DOMAINS = {s["nutrient_domain"] for s in PANEL}
TIERS = {"Low", "Moderate", "Elevated"}


# ── The panel ─────────────────────────────────────────────────────────────────


def test_every_rsid_appears_once_in_the_panel():
    """Panel entries are indexed by rsID, so a repeat would shadow its twin."""
    rsids = [s["rsid"] for s in PANEL]
    assert len(rsids) == len(set(rsids))


def test_the_shipped_panel_is_accepted():
    """The validation added for NaN weights does not reject the real panel."""
    validate_panel(PANEL)


def test_a_site_with_one_allele_is_refused():
    """ref_allele and risk_allele must differ.

    With both the same, the plus and minus readings each collapse to one base
    and every call the site could make would come back homozygous risk.
    """
    bad = dict(PANEL[0], ref_allele="T", risk_allele="T")
    with pytest.raises(ValueError, match="two different alleles"):
        validate_panel([bad])


def test_the_category_thresholds_are_in_order():
    """Low below Moderate. The tiers are read off a chain of comparisons, which
    would silently misreport if the two bounds were ever swapped."""
    assert 0 < LOW_MAX < MODERATE_MAX < 10


# ── The report's tables ───────────────────────────────────────────────────────


def test_every_panel_domain_has_a_report_label():
    """A domain with no label is printed by its raw key, e.g. `vitamin_b6`."""
    assert DOMAINS - set(DOMAIN_LABELS) == set()


def test_which_domains_have_no_dietary_advice_is_pinned():
    """Pins the gap so it cannot grow unnoticed.

    `vitamin_b6` is scored and reported, but has no entry in RECOMMENDATIONS,
    so its section reads "No specific recommendation available." at every tier —
    visible in the shipped demo report. Writing B6 advice is a nutrition
    decision for the maintainer, so this records the gap rather than filling it.
    """
    assert DOMAINS - set(RECOMMENDATIONS) == {"vitamin_b6"}


def test_every_domain_with_advice_has_all_three_tiers():
    """A domain with advice for two tiers out of three would fall back to the
    generic line for the third, which reads like a considered answer."""
    missing = {d: sorted(TIERS - set(RECOMMENDATIONS[d])) for d in RECOMMENDATIONS}
    assert {d: m for d, m in missing.items() if m} == {}


# ── Parsing ───────────────────────────────────────────────────────────────────


def test_cleaning_a_genotype_table_keeps_every_rsid():
    """An invalid call becomes "" rather than being dropped, so it is reported
    as a failed call (`no_call`) and not as an untyped SNP (`not_tested`)."""
    table = {"rs1": "CT", "rs2": "zz", "rs3": ""}
    cleaned = clean_genotype_table(table)
    assert set(cleaned) == set(table)
    assert cleaned["rs2"] == "" and cleaned["rs3"] == ""


def test_genotype_calls_reach_the_scorer_uppercased(tmp_path):
    """extract_snp_genotypes compares bases to the panel's uppercase alleles.

    Every entry path runs clean_genotype_table first, so a lowercase call from a
    hand-written file is uppercased before it is matched; without that it would
    be an allele_mismatch.
    """
    assert clean_genotype_table({"rs1801133": "ct"})["rs1801133"] == "CT"
    path = tmp_path / "lower.txt"
    path.write_text("# rsid\tchromosome\tposition\tgenotype\nrs1801133\t1\t11856378\tct\n")
    result = api.run({**clean_genotype_table(parse_23andme(str(path)))})
    assert result["snp_calls"]["rs1801133"]["risk_count"] == 1


def test_a_vcf_row_without_gt_is_skipped(tmp_path):
    """parse_vcf reads the GT subfield by its index in FORMAT.

    A row whose FORMAT has no GT is skipped with a warning rather than having
    another subfield read as a genotype.
    """
    path = tmp_path / "s.vcf"
    path.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\n"
        "1\t11856378\trs1801133\tC\tT\t.\tPASS\t.\tDP\t30\n"
        "1\t11854476\trs1801131\tA\tC\t.\tPASS\t.\tGT\t0/1\n"
    )
    parsed = parse_vcf(str(path))
    assert "rs1801133" not in parsed
    assert parsed["rs1801131"] == "AC"


@pytest.mark.xfail(
    reason=(
        "A rsID that appears twice in an input file is resolved silently by last "
        "wins: parse_23andme assigns into a dict, so a file with rs1801133 CC on one "
        "row and rs1801133 TT on another is scored as TT, with nothing in the report "
        "saying the file disagreed with itself. Multi-mapped probes do produce "
        "repeated rsIDs on some chips. Whether to refuse the file, keep the first "
        "row, or treat a disagreement as a no_call is a call for the maintainer, so "
        "this records the gap. Found by the invariant sweep, not yet fixed."
    ),
    strict=True,
)
def test_a_repeated_rsid_is_not_resolved_silently(tmp_path):
    """A file that disagrees with itself about one rsID does not get a quiet answer."""
    path = tmp_path / "dup.txt"
    path.write_text(
        "# rsid\tchromosome\tposition\tgenotype\n"
        "rs1801133\t1\t11856378\tCC\n"
        "rs1801133\t1\t11856378\tTT\n"
    )
    assert parse_23andme(str(path)).get("rs1801133") != "TT"


# ── The call dict the scorer is handed ────────────────────────────────────────


def test_a_found_call_must_carry_its_genotype_and_count():
    """compute_nutrient_risk_scores reads `risk_count` and `normalised` off any
    call whose status is `found`; a caller that omits either gets a KeyError at
    the point of use rather than a silent zero."""
    snps = [s for s in PANEL if s["nutrient_domain"] == "vitamin_c"]
    calls = {snps[0]["rsid"]: {"status": "found", "risk_count": 2}}
    with pytest.raises(KeyError):
        compute_nutrient_risk_scores(calls, snps)


# ── The report agrees with result.json ───────────────────────────────────────


def test_the_report_prints_the_score_from_the_result(tmp_path):
    """Every score in the report's overview table is the number the API returns.

    The report renders `risk_scores` directly, so this pins that nothing
    reformats or recomputes a score on the way to the page.
    """
    genotypes = {s["rsid"]: s["ref_allele"] + s["risk_allele"] for s in PANEL}
    result = api.run(genotypes, {"output_dir": str(tmp_path), "no_figures": True})
    report = Path(result["report_path"]).read_text()
    for domain, info in result["risk_scores"].items():
        label = DOMAIN_LABELS[domain]
        assert f"| {label} | {info['score']} |" in report, (domain, info["score"])
        assert info["coverage"] in report


def test_a_run_with_too_few_tiers_for_a_radar_still_gets_its_heatmap(tmp_path):
    """The radar needs three domains with a named tier; the heatmap does not.

    The radar guard used to be an early return, so excluding Indeterminate
    domains from the radar would have taken the heatmap with it.
    """
    pytest.importorskip("matplotlib")
    pytest.importorskip("seaborn")
    palindromic = [
        s
        for s in PANEL
        if frozenset([s["ref_allele"], s["risk_allele"]])
        in (frozenset("AT"), frozenset("CG"))
    ]
    # One call each, in three different domains, every one partly covered and
    # so Indeterminate: nothing to put on a radar.
    genotypes = {s["rsid"]: s["ref_allele"] + s["risk_allele"] for s in palindromic}
    result = api.run(genotypes, {"output_dir": str(tmp_path)})
    tiers = {v["category"] for v in result["risk_scores"].values()}
    assert tiers <= {"Indeterminate", "Unknown"}
    assert not (tmp_path / "nutrigx_radar.png").exists()
    assert (tmp_path / "nutrigx_heatmap.png").exists()
