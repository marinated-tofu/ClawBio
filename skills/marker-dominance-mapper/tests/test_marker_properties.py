"""Property-based tests for marker-dominance-mapper's region assignment.

AGENTS.md asks for a Hypothesis property on code that computes or converts,
and names four of the properties below in its table: "NaN, infinity and empty
input never produce a confident result", "evidence for one allele is never
read from another" (here: one marker's label is never read off another
marker's column), "more evidence in one direction never moves the result the
other way", and "output does not depend on input order".

Everything here runs against the shipped module. The `xfail(strict=True)`
tests are defects, each one also stated as a theorem in
`formal/lean/ClawBio/Marker/Findings.lean`; if one starts passing the defect
was fixed and the test has to change, so the suite fails rather than going
quiet.
"""

from __future__ import annotations

import importlib.util
import itertools
import math
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "marker_dominance_mapper.py"

REGIONS = {"tumor_core", "immune_edge", "stromal_zone", "proliferative_core"}
HOTSPOT_REGIONS = {"tumor_core", "proliferative_core"}


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
MARKERS = list(MODULE.MARKERS)


def spot(levels, spot_id="SPOT", total_counts=100.0):
    row = {"spot_id": spot_id, "x": 0.0, "y": 0.0, "total_counts": float(total_counts)}
    row.update(dict(zip(MARKERS, (float(v) for v in levels), strict=True)))
    return row


def region_of(levels) -> str:
    return str(MODULE.map_spots([spot(levels)])["spots"][0]["region"])


def hotspot_of(levels) -> bool:
    return bool(MODULE.map_spots([spot(levels)])["spots"][0]["hotspot"])


# Counts, as the demo data has them: non-negative whole numbers.
counts = st.integers(min_value=0, max_value=5000)
count_vectors = st.lists(counts, min_size=len(MARKERS), max_size=len(MARKERS))

# The same, with NaN and the infinities that load_spots lets through.
dirty_levels = counts | st.sampled_from([float("nan"), float("inf"), float("-inf")])
dirty_vectors = st.lists(dirty_levels, min_size=len(MARKERS), max_size=len(MARKERS))


# --- Properties that hold -------------------------------------------------


@given(count_vectors)
@settings(deadline=None)
def test_every_spot_gets_exactly_one_documented_region(levels):
    """No spot falls through to a default or to an empty label."""
    result = MODULE.map_spots([spot(levels)])
    assert len(result["spots"]) == 1
    assert result["spots"][0]["region"] in REGIONS


@given(dirty_vectors)
@settings(deadline=None)
def test_hotspot_flag_always_agrees_with_the_region(levels):
    """The report defines a hotspot by its region, so the two never disagree."""
    s = MODULE.map_spots([spot(levels)])["spots"][0]
    assert bool(s["hotspot"]) == (s["region"] in HOTSPOT_REGIONS)


@given(st.sampled_from(MARKERS), st.integers(1, 5000), st.integers(0, 5000))
@settings(deadline=None)
def test_the_region_names_the_marker_that_dominates(marker, top, rest):
    """A region label is never read off a marker other than the winning one.

    One marker strictly above the rest: the label has to be that marker's.
    """
    top = rest + top  # strictly greater than every other level
    levels = [top if m == marker else rest for m in MARKERS]
    expected = {
        "EPCAM": "tumor_core",
        "PTPRC": "immune_edge",
        "COL1A1": "stromal_zone",
        "MKI67": "proliferative_core",
    }[marker]
    assert region_of(levels) == expected


@given(st.sampled_from(MARKERS), st.integers(0, 2000), st.integers(1, 2000), st.integers(0, 2000))
@settings(deadline=None)
def test_raising_a_marker_never_moves_the_label_to_another_marker(marker, base, bump, rest):
    """More evidence for one marker never moves the call to a different one.

    AGENTS.md's monotonicity property, in the shape this skill has: if a marker
    already dominates, giving it more counts cannot take its label away.
    """
    top = rest + base + 1
    levels = [top if m == marker else rest for m in MARKERS]
    before = region_of(levels)
    levels = [top + bump if m == marker else rest for m in MARKERS]
    assert region_of(levels) == before


