"""Property tests and recorded defects for crispr-screen-triage.

The properties follow the table in AGENTS.md, "Property-based tests for maths
and parsing", for the triage score and the `_priority` step function. The
tests below the first divider began as strict xfails recording defects found
against this code; the code is fixed and the markers are gone, so each one now
guards the fix. Each defect's docstring says what the old behaviour was.

The same decision layer is mirrored in Lean under
`formal/lean/ClawBio/Crispr/`, where the properties below are proved over
every input in a boundary-value space rather than sampled.

Two of the usual probes have nothing to bite on here: the skill computes no
p-value, FDR or multiple-testing correction at all, by design (`SKILL.md`:
"This is not a canonical statistical screen caller"), so there is no
significance threshold to sit exactly on and no empty correction set. The
`low_count` flag is the only coverage check the skill makes, and the evidence
gate below is what became of probing it.
"""

from __future__ import annotations

import importlib.util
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
    `top_hits`. It holds because `load_counts` and `triage_genes` now refuse
    an annotation outside the 0-to-1 range `SKILL.md` documents; see
    `test_an_out_of_range_annotation_is_refused`.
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
    # And nothing downstream assumes a gene exists: `_median` is only ever
    # reached through a gene that has at least one guide.
    result = MODULE.triage_genes([])
    assert result["genes"] == result["guides"] == result["top_hits"] == []
    assert result["summary"] == {
        "gene_count": 0,
        "guide_count": 0,
        "top_hit_count": 0,
        "withheld_gene_count": 0,
    }


def test_a_genes_annotations_are_the_mean_over_its_guides():
    """The annotations are per gene but supplied per guide row.

    `SKILL.md` says the gene value is the mean, so rows that disagree are
    averaged rather than refused. Pinned here because nothing else states what
    happens when a file gives one gene two different druggabilities.
    """
    rows = [
        guide("g0", DEPTH - 1, round(DEPTH * 2**-2.0) - 1, 1.0, 1.0),
        guide("g1", DEPTH - 1, round(DEPTH * 2**-2.0) - 1, 0.0, 0.0),
    ]
    gene = MODULE.triage_genes(rows)["genes"][0]
    assert gene["essentiality"] == gene["druggability"] == 0.5


# --------------------------------------------------------------------------
# The evidence gate, and the input checks. Each test below was a strict xfail
# against the earlier code; the marker is gone because the behaviour is fixed.
# --------------------------------------------------------------------------


def test_a_single_guide_gene_is_not_called_high():
    """A gene with fewer than two guides never gets a confident hit call.

    A lone dropout is as likely to be a cutting-site artefact, an off-target
    effect or a cloning skew as a real fitness effect, so no screen method
    calls a gene on one guide. The score is still reported: only the label is
    withheld, and the gene stays in the table.

    Proved over the whole model space as
    `ClawBio.Crispr.Rules.topHitNeedsTwoWellCoveredGuides`.
    """
    result = MODULE.triage_genes(from_lfcs([-2.0], 0.0, 1.0))
    gene = result["genes"][0]
    assert gene["guide_count"] == 1
    assert gene["priority_score"] == 1.35, "the score itself is unchanged"
    assert gene["priority"] == "watch"
    assert gene["priority_reason"] == "insufficient_guides"
    assert result["top_hits"] == []
    assert result["genes"] == [gene], "a withheld gene stays visible"


def test_a_low_coverage_gene_is_not_called_high():
    """A gene with too few well-covered guides never gets a confident call.

    `triage_genes` has always computed `low_count = control + treatment < 100`
    per guide; now a gene needs `MIN_WELL_COVERED_GUIDES` guides above that
    cutoff before `_priority` is consulted. 20 control reads and none after
    treatment is a 4.4-fold log2 dropout on 20 reads, which is the classic
    low-coverage artefact.
    """
    result = MODULE.triage_genes(
        [guide("g0", 20.0, 0.0, 0.0, 0.0), guide("g1", 21.0, 0.0, 0.0, 0.0)]
    )
    gene = result["genes"][0]
    assert gene["guide_count"] == 2
    assert gene["low_count_guides"] == 2
    assert gene["well_covered_guides"] == 0
    assert gene["median_log2_fold_change"] == -4.425
    assert gene["priority_score"] > 1.35, "the score still says depleted"
    assert gene["priority"] == "watch"
    assert gene["priority_reason"] == "low_coverage"


def test_one_well_covered_guide_out_of_three_is_still_low_coverage():
    """The gate counts well-covered guides, not guides."""
    result = MODULE.triage_genes(
        [
            guide("g0", DEPTH - 1, round(DEPTH * 2**-2.0) - 1, 0.0, 1.0),
            guide("g1", 20.0, 0.0, 0.0, 1.0),
            guide("g2", 20.0, 0.0, 0.0, 1.0),
        ]
    )
    gene = result["genes"][0]
    assert (gene["guide_count"], gene["well_covered_guides"]) == (3, 1)
    assert gene["priority_reason"] == "low_coverage"
    assert gene["priority"] == "watch"


