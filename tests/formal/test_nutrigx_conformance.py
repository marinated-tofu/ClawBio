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

The score rows carry the exact score as a fraction (`scoreNum / scoreDen` on
the 0-10 scale) as well as the model's rounding of it. The skill divides and
rounds in binary floating point, so the model cannot claim the last published
digit; `test_published_score_is_the_exact_rounding` is the strict xfail that
records where the two part company, and the main test requires the Python's
score to be *some* correct rounding of the exact value.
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
    capsys.readouterr()  # the skill prints a warning line for each mismatch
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


def exact_score(row) -> Fraction | None:
    """The score the metric defines, with no rounding: `scoreNum / scoreDen`."""
    if row["scoreDen"] == 0:
        return None
    return Fraction(row["scoreNum"], row["scoreDen"])


@pytest.mark.parametrize("domain", sorted({row["domain"] for row in SCORE_ROWS}))
def test_python_score_matches_model(domain):
    """The real `compute_nutrient_risk_scores` agrees with the model.

    Category, coverage counts and the coverage line must match exactly. The
    published score must be a correct rounding of the exact value to two
    decimals, i.e. within half of the last digit.
    """
    snps = domain_snps(domain)
    mismatches = []
    for row in SCORE_ROWS:
        if row["domain"] != domain:
            continue
        got = compute_nutrient_risk_scores(build_calls(snps, row["calls"]), snps)[domain]
        want = (row["category"], row["tested"], row["missing"], row["coverage"])
        mine = (got["category"], got["tested_snps"], got["missing_snps"], got["coverage"])
        if mine != want:
            mismatches.append(f"{domain} {row['calls']}: model {want} != code {mine}")
            continue
        exact = exact_score(row)
        if (got["score"] is None) != (row["scoreHundredths"] is None):
            mismatches.append(
                f"{domain} {row['calls']}: model score {row['scoreHundredths']} "
                f"!= code {got['score']}"
            )
        elif got["score"] is not None:
            if exact is None:
                # No weight behind the domain: the skill reports a flat 0.0.
                if got["score"] != 0.0:
                    mismatches.append(f"{domain} {row['calls']}: expected 0.0, got {got['score']}")
            elif abs(Fraction(str(got["score"])) - exact) > Fraction(1, 200):
                mismatches.append(
                    f"{domain} {row['calls']}: code {got['score']} is not a rounding "
                    f"of the exact {float(exact)}"
                )
    assert mismatches == [], "\n".join(mismatches[:10])


@pytest.mark.xfail(
    reason=(
        "Found by the Lean model: the published score is "
        "round((weighted_sum / max_possible) * 10, 2) in binary floating point, so at "
        "an exact tie in the third decimal the last digit is decided by accumulated "
        "float error rather than by the metric. Eight of the 780 inputs are exact "
        "ties and two of them round the opposite way from the other six: vitamin_d "
        "(0, 1, 1) is exactly 3.125 and is published as 3.12, while vitamin_d "
        "(1, 2, 2) is exactly 8.125 and is published as 8.13. Reordering the rows of "
        "a --panel JSON changes the published score of the same genotypes by 0.01. "
        "No category moves on the shipped panel, because no exact score comes within "
        "0.005 of 3.5 or 6.5; a new SNP or weight could put one there. Recorded, not "
        "patched: see formal/lean/ClawBio/Nutrigx/Findings.lean."
    ),
    strict=True,
)
def test_published_score_is_the_exact_rounding():
    """The published score is the exact score rounded to two decimals."""
    offenders = []
    for row in SCORE_ROWS:
        if row["scoreHundredths"] is None or row["scoreDen"] == 0:
            continue
        snps = domain_snps(row["domain"])
        got = compute_nutrient_risk_scores(build_calls(snps, row["calls"]), snps)[row["domain"]]
        if Fraction(str(got["score"])) != Fraction(row["scoreHundredths"], 100):
            offenders.append(
                (row["domain"], row["calls"], got["score"], row["scoreHundredths"] / 100)
            )
    assert offenders == [], offenders[:5]
