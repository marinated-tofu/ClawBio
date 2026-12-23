"""Check nutrigx against the Lean model of its SNP calls and risk scores.

formal/lean/ClawBio/Nutrigx/ holds a Lean mirror of `extract_snp_genotypes`
and `compute_nutrient_risk_scores`. `ClawBio/Nutrigx/Rules.lean` proves the
rules over both of the mirror's input spaces with `decide`, and
`ClawBio/Nutrigx/Table.lean` writes the mirror's answer for every one of those
inputs to formal/nutrigx/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. A mismatch means the
model and the implementation have drifted apart, and whichever is wrong, the
pair can no longer be trusted. See formal/README.md.

Two input spaces:

* `calls` — every panel SNP against every two-base genotype and the no-call,
  476 rows.
* `scores` — every nutrient domain against every risk-count vector over its
  SNPs, 780 rows.

Both the skill and the model do the score arithmetic exactly — the skill
accumulates the weighted sum as a `Fraction` and rounds half up, the model
works in hundredths on `Nat` — so the published score is compared digit for
digit, not within a tolerance.
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "nutrigx"))

from extract_genotypes import extract_snp_genotypes  # noqa: E402
from score_variants import compute_nutrient_risk_scores  # noqa: E402

EXPECTED = ROOT / "formal" / "nutrigx" / "expected.generated.json"
PANEL = ROOT / "skills" / "nutrigx" / "data" / "snp_panel.json"

TABLE = json.loads(EXPECTED.read_text())
CALL_ROWS = TABLE["calls"]
SCORE_ROWS = TABLE["scores"]
PANEL_SNPS = json.loads(PANEL.read_text())
BY_RSID = {s["rsid"]: s for s in PANEL_SNPS}


def domain_snps(domain: str) -> list[dict]:
    return [s for s in PANEL_SNPS if s["nutrient_domain"] == domain]


def test_table_covers_every_panel_snp_and_domain():
    """Both input spaces cover the whole shipped panel.

    Model-side the sizes are pinned by `callInputsComplete` and
    `inputsComplete`; this is the same claim against the panel the skill
    actually loads, so adding a SNP without regenerating the table fails here.
    """
    assert {row["rsid"] for row in CALL_ROWS} == set(BY_RSID)
    # 17 genotypes per SNP: the no-call plus every ordered pair of bases.
    assert len(CALL_ROWS) == 17 * len(PANEL_SNPS)

    domains = {s["nutrient_domain"] for s in PANEL_SNPS}
    assert {row["domain"] for row in SCORE_ROWS} == domains
    # 4 states per SNP: not scored, 0, 1 or 2 copies of the risk allele.
    assert len(SCORE_ROWS) == sum(4 ** len(domain_snps(d)) for d in domains)


@pytest.mark.parametrize("rsid", sorted(BY_RSID))
def test_python_call_matches_model(rsid, capsys):
    """The real `extract_snp_genotypes` agrees with the model.

    One test per SNP, each covering every genotype the model allows, so a
    failure names each genotype it disagrees on rather than only the first.
    The real panel is passed in, so ref and risk alleles come from the shipped
    data; the genotype table holds one rsID, and the other SNPs come back
    `not_tested` and are ignored.
    """
    mismatches = []
    for row in CALL_ROWS:
        if row["rsid"] != rsid:
            continue
        call = extract_snp_genotypes({rsid: row["genotype"]}, PANEL_SNPS)[rsid]
        got = (call["status"], call["risk_count"], call["normalised"])
        want = (row["status"], row["risk_count"], row["normalised"])
        if got != want:
            mismatches.append(f"{rsid} {row['genotype']!r}: model {want} != code {got}")
    capsys.readouterr()  # the skill prints a warning line for each refused call
    assert mismatches == [], "\n".join(mismatches[:10])


def build_calls(snps: list[dict], counts: list[int]) -> dict:
    """The `snp_calls` dict for a risk-count vector.

    counts[i] is the number of risk alleles at the domain's i-th SNP, or -1
    when the SNP was not scored. `compute_nutrient_risk_scores` requires
    `status == "found"` and reads `risk_count` and `normalised`; everything
    else on a call is passed through to the report.
    """
    calls = {}
    for snp, count in zip(snps, counts, strict=True):
        found = count >= 0
        calls[snp["rsid"]] = {
            "rsid": snp["rsid"],
            "gene": snp["gene"],
            "status": "found" if found else "not_tested",
            "genotype": None,
            "normalised": None,
            "risk_allele": snp["risk_allele"],
            "risk_count": count if found else None,
            "nutrient_domain": snp["nutrient_domain"],
        }
    return calls


def hundredths(value) -> int | None:
    """A published score as a whole number of hundredths, exactly."""
    if value is None:
        return None
    exact = Fraction(str(value)) * 100
    assert exact.denominator == 1, f"{value} is not a whole number of hundredths"
    return exact.numerator


@pytest.mark.parametrize("domain", sorted({row["domain"] for row in SCORE_ROWS}))
def test_python_score_matches_model(domain):
    """The real `compute_nutrient_risk_scores` agrees with the model.

    Score, both ends of the range, category and coverage must all match
    exactly. Both sides compute the score as an exact rational and round half
    up, so there is no tolerance to allow for.
    """
    snps = domain_snps(domain)
    mismatches = []
    for row in SCORE_ROWS:
        if row["domain"] != domain:
            continue
        got = compute_nutrient_risk_scores(build_calls(snps, row["calls"]), snps)[domain]
        want = (
            row["scoreHundredths"],
            tuple(row["scoreRange"]) if row["scoreRange"] is not None else None,
            row["category"],
            row["tested"],
            row["missing"],
            row["coverage"],
        )
        mine = (
            hundredths(got["score"]),
            tuple(hundredths(v) for v in got["score_range"])
            if got["score_range"] is not None
            else None,
            got["category"],
            got["tested_snps"],
            got["missing_snps"],
            got["coverage"],
        )
        if mine != want:
            mismatches.append(f"{domain} {row['calls']}: model {want} != code {mine}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_the_exact_score_decides_the_category():
    """The category comes from the exact score, not from the rounded one.

    The skill compares the exact weighted ratio against 3.5 and 6.5, so no
    domain's tier can be decided by the last published digit. The rows where
    the exact score is a tie in the third decimal are the ones that used to be
    settled by accumulated floating-point error.
    """
    for row in SCORE_ROWS:
        if row["scoreHundredths"] is None or row["category"] == "Indeterminate":
            continue
        if row["scoreDen"] == 0:
            continue
        exact = Fraction(row["scoreNum"], row["scoreDen"])
        expected = "Low" if exact < Fraction(7, 2) else (
            "Moderate" if exact < Fraction(13, 2) else "Elevated"
        )
        assert row["category"] == expected, (row["domain"], row["calls"], float(exact))


def test_every_published_score_is_valid_json():
    """No score reaches result.json as NaN or Infinity.

    `json.dumps(..., allow_nan=False)` raises on either, so this is the check
    that the house rule on valid JSON holds for every input in the space.
    """
    for row in SCORE_ROWS:
        snps = domain_snps(row["domain"])
        got = compute_nutrient_risk_scores(build_calls(snps, row["calls"]), snps)
        json.dumps(got, allow_nan=False)