@given(st.lists(count_vectors, min_size=1, max_size=6), st.integers(0, 719))
@settings(deadline=None, max_examples=50)
def test_a_spots_region_does_not_depend_on_its_row_position(rows, which):
    """`map_spots` walks the rows in file order; the label must not."""
    spots = [spot(levels, f"S{i}") for i, levels in enumerate(rows)]
    base = {s["spot_id"]: s["region"] for s in MODULE.map_spots(spots)["spots"]}
    perms = list(itertools.permutations(range(len(spots))))
    perm = perms[which % len(perms)]
    shuffled = [spots[i] for i in perm]
    got = {s["spot_id"]: s["region"] for s in MODULE.map_spots(shuffled)["spots"]}
    assert got == base


@given(st.lists(count_vectors, min_size=1, max_size=6), st.integers(0, 719))
@settings(deadline=None, max_examples=50)
def test_region_summary_order_does_not_depend_on_row_order(rows, which):
    """The summary sorts by (-spot_count, priority), which is a total order."""
    spots = [spot(levels, f"S{i}") for i, levels in enumerate(rows)]
    base = [r["region"] for r in MODULE.map_spots(spots)["regions"]]
    perms = list(itertools.permutations(range(len(spots))))
    perm = perms[which % len(perms)]
    got = [r["region"] for r in MODULE.map_spots([spots[i] for i in perm])["regions"]]
    assert got == base


@given(st.lists(st.tuples(count_vectors, st.integers(0, 10**6)), min_size=1, max_size=6),
       st.integers(0, 719))
@settings(deadline=None, max_examples=50)
def test_mean_total_counts_is_row_order_independent_for_whole_counts(rows, which):
    """With whole counts the running float sum is exact, so the mean is stable.

    The companion xfail below shows it is not stable once the counts are not
    whole numbers.
    """
    spots = [spot(levels, f"S{i}", tc) for i, (levels, tc) in enumerate(rows)]
    base = {r["region"]: r["mean_total_counts"] for r in MODULE.map_spots(spots)["regions"]}
    perms = list(itertools.permutations(range(len(spots))))
    perm = perms[which % len(perms)]
    got = {
        r["region"]: r["mean_total_counts"]
        for r in MODULE.map_spots([spots[i] for i in perm])["regions"]
    }
    assert got == base


