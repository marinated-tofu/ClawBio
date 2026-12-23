"""Check crispr-screen-triage against the Lean model of its triage rules.

formal/lean/ClawBio/Crispr/ holds a Lean mirror of how `triage_genes` turns
guide log2 fold changes, per-guide coverage and the two annotation columns
into a priority score, a `high` / `medium` / `watch` label and the reason a
label was withheld. `Rules.lean` proves the gate, monotonicity, boundary and
direction rules, most of them for every gene rather than only the enumerated
ones.

This test replays every input in the model's space through the real
`triage_genes` and requires identical output. A mismatch means the model and
the implementation have drifted, which is the usual way a verification effort
quietly stops meaning anything.

The model works on integers (log2 fold changes in thousandths, the median
doubled, the score in millionths), so each row has to be realised as real
counts. A well-covered guide is realised at a control depth of 2**20, which is
fine enough that `round(log2fc, 3)` lands exactly on the model's thousandth. A
low-coverage guide has under a hundred reads to express a ratio with, which is
three orders too coarse for an arbitrary thousandth, so the model's coverage
family uses only the few fold changes a shallow guide can land on exactly;
`SHALLOW` is that list and `test_every_guide_is_realised_exactly` checks it
rather than assuming it. See formal/README.md.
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

# Control depth for a well-covered guide. 2**20 reads makes the relative error
# of the inverted count under 5e-7 in log2, three orders under the half
# thousandth that could move a rounded value.
DEPTH = 1 << 20

# (control, treatment) for a guide under the skill's own LOW_COUNT_READS
# cutoff, by the log2 fold change in thousandths it has to realise.
#   0 reads against 0    -> log2(1 / 1)  =  0
#   3 reads against 0    -> log2(1 / 4)  = -2.000
#   20 reads against 0   -> log2(1 / 21) = -4.392, the dropout artefact that
#                           used to be called `high` on one shallow guide
SHALLOW = {0: (0.0, 0.0), -2000: (3.0, 0.0), -4392: (20.0, 0.0)}

# Half a unit of each of the model's scales, plus room for the float noise in
# the Python's own rounding.
HALF_UNIT = 0.0005 + 1e-9


def counts_for(lfc_milli: int, well_covered: bool) -> tuple[float, float]:
    """A (control, treatment) pair with this fold change and this coverage."""
    if well_covered:
        return float(DEPTH - 1), float(round(DEPTH * 2 ** (lfc_milli / 1000)) - 1)
    assert lfc_milli in SHALLOW, f"no shallow realisation for {lfc_milli}"
    return SHALLOW[lfc_milli]


def guides(row: dict) -> list[dict]:
    """One guide row per modelled guide, every annotation the same.

    `triage_genes` takes the mean of each annotation over a gene's guides, so
    giving every guide the same value makes the mean exact. The model's
    annotation values are all dyadic fractions for that reason.
    """
    ess = row["ess"] / 1000
    drug = row["drug"] / 1000
    out = []
    for index, modelled in enumerate(row["guides"]):
        control, treated = counts_for(modelled["lfc"], modelled["wellCovered"])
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


def result_of(row: dict) -> dict:
    result = crispr.triage_genes(guides(row))
    assert len(result["genes"]) == 1, result["genes"]
    return result


def describe(row: dict) -> str:
    return (
        f"{row['shape']}/median2={row['median2']}/covered={row['covered']}"
        f"/ess={row['ess']}/drug={row['drug']}"
    )


def test_the_table_covers_the_whole_model_space():
    """1,340 rows: 800 for the score, 540 for the evidence gate.

    `ClawBio.Crispr.Rules.inputCount` and `inputsComplete` pin the same numbers
    on the Lean side, so dropping a row here to make a test pass would have to
    break a theorem first.
    """
    assert len(ROWS) == 1340
    # The two families overlap on 40 rows: a single well-covered guide at the
    # two medians both families use (0 and -2.000). The same input appearing
    # in both is replayed twice and is harmless; what matters is that no row
    # is missing, which inputCount and inputsComplete pin on the Lean side.
    assert len({json.dumps(r, sort_keys=True) for r in ROWS}) == 1300
    assert {r["guideCount"] for r in ROWS} == {1, 2, 3, 4}
    assert {r["reason"] for r in ROWS} == {"", "insufficient_guides", "low_coverage"}
    assert {r["priority"] for r in ROWS} == {"watch", "medium", "high"}


def test_every_guide_is_realised_exactly():
    """Each modelled guide is a real count pair, to the thousandth.

    Without this the conformance test below could pass on counts that are
    merely near the boundary the model says they are on, or on a guide that
    the skill does not agree is low coverage.
    """
    mismatches = []
    seen = set()
    for row in ROWS:
        for modelled in row["guides"]:
            key = (modelled["lfc"], modelled["wellCovered"])
            if key in seen:
                continue
            seen.add(key)
            control, treated = counts_for(*key)
            got = round(math.log2((treated + 1.0) / (control + 1.0)), 3)
            if got != modelled["lfc"] / 1000:
                mismatches.append(f"{key}: realised as {got}")
            low_count = control + treated < crispr.LOW_COUNT_READS
            if low_count is modelled["wellCovered"]:
                mismatches.append(f"{key}: realised with low_count={low_count}")
    assert mismatches == []
    assert len(seen) > 20, seen


@pytest.mark.parametrize(
    "shape", ["one", "two", "three_flanked", "four_flanked", "flat_two", "flat_three"]
)
def test_python_matches_model(shape):
    """`triage_genes` agrees with the model on every input.

    One test per guide-list shape, each covering every median, coverage,
    essentiality and druggability, so a failure lists each input it disagrees
    on rather than only the first.
    """
    mismatches = []
    for row in ROWS:
        if row["shape"] != shape:
            continue
        gene = result_of(row)["genes"][0]
        model_median = row["median2"] / 2000
        model_score = row["score"] / 1_000_000
        model_reason = row["reason"] or None
        if gene["priority"] != row["priority"]:
            mismatches.append(
                f"{describe(row)}: model {row['priority']!r} != code {gene['priority']!r}"
                f" (score {model_score} vs {gene['priority_score']})"
            )
        elif gene["priority_reason"] != model_reason:
            mismatches.append(
                f"{describe(row)}: reason {model_reason!r} != {gene['priority_reason']!r}"
            )
        elif gene["well_covered_guides"] != row["wellCoveredCount"]:
            mismatches.append(
                f"{describe(row)}: covered {row['wellCoveredCount']} != "
                f"{gene['well_covered_guides']}"
            )
        elif gene["guide_count"] != row["guideCount"]:
            mismatches.append(
                f"{describe(row)}: guides {row['guideCount']} != {gene['guide_count']}"
            )
        elif abs(gene["median_log2_fold_change"] - model_median) > HALF_UNIT:
            mismatches.append(
                f"{describe(row)}: median {model_median} != {gene['median_log2_fold_change']}"
            )
        elif abs(gene["priority_score"] - model_score) > HALF_UNIT:
            mismatches.append(
                f"{describe(row)}: score {model_score} != {gene['priority_score']}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_top_hits_match_the_model():
    """`top_hits` holds exactly the genes the model does not call `watch`.

    `ClawBio.Crispr.Rules.topHitIsNotWatch` is the Lean side of this.
    """
    for row in ROWS:
        result = result_of(row)
        assert bool(result["top_hits"]) is (row["priority"] != "watch"), describe(row)
        assert result["summary"]["top_hit_count"] == len(result["top_hits"])
        assert result["summary"]["withheld_gene_count"] == (1 if row["reason"] else 0)


def test_a_withheld_gene_keeps_its_score_and_stays_visible():
    """The gate withholds the label, not the gene or its score.

    `ClawBio.Crispr.Rules.scoreIgnoresCoverage` and `gatedGeneIsWatch` are the
    Lean side. Checked here against every pair of rows that differ only in how
    many guides are well covered.
    """
    by_key = {}
    for row in ROWS:
        by_key.setdefault(
            (row["shape"], row["median2"], row["ess"], row["drug"]), []
        ).append(row)
    compared = 0
    for group in by_key.values():
        if len(group) < 2:
            continue
        scores = set()
        for row in group:
            gene = result_of(row)["genes"][0]
            assert len(result_of(row)["genes"]) == 1, "a withheld gene stays in the table"
            scores.add(gene["priority_score"])
            if row["reason"]:
                assert gene["priority"] == "watch", describe(row)
            compared += 1
        assert len(scores) == 1, f"{group[0]['shape']}: the score moved with coverage"
    assert compared == 580, compared


def test_the_gate_uses_the_skills_own_read_cutoff():
    """A gene is gated exactly when it has under two guides at the cutoff.

    `ClawBio.Crispr.Rules.noTopHitWithoutEvidenceEnumerated` is the Lean side.
    """
    for row in ROWS:
        gene = result_of(row)["genes"][0]
        well_covered = gene["guide_count"] - gene["low_count_guides"]
        assert well_covered == gene["well_covered_guides"] == row["wellCoveredCount"]
        if gene["priority"] != "watch":
            assert well_covered >= crispr.MIN_WELL_COVERED_GUIDES, describe(row)


def test_the_median_ignores_the_flanking_guides():
    """The flanked shapes really do straddle the median with extreme guides.

    `SKILL.md` gives the reason for the median: "so one noisy guide cannot
    dominate". A mean would be dragged to the flank. Each flanked row carries
    guides at -9.0 and +9.0 log2, far outside every threshold, and must give
    the same median and the same score as the unflanked row with the same
    median. The *label* can differ, because a one-guide gene is held back by
    the gate and a three-guide gene is not, which is the gate working.
    """
    by_key = {(r["shape"], r["median2"], r["ess"], r["drug"]): r for r in ROWS}
    compared = 0
    for (shape, median2, ess, drug), row in by_key.items():
        plain = by_key.get(
            ({"three_flanked": "one", "four_flanked": "two"}.get(shape), median2, ess, drug)
        )
        if plain is None:
            continue
        flanked_gene = result_of(row)["genes"][0]
        plain_gene = result_of(plain)["genes"][0]
        assert flanked_gene["priority_score"] == plain_gene["priority_score"], describe(row)
        assert (
            flanked_gene["median_log2_fold_change"]
            == plain_gene["median_log2_fold_change"]
        )
        compared += 1
    assert compared == 400, compared
