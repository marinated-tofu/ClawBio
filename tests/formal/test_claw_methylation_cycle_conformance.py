"""Check claw-methylation-cycle against the Lean model of its decision layer.

formal/lean/ClawBio/Methylation/ holds a Lean mirror of `count_risk_alleles`,
the per-SNP loop of `analyse`, and the summary `analyse` publishes.
`ClawBio/Methylation/Rules.lean` proves the rules over both of the mirror's
input spaces with `decide`, and `ClawBio/Methylation/Table.lean` writes the
mirror's answer for every one of those inputs to
formal/claw-methylation-cycle/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. A mismatch means the model
and the implementation have drifted apart, and whichever is wrong, the pair can
no longer be trusted. See formal/README.md.

Two input spaces:

* `calls` — every panel SNP against every two-base genotype and the no-call,
  153 rows.
* `summaries` — a full 4 x 4 x 4 product over the three SNPs that decide every
  published MTHFR and BH4 figure, against 52 declared backgrounds for the other
  six, 3,328 rows.

Every field of the summary is compared, not a subset: the capacity, the
coverage, the BH4 capacity, the MTHFR combined activity, the compound-het
verdict, both neurotranskmitter bands, the BH4 status and both withheld-value
ranges. Both the skill and the model do the arithmetic exactly — the skill
accumulates the weighted sum as a `Fraction` over whole hundredths and rounds it
with `round`, the model works in the same hundredths on `Nat` and rounds halves
to even — so the published figure is compared digit for digit, with no tolerance.
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "claw-methylation-cycle"))

from methylation_cycle import (  # noqa: E402
    COMPLEMENT,
    INDETERMINATE,
    PANEL,
    analyse,
    count_risk_alleles,
)

EXPECTED = ROOT / "formal" / "claw-methylation-cycle" / "expected.generated.json"

TABLE = json.loads(EXPECTED.read_text())
CALL_ROWS = TABLE["calls"]
SUMMARY_ROWS = TABLE["summaries"]

RSIDS = list(PANEL)
#: The three SNPs that decide every published MTHFR and BH4 figure.
AXIS = RSIDS[:3]


def plus_pair(rsid: str) -> tuple[str, str] | None:
    """(plus-strand reference, plus-strand risk), when the panel declares one."""
    snp = PANEL[rsid]
    pair = snp.get("plus_strand_alleles")
    if pair is None:
        return None
    risk = snp["plus_strand_risk_allele"]
    return (pair[0] if pair[1] == risk else pair[1], risk)


def genotype_for(rsid: str, copies: int) -> str:
    """A genotype carrying `copies` of the risk allele at this SNP.

    For a SNP whose allele pair the panel declares, the plus-strand reading, so
    the genotype is one a 23andMe or AncestryDNA file would actually contain.
    For the five SNPs that declare no pair the panel gives a risk allele and no
    reference allele, so the other allele here is the risk allele's complement:
    a vehicle for the count, since `count_risk_alleles` counts the risk allele
    and nothing else at those SNPs. Which reference alleles those five sites
    really carry is not recorded anywhere in this repository; see the `broken`
    entry in formal/invariants/claw-methylation-cycle.json.
    """
    pair = plus_pair(rsid)
    if pair is None:
        risk = PANEL[rsid]["risk_allele"]
        other = COMPLEMENT[risk]
        return {0: other + other, 1: other + risk, 2: risk + risk}[copies]
    ref, risk = pair
    return {0: ref + ref, 1: ref + risk, 2: risk + risk}[copies]


def genotypes_for(counts: list[int]) -> dict[str, str]:
    """The input dict for one assessment row; -1 means the SNP was not typed."""
    return {
        rsid: genotype_for(rsid, count)
        for rsid, count in zip(RSIDS, counts, strict=True)
        if count >= 0
    }


def round_half_even(num: int, den: int) -> int:
    """`round(Fraction(num, den))`, computed independently of the skill."""
    whole, rest = divmod(Fraction(num, den), 1)
    whole = int(whole)
    if rest < Fraction(1, 2):
        return whole
    if rest > Fraction(1, 2):
        return whole + 1
    return whole if whole % 2 == 0 else whole + 1


def test_table_covers_every_panel_snp():
    """Both input spaces cover the whole shipped panel.

    Model-side the sizes are pinned by `callInputCount` and `inputCount`; this
    is the same claim against the panel the skill actually holds, so adding a
    SNP without regenerating the table fails here.
    """
    assert {row["rsid"] for row in CALL_ROWS} == set(PANEL)
    # 17 genotypes per SNP: the no-call plus every ordered pair of bases.
    assert len(CALL_ROWS) == 17 * len(PANEL)

    assert len(SUMMARY_ROWS) == 3328
    for row in SUMMARY_ROWS:
        assert len(row["counts"]) == len(PANEL)
    # The axis SNPs are in full product: every one of the 64 combinations shows
    # up, so the band rules really are exhaustive over them.
    assert len({tuple(row["counts"][:3]) for row in SUMMARY_ROWS}) == 64


@pytest.mark.parametrize("rsid", sorted(PANEL))
def test_python_call_matches_model(rsid):
    """The real `count_risk_alleles` and `analyse` agree with the model.

    One test per SNP, each covering every genotype the model allows, so a
    failure names each genotype it disagrees on rather than only the first.
    """
    mismatches = []
    for row in CALL_ROWS:
        if row["rsid"] != rsid:
            continue
        genotype = row["genotype"]
        direct = count_risk_alleles(genotype, PANEL[rsid]["risk_allele"], PANEL[rsid])
        entry = analyse({rsid: genotype})["gene_results"][rsid]
        got = (direct, entry["n_risk_alleles"], entry["status"], entry["activity_pct"])
        want = (
            row["n_risk_alleles"],
            row["n_risk_alleles"],
            row["status"],
            row["activity_pct"],
        )
        if got != want:
            mismatches.append(f"{rsid} {genotype!r}: model {want} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def model_summary(row: dict) -> dict:
    """The row as the fields `analyse` publishes."""
    return {
        "net_methylation_capacity": row["net_methylation_capacity"],
        "nmc_coverage_pct": row["nmc_coverage_pct"],
        "bh4_axis_capacity": row["bh4_axis_capacity"],
        "mthfr_combined_activity": row["mthfr_combined_activity"],
        "mthfr_compound_heterozygous": row["mthfr_compound_heterozygous"],
        "dopamine_synthesis_impact": row["dopamine_synthesis_impact"],
        "serotonin_synthesis_impact": row["serotonin_synthesis_impact"],
        "bh4_status": row["bh4_status"],
        "mthfr_combined_range": row["mthfr_combined_range"],
        "bh4_axis_range": row["bh4_axis_range"],
    }


def python_summary(counts: list[int]) -> dict:
    result = analyse(genotypes_for(counts))
    summary = dict(result["summary"])
    ranges = result["ranges"]
    return {
        "net_methylation_capacity": summary["net_methylation_capacity"],
        "nmc_coverage_pct": summary["nmc_coverage_pct"],
        "bh4_axis_capacity": summary["bh4_axis_capacity"],
        "mthfr_combined_activity": summary["mthfr_combined_activity"],
        "mthfr_compound_heterozygous": summary["mthfr_compound_heterozygous"],
        "dopamine_synthesis_impact": summary["dopamine_synthesis_impact"],
        "serotonin_synthesis_impact": summary["serotonin_synthesis_impact"],
        "bh4_status": ranges["bh4_status"],
        "mthfr_combined_range": ranges["mthfr_combined_range"],
        "bh4_axis_range": ranges["bh4_axis_range"],
    }


@pytest.mark.parametrize("axis", sorted({tuple(row["counts"][:3]) for row in SUMMARY_ROWS}))
def test_python_summary_matches_model(axis):
    """Every published field of `analyse`'s summary agrees with the model.

    Split by the state of the three axis SNPs, 64 tests of 52 rows each, so a
    failure names the assessments it disagrees on.
    """
    mismatches = []
    for row in SUMMARY_ROWS:
        if tuple(row["counts"][:3]) != axis:
            continue
        want = model_summary(row)
        got = python_summary(row["counts"])
        if got != want:
            differing = {k: (want[k], got[k]) for k in want if want[k] != got[k]}
            mismatches.append(f"{row['counts']}: model/code {differing}")
    assert mismatches == [], "\n".join(mismatches[:5])


def test_the_capacity_is_exact_integer_arithmetic():
    """The published capacity is `round(num / den)` on the model's integers.

    The skill accumulates the weighted sum as a `Fraction` over whole
    hundredths; the model sums the same hundredths on `Nat`. This checks the two
    land on the same integer for every row, including the rows where the exact
    value is a half — the ones that used to be settled by accumulated
    floating-point error, and by the order `PANEL` lists its SNPs in.
    """
    halves = 0
    for row in SUMMARY_ROWS:
        num, den = row["num"], row["den"]
        if den == 0:
            assert row["net_methylation_capacity"] is None, row["counts"]
            assert row["nmc_coverage_pct"] == 0, row["counts"]
            continue
        assert row["net_methylation_capacity"] == round_half_even(num, den), row["counts"]
        assert row["nmc_coverage_pct"] == den, row["counts"]
        if Fraction(num, den) * 2 % 2 == 1:
            halves += 1
    # A rule that never fires proves nothing: the half cases have to be in here.
    assert halves > 0, "no exact half in the space, so the tie rule is untested"


def test_no_band_is_published_without_the_snps_behind_it():
    """The rule this repository keeps finding broken, against the real Python.

    With nothing assessed the skill used to report a BH4 axis capacity of
    100/100 and both neurotransmitter pathways `Within Normal Range`; with
    rs1801131 alone it reported a Net Methylation Capacity of 100/100 at 35%
    coverage, and that 0.35 of panel weight is rs1801133's.
    """
    empty = analyse({})
    assert empty["summary"]["bh4_axis_capacity"] is None
    assert empty["summary"]["mthfr_combined_activity"] is None
    assert empty["summary"]["net_methylation_capacity"] is None
    assert empty["summary"]["nmc_coverage_pct"] == 0
    assert empty["summary"]["dopamine_synthesis_impact"] == INDETERMINATE
    assert empty["summary"]["serotonin_synthesis_impact"] == INDETERMINATE

    one = analyse({"rs1801131": "AA"})
    assert one["summary"]["mthfr_combined_activity"] is None
    assert one["summary"]["net_methylation_capacity"] is None
    assert one["summary"]["nmc_coverage_pct"] == 0


def test_every_published_summary_is_valid_json():
    """No figure reaches result.json as NaN, Infinity or a Fraction.

    `json.dumps(..., allow_nan=False)` raises on either of the first two, and on
    a `Fraction` at all, so this is the check that the house rule on valid JSON
    holds for every input in the space.
    """
    for row in SUMMARY_ROWS:
        json.dumps(analyse(genotypes_for(row["counts"])), allow_nan=False)
