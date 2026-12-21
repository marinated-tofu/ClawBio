"""Property tests and recorded defects for crispr-screen-triage.

The properties follow the table in AGENTS.md, "Property-based tests for maths
and parsing", for the triage score and the `_priority` step function. The
`xfail(strict=True)` tests at the bottom record defects found against this
code, each reproduced by running it rather than by reading it. They are
recorded and not patched: a change to a triage threshold is a
functional-genomics decision.

The same decision layer is mirrored in Lean under
`formal/lean/ClawBio/Crispr/`, where the properties below are proved over
every input in a boundary-value space rather than sampled, and the defects are
stated as theorems in `Findings.lean`.

Two of the usual probes have nothing to bite on here: the skill computes no
p-value, FDR or multiple-testing correction at all, by design (`SKILL.md`:
"This is not a canonical statistical screen caller"), so there is no
significance threshold to sit exactly on and no empty correction set. The
`low_count` flag is the only coverage check the skill makes, and
`test_a_low_coverage_gene_can_be_called_high` is what became of probing it.
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "crispr_screen_triage.py"


def load_module():
    spec = importlib.util.spec_from_file_location("crispr_screen_triage", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()

RANK = {"watch": 0, "medium": 1, "high": 2}

# Counts deep enough that a log2 fold change is not quantised by the counts.
DEPTH = float(1 << 20)

annotations = st.floats(0, 1)
nasty_annotations = (
    st.floats(0, 1)
    | st.just(float("nan"))
    | st.just(float("inf"))
    | st.just(float("-inf"))
)


def guide(gid: str, control: float, treated: float, ess: float, drug: float) -> dict:
    return {
        "guide_id": gid,
        "gene": "GENE",
        "control_count": control,
        "treatment_count": treated,
        "essentiality": ess,
        "druggability": drug,
    }


def from_lfcs(lfcs: list[float], ess: float, drug: float) -> list[dict]:
    """One guide per log2 fold change, at a depth that realises it exactly."""
    return [
        guide(f"g{i}", DEPTH - 1, round(DEPTH * 2**lfc) - 1, ess, drug)
        for i, lfc in enumerate(lfcs)
    ]


def call(lfcs: list[float], ess: float, drug: float) -> dict:
    return MODULE.triage_genes(from_lfcs(lfcs, ess, drug))["genes"][0]


# --------------------------------------------------------------------------
# Properties that hold.
# --------------------------------------------------------------------------


@given(
    lfcs=st.lists(st.floats(-8, 8), min_size=1, max_size=4),
    delta=st.floats(0, 4),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_more_depletion_is_never_a_weaker_call(lfcs, delta, ess, drug):
    """More evidence in one direction never moves the result the other way.

    Proved over the whole boundary-value space as
    `ClawBio.Crispr.Rules.moreDepletionNeverWeakens`.
    """
    deeper = [lfc - delta for lfc in lfcs]
    assert RANK[call(deeper, ess, drug)["priority"]] >= RANK[call(lfcs, ess, drug)["priority"]]


@given(
    lfcs=st.lists(st.floats(-8, 8), min_size=1, max_size=4),
    ess=annotations,
    bump=st.floats(0, 1),
    drug=annotations,
)
@settings(deadline=None)
def test_a_higher_annotation_is_never_a_weaker_call(lfcs, ess, bump, drug):
    """Same rule, in the two annotation directions."""
    assert RANK[call(lfcs, min(1.0, ess + bump), drug)["priority"]] >= RANK[
        call(lfcs, ess, drug)["priority"]
    ]
    assert RANK[call(lfcs, ess, min(1.0, drug + bump))["priority"]] >= RANK[
        call(lfcs, ess, drug)["priority"]
    ]


@given(
    lfcs=st.lists(st.floats(0, 8), min_size=1, max_size=4),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_annotations_alone_never_make_a_top_hit(lfcs, ess, drug):
    """A gene with no depletion and in-range annotations tops out at 0.45.

    This is the rule that keeps a gene with no screen signal out of
    `top_hits`. It holds only inside the 0-to-1 range `SKILL.md` documents;
    see `test_an_out_of_range_annotation_alone_makes_a_top_hit`.
    """
    assert call(lfcs, ess, drug)["priority"] == "watch"


@given(
    lfc=st.floats(0.001, 8),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_enrichment_is_never_a_stronger_call_than_depletion(lfc, ess, drug):
    """A depletion screen must not read an enrichment as a hit.

    A sign error in `max(0.0, -median_log2fc)` would make these equal.
    """
    assert RANK[call([lfc], ess, drug)["priority"]] <= RANK[call([-lfc], ess, drug)["priority"]]


@given(
    lfcs=st.lists(st.floats(-8, 8), min_size=2, max_size=5),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_output_does_not_depend_on_guide_order(lfcs, ess, drug):
    """A gene's call must not depend on the order of the rows in the CSV.

    Holds for every finite input. It does not hold when a count is `NaN`; see
    `test_a_nan_count_makes_the_call_depend_on_row_order`.
    """
    rows = from_lfcs(lfcs, ess, drug)
    first = MODULE.triage_genes(rows)["genes"][0]
    last = MODULE.triage_genes(rows[::-1])["genes"][0]
    assert (first["priority"], first["priority_score"]) == (
        last["priority"],
        last["priority_score"],
    )


@given(
    lfcs=st.lists(st.floats(-8, 8), min_size=1, max_size=4),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_the_score_is_finite_for_finite_input(lfcs, ess, drug):
    gene = call(lfcs, ess, drug)
    assert math.isfinite(gene["priority_score"])
    assert math.isfinite(gene["median_log2_fold_change"])


def test_a_gene_with_no_guides_is_rejected(tmp_path):
    """Empty input never produces a result at all."""
    empty = tmp_path / "empty.csv"
    empty.write_text(
        "guide_id,gene,control_count,treatment_count,essentiality,druggability\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="no guides"):
        MODULE.load_counts(empty)


# --------------------------------------------------------------------------
# Defects. Each is reproduced by running this code, and mirrored by a theorem
# in formal/lean/ClawBio/Crispr/Findings.lean.
# --------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "_priority never reads guide_count, so a single guide is enough for a "
        "high call. No screen method calls a gene on one guide: a lone dropout "
        "is as likely to be a cutting-site artefact or a cloning skew as a real "
        "fitness effect. Recorded, not patched: Findings.singleGuideCanBeHigh."
    ),
)
def test_a_single_guide_gene_is_not_called_high():
    """A gene with fewer than two guides never gets a confident hit call."""
    gene = call([-2.0], 0.0, 1.0)
    assert gene["guide_count"] == 1
    assert gene["priority_score"] == 1.35
    assert gene["priority"] != "high"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "triage_genes computes low_count = control + treatment < 100 for every "
        "guide and reports low_count_guides per gene, but _priority never "
        "consults it. 20 control reads and none after treatment is the classic "
        "low-coverage dropout artefact and is called high on its own. "
        "Recorded, not patched: Findings.lowCoverageCanBeHigh."
    ),
)
def test_a_low_coverage_gene_can_be_called_high():
    """A gene with no guide above the read cutoff never gets a confident call."""
    result = MODULE.triage_genes([guide("g0", 20.0, 0.0, 0.0, 0.0)])
    gene = result["genes"][0]
    assert gene["low_count_guides"] == gene["guide_count"] == 1
    assert gene["median_log2_fold_change"] == -4.392
    assert gene["priority"] != "high"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "load_counts coerces essentiality and druggability with float() and "
        "checks nothing else, so a column on another scale (a percentage, a raw "
        "DepMap or ChEMBL figure) passes into the weighted sum. A gene enriched "
        "two-fold with druggability 3.25 is a medium top hit and outranks a gene "
        "depleted to the documented -1.0 median. Recorded, not patched: "
        "Findings.outOfRangeAnnotationAloneIsATopHit."
    ),
)
def test_an_out_of_range_annotation_alone_makes_a_top_hit():
    """An annotation outside 0 to 1 never makes an undepleted gene a top hit."""
    enriched = call([2.0], 0.0, 3.25)
    assert enriched["priority"] == "watch"
    assert enriched["priority_score"] > call([-1.0], 0.0, 0.0)["priority_score"]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "An infinite annotation makes the score infinite, which clears both "
        "cutoffs, so NaN/infinity does reach a confident result: the first row "
        "of the AGENTS.md property table. float('inf') is what a division by a "
        "zero denominator upstream produces, and load_counts accepts it."
    ),
)
def test_an_infinite_annotation_never_produces_a_confident_call():
    """NaN and infinity never produce a confident result."""
    gene = call([-2.0], float("inf"), 0.0)
    assert gene["priority"] == "watch"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "A NaN count makes every comparison in sorted() false, so _median "
        "returns whichever element the input order leaves in the middle. The "
        "gene's label then depends on the order of the rows in the CSV: the "
        "same three guides give watch or high depending on which row is first. "
        "Output does not depend on input order, from the AGENTS.md table."
    ),
)
def test_a_nan_count_makes_the_call_depend_on_row_order():
    """A gene's call never depends on the order of its guides."""
    rows = [
        guide("g1", 1000.0, 10.0, 0.5, 0.5),
        guide("g2", float("nan"), 10.0, 0.5, 0.5),
        guide("g3", 1000.0, 900.0, 0.5, 0.5),
    ]
    calls = {
        MODULE.triage_genes(list(order))["genes"][0]["priority"]
        for order in itertools.permutations(rows)
    }
    assert calls == {"watch"}, calls