def test_two_well_covered_guides_are_enough_for_a_hit():
    """The gate does not hide a real hit: the check against over-correction."""
    result = MODULE.triage_genes(from_lfcs([-2.0, -2.0], 0.0, 1.0))
    gene = result["genes"][0]
    assert (gene["guide_count"], gene["well_covered_guides"]) == (2, 2)
    assert gene["priority_reason"] is None
    assert gene["priority"] == "high"
    assert result["top_hits"] == [gene]


@given(
    lfcs=st.lists(st.floats(-8, 8), min_size=1, max_size=4),
    covered=st.lists(st.booleans(), min_size=1, max_size=4),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_a_top_hit_always_has_two_well_covered_guides(lfcs, covered, ess, drug):
    """The gate, as a property over mixed coverage.

    A low-coverage guide cannot carry an arbitrary fold change — there are not
    enough reads to express the ratio — so each guide here is either deep or
    shallow at the same nominal fold change, and only the coverage varies.
    """
    rows = []
    for index, (lfc, deep) in enumerate(zip(lfcs, covered)):
        depth = DEPTH if deep else 20.0
        treated = max(0.0, round(depth * 2**lfc) - 1)
        rows.append(guide(f"g{index}", depth - 1, treated, ess, drug))
    result = MODULE.triage_genes(rows)
    gene = result["genes"][0]
    if gene["priority"] != "watch":
        assert gene["well_covered_guides"] >= MODULE.MIN_WELL_COVERED_GUIDES
        assert gene["priority_reason"] is None
    assert gene["well_covered_guides"] == gene["guide_count"] - gene["low_count_guides"]


@given(
    control=st.floats(0, 1e6),
    treated=st.floats(0, 1e6),
    ess=annotations,
    drug=annotations,
)
@settings(deadline=None)
def test_every_in_range_input_is_accepted(control, treated, ess, drug):
    """No valid input is refused: the other check against over-correction.

    Any finite non-negative counts and any annotations in 0 to 1 are scored.
    """
    gene = MODULE.triage_genes([guide("g0", control, treated, ess, drug)])["genes"][0]
    assert math.isfinite(gene["priority_score"])
    assert gene["priority"] == "watch", "one guide, so the gate holds it"


# --------------------------------------------------------------------------
# Input checks. Every one of these raises through load_counts' existing clean
# error path, so the CLI reports it and exits 2 rather than raising.
# --------------------------------------------------------------------------


def write_csv(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "input.csv"
    path.write_text(
        "guide_id,gene,control_count,treatment_count,essentiality,druggability\n" + body,
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    "body, column",
    [
        ("g1,X,1000,10,nan,0.5\n", "essentiality"),
        ("g1,X,1000,10,inf,0.5\n", "essentiality"),
        ("g1,X,1000,10,0.5,-inf\n", "druggability"),
        ("g1,X,nan,10,0.5,0.5\n", "control_count"),
        ("g1,X,1000,inf,0.5,0.5\n", "treatment_count"),
    ],
)
def test_a_non_finite_value_is_refused_naming_the_row_and_column(tmp_path, body, column):
    """NaN and infinity never reach the arithmetic.

    A NaN makes every comparison in `sorted()` false, so `_median` returned
    whichever guide the row order left in the middle, and a gene's label
    depended on the order of the rows in the CSV. An infinite annotation made
    the score infinite, which cleared both cutoffs.
    """
    with pytest.raises(ValueError, match=f"Row 2: column {column} must be a finite number"):
        MODULE.load_counts(write_csv(tmp_path, body))


@pytest.mark.parametrize("value", ["-1", "-0.001", "1.001", "3.25", "100"])
def test_an_out_of_range_annotation_is_refused(tmp_path, value):
    """An annotation outside 0 to 1 is refused, naming the row and column.

    `load_counts` used to coerce these columns with `float()` and check
    nothing else, so a column on another scale (a percentage, a raw DepMap or
    ChEMBL figure, a sign error) passed into the weighted sum, and a gene
    enriched two-fold with druggability 3.25 was reported as a top hit.
    """
    with pytest.raises(ValueError, match="Row 2: column druggability must be between 0 and 1"):
        MODULE.load_counts(write_csv(tmp_path, f"g1,X,1000,10,0.5,{value}\n"))


@pytest.mark.parametrize("body, column", [
    ("g1,X,-1,10,0.5,0.5\n", "control_count"),
    ("g1,X,-5,10,0.5,0.5\n", "control_count"),
    ("g1,X,10,-1,0.5,0.5\n", "treatment_count"),
])
def test_a_negative_count_is_refused(tmp_path, body, column):
    """A negative count is refused rather than raising out of the arithmetic.

    A control count of -1 made the denominator `control + 1.0` zero and
    `triage_genes` raised an uncaught `ZeroDivisionError`; anything more
    negative raised `ValueError("math domain error")` from `math.log2`.
    """
    with pytest.raises(ValueError, match=f"Row 2: column {column} must not be negative"):
        MODULE.load_counts(write_csv(tmp_path, body))


@pytest.mark.parametrize("body", [
    "g1,X,-1,10,0.5,0.5\n",
    "g1,X,1000,10,nan,0.5\n",
    "g1,X,1000,10,0.5,3.25\n",
    "g1,X,1000,notanumber,0.5,0.5\n",
])
def test_the_cli_reports_a_bad_value_without_a_traceback(tmp_path, body):
    """Every refusal goes through the CLI's existing clean error path."""
    proc = subprocess.run(
        [
            sys.executable,
            str(MODULE_PATH),
            "--input",
            str(write_csv(tmp_path, body)),
            "--output",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert "Traceback" not in proc.stderr, proc.stderr
    assert proc.stderr.startswith("ERROR: Row 2: column "), proc.stderr
    assert proc.returncode == 2
    assert not (tmp_path / "out").exists(), "nothing is written for a refused input"


def test_triage_genes_refuses_a_bad_value_when_called_as_a_library(tmp_path):
    """The check is not only in the file reader.

    `triage_genes` is importable and the Lean mirror in formal/lean models it,
    not `load_counts`, so the same values are refused here, named by guide.
    """
    with pytest.raises(ValueError, match="Guide 'g0': column essentiality must be a finite"):
        MODULE.triage_genes([guide("g0", 1000.0, 10.0, float("nan"), 0.5)])
    with pytest.raises(ValueError, match="Guide 'g0': column control_count must not be negative"):
        MODULE.triage_genes([guide("g0", -1.0, 10.0, 0.5, 0.5)])


def test_result_json_is_strictly_valid(tmp_path):
    """result.json parses under a parser that rejects NaN and Infinity.

    RFC 8259 has no NaN or Infinity token, so a strict parser (JSON.parse, jq,
    serde_json) rejected the whole file as soon as one annotation was missing.
    The writer now passes `allow_nan=False`, which would raise rather than
    write one.
    """
    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        capture_output=True,
        text=True,
        check=True,
    )

    def reject(token: str):
        raise ValueError(f"not valid JSON: {token}")

    parsed = json.loads((out / "result.json").read_text(), parse_constant=reject)
    assert parsed["summary"]["withheld_gene_count"] == 0


def test_a_repeated_guide_id_is_refused(tmp_path):
    """One row per guide: a repeated guide_id is an error, not two guides.

    Found while attacking the evidence gate. A duplicated row counted one
    sgRNA twice, so a single well-covered guide pasted in twice cleared the
    two-guide gate and was called `high` again. It also skews the median,
    which is why the check is in `triage_genes` and not only in the reader.
    """
    body = "g1,X,1048575,262143,0.0,1.0\n" * 2
    with pytest.raises(ValueError, match="Row 3: guide_id 'g1' appears more than once"):
        MODULE.load_counts(write_csv(tmp_path, body))
    rows = [
        guide("g1", DEPTH - 1, round(DEPTH * 2**-2.0) - 1, 0.0, 1.0),
        guide("g1", DEPTH - 1, round(DEPTH * 2**-2.0) - 1, 0.0, 1.0),
    ]
    with pytest.raises(ValueError, match=r"guide_id appears more than once: \['g1'\]"):
        MODULE.triage_genes(rows)


def test_the_report_table_agrees_with_result_json(tmp_path):
    """Every number in report.md is the number in result.json.

    The report is rendered from the same rounded values, so this is an
    invariant of the writer rather than of the maths; it is the one the reader
    of the report actually relies on.
    """
    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads((out / "result.json").read_text())
    table = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in (out / "report.md").read_text().splitlines()
        if line.startswith("| ") and not line.startswith("| Rank")
    ]
    assert len(table) == len(result["genes"])
    for row, gene in zip(table, result["genes"]):
        _rank, name, guides_, median, ess, drug, score, priority, reason = row
        assert name == gene["gene"]
        assert int(guides_) == gene["guide_count"]
        assert float(median) == gene["median_log2_fold_change"]
        assert float(ess) == gene["essentiality"]
        assert float(drug) == gene["druggability"]
        assert float(score) == gene["priority_score"]
        assert priority == gene["priority"]
        assert reason == MODULE.PRIORITY_REASONS.get(gene["priority_reason"], "")