# --- Defects, pinned ------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 1. load_spots accepts a CSV cell of 'nan', 'inf' or '1e400' "
        "because it only requires float() to succeed, and _region_for then "
        "calls max(values, key=values.get). CPython's max takes the first "
        "element as the incumbent and replaces it only on a strict '>', and "
        "every IEEE-754 comparison with a NaN is false, so a NaN EPCAM level "
        "is never displaced. A spot with no marker measured at all, and a spot "
        "whose only signal is PTPRC but whose EPCAM cell is NaN, are both "
        "reported as tumor_core with hotspot=true. Missing data is reported as "
        "a confident tumour hotspot. See "
        "formal/lean/ClawBio/Marker/Findings.lean, section 1."
    ),
)
@given(dirty_vectors)
@settings(deadline=None)
@example([float("nan")] * len(MARKERS))
@example([float("nan"), 7, 1, 1])
def test_a_missing_marker_level_never_produces_a_confident_hotspot(levels):
    """AGENTS.md: NaN, infinity and empty input never produce a confident result."""
    if not any(isinstance(v, float) and not math.isfinite(v) for v in levels):
        return
    assert not hotspot_of(levels)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 2. A spot whose top marker level is shared by two or more "
        "markers has no dominant marker, but max() returns whichever MARKERS "
        "lists first, which is EPCAM, whose region is tumor_core, which is a "
        "hotspot. An all-zero spot -- background, or a spot off the tissue -- "
        "is therefore reported as a tumour-core hotspot, and no field in the "
        "output records that the call was a tie. See "
        "formal/lean/ClawBio/Marker/Findings.lean, section 2."
    ),
)
@given(st.integers(0, 5000))
@settings(deadline=None)
@example(0)
def test_a_tied_spot_is_not_reported_as_a_confident_hotspot(level):
    """A spot with all four markers equal has no dominant marker."""
    assert not hotspot_of([level] * len(MARKERS))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 3. load_spots does not reject negative marker counts, and a "
        "spot whose markers are all negative is still handed to _region_for, "
        "which picks the least negative one. A spot with no positive count in "
        "any marker is reported as a confident region, and when the maximum is "
        "EPCAM or MKI67, as a hotspot. Counts cannot be negative, so this input "
        "should be rejected at load time. See "
        "formal/lean/ClawBio/Marker/Findings.lean, section 3."
    ),
)
@given(st.lists(st.integers(-5000, -1), min_size=len(MARKERS), max_size=len(MARKERS)))
@settings(deadline=None)
@example([-1, -2, -3, -4])
def test_negative_marker_counts_are_rejected(levels):
    """Counts are non-negative by construction; a negative column is bad input."""
    with pytest.raises(ValueError):
        MODULE.load_spots(_csv_with(levels))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 4. Exchanging two markers' levels should exchange their region "
        "labels, since the label is supposed to say which marker dominates. It "
        "does not when the two swapped levels are the top level: EPCAM=7, "
        "PTPRC=7 is tumor_core, and so is PTPRC=7, EPCAM=7. The label is "
        "reporting the position of the column in MARKERS, not the data. This is "
        "a consequence of finding 2, not an independent defect: swapSymmetry in "
        "formal/lean/ClawBio/Marker/Rules.lean proves the property holds once "
        "ties and missing levels are excluded. See Findings.lean, section 4."
    ),
)
@given(count_vectors, st.integers(0, 5), st.integers(0, 5))
@settings(deadline=None)
@example([7, 7, 1, 1], 0, 1)
def test_swapping_two_markers_levels_swaps_their_labels(levels, i, j):
    marker_region = {
        "EPCAM": "tumor_core",
        "PTPRC": "immune_edge",
        "COL1A1": "stromal_zone",
        "MKI67": "proliferative_core",
    }
    pairs = [(a, b) for a in range(len(MARKERS)) for b in range(a + 1, len(MARKERS))]
    a, b = pairs[(i * len(MARKERS) + j) % len(pairs)]
    swapped = list(levels)
    swapped[a], swapped[b] = swapped[b], swapped[a]
    before = region_of(levels)
    after = region_of(swapped)
    winner = next(m for m, r in marker_region.items() if r == before)
    if winner == MARKERS[a]:
        winner = MARKERS[b]
    elif winner == MARKERS[b]:
        winner = MARKERS[a]
    assert after == marker_region[winner]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 5. map_spots accumulates mean_total_counts as a running float "
        "and divides at the end, so the reported mean depends on the order the "
        "rows came in. With whole counts the sum is exact and nothing moves; "
        "with non-integral total_counts (library-size-normalised input) it "
        "does: total_counts of 1.601, 1.874, 0.046, 0.851, 0.203 in one order "
        "reports a mean of 0.92 and in another 0.91. Low impact -- one hundredth "
        "on a summary statistic, not on any region call -- but the output is not "
        "a function of the input set. meanIsRowOrderIndependent in "
        "formal/lean/ClawBio/Marker/Rules.lean is the exact-arithmetic claim."
    ),
)
def test_mean_total_counts_is_row_order_independent():
    levels = [10, 1, 1, 1]
    totals = [1.601, 1.874, 0.046, 0.851, 0.203]
    means = set()
    for perm in itertools.permutations(range(len(totals))):
        spots = [spot(levels, f"S{i}", totals[i]) for i in perm]
        means.add(MODULE.map_spots(spots)["regions"][0]["mean_total_counts"])
    assert len(means) == 1, sorted(means)


def _csv_with(levels):
    import tempfile

    path = Path(tempfile.mkdtemp()) / "spots.csv"
    header = "spot_id,x,y,total_counts," + ",".join(MARKERS)
    row = "S1,0,0,100," + ",".join(str(v) for v in levels)
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")
    return path


# --- Input validation that does hold --------------------------------------


@given(st.sampled_from(MARKERS))
@settings(deadline=None)
def test_a_marker_column_under_another_name_is_rejected(marker):
    """Column names are matched exactly, so a lowercase header is caught."""
    import tempfile

    path = Path(tempfile.mkdtemp()) / "spots.csv"
    names = [m.lower() if m == marker else m for m in MARKERS]
    path.write_text(
        "spot_id,x,y,total_counts," + ",".join(names) + "\nS1,0,0,100,1,2,3,4\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="missing required columns"):
        MODULE.load_spots(path)


@given(st.text(alphabet="abcXYZ./-", min_size=1, max_size=4))
@settings(deadline=None)
def test_a_non_numeric_marker_cell_is_rejected(cell):
    """An empty cell, a '.', or './.' is not a count and must not become one."""
    try:
        float(cell)
    except ValueError:
        pass
    else:
        return
    with pytest.raises(ValueError, match="must be numeric"):
        MODULE.load_spots(_csv_with([cell, 1, 2, 3]))