@pytest.mark.xfail(
    strict=True,
    reason=(
        "load_counts validates that the count columns are numeric but not that "
        "they are counts. A control count of -1 makes the denominator "
        "(control + 1.0) zero and triage_genes raises an uncaught "
        "ZeroDivisionError, so the CLI exits with a traceback rather than the "
        "'ERROR: ...' message every other malformed input gets. Any other "
        "negative count raises ValueError('math domain error'), which main() "
        "does catch but reports with no mention of the column or the row."
    ),
)
def test_a_negative_count_is_rejected_cleanly(tmp_path):
    """A malformed input is reported, not raised through the CLI."""
    bad = tmp_path / "negative.csv"
    bad.write_text(
        "guide_id,gene,control_count,treatment_count,essentiality,druggability\n"
        "g1,X,-1,10,0.5,0.5\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(bad), "--output", str(tmp_path / "out")],
        capture_output=True,
        text=True,
    )
    assert "Traceback" not in proc.stderr, proc.stderr
    assert proc.returncode == 2


@pytest.mark.xfail(
    strict=True,
    reason=(
        "json.dumps writes bare NaN and Infinity tokens, which RFC 8259 does "
        "not allow, so result.json stops being machine-readable for any strict "
        "parser (JSON.parse, jq, serde_json) as soon as one annotation is "
        "missing or infinite. Python's own json.load accepts them, which is why "
        "the skill's tests do not see it."
    ),
)
def test_result_json_is_valid_json_with_a_missing_annotation(tmp_path):
    """result.json parses under a strict JSON parser."""
    src = tmp_path / "nan.csv"
    src.write_text(
        "guide_id,gene,control_count,treatment_count,essentiality,druggability\n"
        "g1,X,1000,10,nan,0.5\n",
        encoding="utf-8",
    )
    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(src), "--output", str(out)],
        capture_output=True,
        text=True,
        check=True,
    )

    def reject(token: str):
        raise ValueError(f"not valid JSON: {token}")

    json.loads((out / "result.json").read_text(), parse_constant=reject)
