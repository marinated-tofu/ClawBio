"""Check crispr-screen-triage against the Lean model of its triage rules.

formal/lean/ClawBio/Crispr/ holds a Lean mirror of how `triage_genes` turns
guide log2 fold changes and the two annotation columns into a priority score
and a `high` / `medium` / `watch` label. `Rules.lean` proves the monotonicity,
boundary and direction rules over that model, and `Findings.lean` records the
three it does not keep.

This test replays every input in the model's space through the real
`triage_genes` and requires identical output. A mismatch means the model and
the implementation have drifted, which is the usual way a verification effort
quietly stops meaning anything.

The model works on integers (log2 fold changes in thousandths, the median
doubled, the score in millionths), so each row has to be realised as real
counts. `counts_for` inverts `log2((treatment + 1) / (control + 1))` at a
control depth of 2**20, which is fine enough that `round(log2fc, 3)` lands
exactly on the model's thousandth; `test_every_guide_is_realised_exactly`
checks that rather than assuming it. See formal/README.md.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "crispr-screen-triage" / "crispr_screen_triage.py"
EXPECTED = ROOT / "formal" / "crispr" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("crispr_screen_triage_formal", SKILL)
crispr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crispr)

ROWS = json.loads(EXPECTED.read_text())

# Control depth for the realisation. 2**20 reads makes the relative error of
# the inverted count under 5e-7 in log2, three orders under the half
# thousandth that could move a rounded value.
DEPTH = 1 << 20

# The one row that is not realised at DEPTH: the low-coverage finding needs
# the guide to stay under the skill's own 100-read cutoff. 20 control reads
# and none after treatment is log2(1 / 21) = -4.392, exactly.
LOW_COVERAGE_LFC = -4392
LOW_COVERAGE_COUNTS = (20.0, 0.0)

# Half a unit of each of the model's scales, plus room for the float noise in
# the Python's own rounding.
HALF_UNIT = 0.0005 + 1e-9


def counts_for(lfc_milli: int) -> tuple[float, float]:
    """A (control, treatment) pair whose rounded log2 fold change is `lfc`."""
    if lfc_milli == LOW_COVERAGE_LFC:
        return LOW_COVERAGE_COUNTS
    return float(DEPTH - 1), float(round(DEPTH * 2 ** (lfc_milli / 1000)) - 1)


def guides(row: dict) -> list[dict]:
    """One guide row per log2 fold change, every annotation the same.

    `triage_genes` takes the mean of each annotation over a gene's guides, so
    giving every guide the same value makes the mean exact. The model's
    annotation values are all dyadic fractions for that reason.
    """
    ess = row["ess"] / 1000
    drug = row["drug"] / 1000
    out = []
    for index, lfc in enumerate(row["lfcs"]):
        control, treated = counts_for(lfc)
        out.append(
            {
                "guide_id": f"g{index}",
                "gene": "TESTGENE",
                "control_count": control,
                "treatment_count": treated,
                "essentiality": ess,
                "druggability": drug,
            }
        )
    return out


def gene_of(row: dict) -> dict:
    result = crispr.triage_genes(guides(row))
    assert len(result["genes"]) == 1, result["genes"]
    return result["genes"][0]


def describe(row: dict) -> str:
    return (
        f"{row['shape']}/median2={row['median2']}/ess={row['ess']}/drug={row['drug']}"
    )


def test_the_table_covers_the_whole_model_space():
    """801 rows: 800 enumerated genes plus the low-coverage finding.

    `ClawBio.Crispr.Rules.inputCount` and `inputsComplete` pin the same number
    on the Lean side, so dropping a row here to make a test pass would have to
    break a theorem first.
    """
    assert len(ROWS) == 801
    assert len({json.dumps(r, sort_keys=True) for r in ROWS}) == len(ROWS)
    assert {r["guideCount"] for r in ROWS} == {1, 2, 3, 4}


def test_every_guide_is_realised_exactly():
    """Each model log2 fold change is a real count pair, to the thousandth.

    Without this the conformance test below could pass on counts that are
    merely near the boundary the model says they are on.
    """
    mismatches = []
    for lfc in sorted({lfc for row in ROWS for lfc in row["lfcs"]}):
        control, treated = counts_for(lfc)
        got = round(math.log2((treated + 1.0) / (control + 1.0)), 3)
        if got != lfc / 1000:
            mismatches.append(f"{lfc}: realised as {got}")
    assert mismatches == []


@pytest.mark.parametrize("shape", ["one", "two", "three_flanked", "four_flanked"])
def test_python_matches_model(shape):
    """`triage_genes` agrees with the model on every input.

    One test per guide-list shape, each covering every median, essentiality
    and druggability, so a failure lists each input it disagrees on rather
    than only the first.
    """
    mismatches = []
    for row in ROWS:
        if row["shape"] != shape:
            continue
        gene = gene_of(row)
        model_median = row["median2"] / 2000
        model_score = row["score"] / 1_000_000
        if gene["priority"] != row["priority"]:
            mismatches.append(
                f"{describe(row)}: model {row['priority']!r} != code {gene['priority']!r}"
                f" (score {model_score} vs {gene['priority_score']})"
            )
        elif abs(gene["median_log2_fold_change"] - model_median) > HALF_UNIT:
            mismatches.append(
                f"{describe(row)}: median {model_median} != {gene['median_log2_fold_change']}"
            )
        elif abs(gene["priority_score"] - model_score) > HALF_UNIT:
            mismatches.append(
                f"{describe(row)}: score {model_score} != {gene['priority_score']}"
            )
        elif gene["guide_count"] != row["guideCount"]:
            mismatches.append(
                f"{describe(row)}: guides {row['guideCount']} != {gene['guide_count']}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_top_hits_match_the_model():
    """`top_hits` holds exactly the genes the model does not call `watch`.

    `ClawBio.Crispr.Rules.topHitIsNotWatch` is the Lean side of this.
    """
    for row in ROWS:
        result = crispr.triage_genes(guides(row))
        assert bool(result["top_hits"]) is (row["priority"] != "watch"), describe(row)
        assert result["summary"]["top_hit_count"] == len(result["top_hits"])


def test_low_coverage_finding_is_realised_as_a_low_count_guide():
    """The gene behind `Findings.lowCoverageCanBeHigh` is genuinely low coverage.

    20 control reads and none after treatment is 20 reads in total, under the
    skill's own `control + treatment < 100` cutoff, and the guide is flagged
    for it. The gene is still called `high`.
    """
    (row,) = [r for r in ROWS if r["lfcs"] == [LOW_COVERAGE_LFC]]
    result = crispr.triage_genes(guides(row))
    gene = result["genes"][0]
    assert gene["low_count_guides"] == 1
    assert gene["guide_count"] == 1
    assert gene["priority"] == "high" == row["priority"]


def test_the_median_ignores_the_flanking_guides():
    """The flanked shapes really do straddle the median with extreme guides.

    `SKILL.md` gives the reason for the median: "so one noisy guide cannot
    dominate". A mean would be dragged to the flank. Each flanked row carries
    guides at -9.0 and +9.0 log2, far outside every threshold, and must score
    the same as the unflanked row with the same median.
    """
    by_key = {(r["shape"], r["median2"], r["ess"], r["drug"]): r for r in ROWS}
    compared = 0
    for (shape, median2, ess, drug), row in by_key.items():
        plain = by_key.get(
            ({"three_flanked": "one", "four_flanked": "two"}.get(shape), median2, ess, drug)
        )
        if plain is None:
            continue
        assert gene_of(row)["priority"] == gene_of(plain)["priority"], describe(row)
        assert gene_of(row)["priority_score"] == gene_of(plain)["priority_score"]
        compared += 1
    assert compared == 400, compared
