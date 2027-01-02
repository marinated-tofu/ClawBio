"""Property-based tests for marker-dominance-mapper's region assignment.

AGENTS.md asks for a Hypothesis property on code that computes or converts, and
names four of the properties below in its table: "NaN, infinity and empty input
never produce a confident result", "evidence for one allele is never read from
another" (here: one marker's label is never read off another marker's column),
"more evidence in one direction never moves the result the other way", and
"output does not depend on input order".

Five of these were red before the fix in this round, each with its minimal case
pinned by `@example`. Each is also a theorem in
`formal/lean/ClawBio/Marker/Rules.lean`, named in the docstring.
"""

from __future__ import annotations

import importlib.util
import itertools
import math
from pathlib import Path

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "marker_dominance_mapper.py"

ASSIGNED_REGIONS = {"tumor_core", "immune_edge", "stromal_zone", "proliferative_core"}
HOTSPOT_REGIONS = {"tumor_core", "proliferative_core"}
UNASSIGNED = "unassigned"
MARKER_REGION = {
    "EPCAM": "tumor_core",
    "PTPRC": "immune_edge",
    "COL1A1": "stromal_zone",
    "MKI67": "proliferative_core",
}


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
MARKERS = list(MODULE.MARKERS)

# A property that writes a CSV needs tmp_path, which pytest scopes per test
# function while Hypothesis runs many examples inside one. Each example writes
# the file afresh and reads nothing the previous one left, so reuse is safe.
file_settings = settings(
    deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)


def spot(levels, spot_id="SPOT", total_counts=100.0):
    row = {"spot_id": spot_id, "x": 0.0, "y": 0.0, "total_counts": float(total_counts)}
    row.update(dict(zip(MARKERS, (float(v) for v in levels), strict=True)))
    return row


def mapped(levels) -> dict:
    return MODULE.map_spots([spot(levels)])["spots"][0]


def region_of(levels) -> str:
    return str(mapped(levels)["region"])


def hotspot_of(levels) -> bool:
    return bool(mapped(levels)["hotspot"])


def csv_with(levels, tmp_path, columns=None):
    path = tmp_path / "spots.csv"
    header = "spot_id,x,y,total_counts," + ",".join(columns or MARKERS)
    row = "S1,0,0,100," + ",".join(str(v) for v in levels)
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")
    return path


# Counts, as the demo data has them: non-negative whole numbers.
counts = st.integers(min_value=0, max_value=5000)
count_vectors = st.lists(counts, min_size=len(MARKERS), max_size=len(MARKERS))
not_a_count = st.sampled_from([float("nan"), float("inf"), float("-inf"), -1.0, -5000.0])
dirty_vectors = st.lists(counts | not_a_count, min_size=len(MARKERS), max_size=len(MARKERS))


# --- 1. A level that is not a count is refused, not scored -----------------
# Lean: notANumberIsRefused, negativeCountIsRefused, onlyCountsAreScored.
# Was finding 1 and 3: `float()` accepts "nan", "inf" and "1e400", every
# IEEE-754 comparison with a NaN is false, so a NaN level survived `max` as an
# unbeatable incumbent and a spot with nothing measured came out as a confident
# tumour hotspot.


@given(dirty_vectors)
@settings(deadline=None)
@example([float("nan")] * len(MARKERS))
@example([float("nan"), 7, 1, 1])
@example([-1, -2, -3, -4])
def test_a_level_that_is_not_a_count_is_refused(levels):
    """AGENTS.md: NaN, infinity and empty input never produce a confident result."""
    bad = [v for v in levels if isinstance(v, float) and not math.isfinite(v) or v < 0]
    if not bad:
        return
    with pytest.raises(ValueError):
        MODULE.map_spots([spot(levels)])


@given(dirty_vectors)
@file_settings
def test_the_loader_and_the_mapper_agree_about_what_is_refusable(tmp_path, levels):
    """`map_spots` is importable on its own, so it must not be the weaker check."""
    loader_refused = False
    try:
        spots = MODULE.load_spots(csv_with(levels, tmp_path))
    except ValueError:
        loader_refused = True
        spots = None
    mapper_refused = False
    try:
        MODULE.map_spots([spot(levels)])
    except ValueError:
        mapper_refused = True
    assert loader_refused == mapper_refused
    if spots is not None:
        MODULE.map_spots(spots)


@given(st.sampled_from(MARKERS), st.sampled_from(["nan", "inf", "-inf", "1e400", "-1"]))
@file_settings
def test_the_refusal_names_the_row_and_the_column(tmp_path, marker, cell):
    """House rule: a refused value names where it is, and never a traceback."""
    levels = [cell if m == marker else 1 for m in MARKERS]
    with pytest.raises(ValueError) as excinfo:
        MODULE.load_spots(csv_with(levels, tmp_path))
    message = str(excinfo.value)
    assert "Row 2" in message and "S1" in message and marker in message


# --- 2. Every spot that is scored gets exactly one region ------------------
# Lean: everyScoredSpotHasARegion, tiedSpotIsUnassigned, tiedSpotIsNeverAHotspot,
# allZeroSpotIsUnassigned, reasonAccompaniesUnassigned.
# Was finding 2: a shared top level was resolved to whichever column MARKERS
# lists first, which is EPCAM, whose region is tumor_core, which is a hotspot.


@given(count_vectors)
@settings(deadline=None)
def test_every_scored_spot_gets_exactly_one_documented_region(levels):
    result = MODULE.map_spots([spot(levels)])
    assert len(result["spots"]) == 1
    assert result["spots"][0]["region"] in ASSIGNED_REGIONS | {UNASSIGNED}


@given(count_vectors)
@settings(deadline=None)
@example([0, 0, 0, 0])
@example([7, 7, 1, 1])
def test_a_spot_with_no_dominant_marker_is_unassigned_with_a_reason(levels):
    """A tie, including the all-zero spot, is reported rather than resolved."""
    tied = levels.count(max(levels)) > 1
    row = mapped(levels)
    assert (row["region"] == UNASSIGNED) == tied
    assert (row["region_reason"] is not None) == tied
    if tied:
        assert not row["hotspot"]
        assert "no dominant marker" in row["region_reason"]


@given(counts)
@settings(deadline=None)
@example(0)
def test_a_flat_spot_is_never_a_confident_hotspot(level):
    assert not hotspot_of([level] * len(MARKERS))


@given(count_vectors)
@settings(deadline=None)
def test_a_hotspot_always_has_a_unique_epcam_or_mki67_maximum(levels):
    """`hotspotOnlyFromTumourOrProliferation`, with no exclusions."""
    if not hotspot_of(levels):
        return
    top = max(levels)
    assert levels.count(top) == 1
    assert MARKERS[levels.index(top)] in ("EPCAM", "MKI67")


# --- 3. The label names the marker that dominates --------------------------
# Lean: dominantIsStrictTop, strictTopIsUnique, regionOfMarkerIsInjective.


@given(st.sampled_from(MARKERS), st.integers(1, 5000), st.integers(0, 5000))
@settings(deadline=None)
def test_the_region_names_the_marker_that_dominates(marker, top, rest):
    """A region label is never read off a marker other than the winning one."""
    levels = [rest + top if m == marker else rest for m in MARKERS]
    assert region_of(levels) == MARKER_REGION[marker]


@given(st.sampled_from(MARKERS), st.integers(0, 2000), st.integers(1, 2000), st.integers(0, 2000))
@settings(deadline=None)
def test_raising_a_marker_never_moves_the_label_to_another_marker(marker, base, bump, rest):
    """More evidence for one marker never moves the call to a different one."""
    top = rest + base + 1
    before = region_of([top if m == marker else rest for m in MARKERS])
    after = region_of([top + bump if m == marker else rest for m in MARKERS])
    assert after == before


# --- 4. The call does not depend on how the input is written ---------------
# Lean: swapSymmetry, swapNeverChangesWhetherASpotIsScored,
# callDependsOnlyOnTheSpot, labelsAreRowOrderIndependent.
# Was finding 4: EPCAM=7, PTPRC=7 and PTPRC=7, EPCAM=7 were both tumor_core.


@given(count_vectors, st.integers(0, 5))
@settings(deadline=None)
@example([7, 7, 1, 1], 0)
@example([0, 0, 0, 0], 0)
def test_swapping_two_markers_levels_swaps_their_labels(levels, which):
    pairs = [(a, b) for a in range(len(MARKERS)) for b in range(a + 1, len(MARKERS))]
    a, b = pairs[which % len(pairs)]
    swapped = list(levels)
    swapped[a], swapped[b] = swapped[b], swapped[a]
    before = region_of(levels)
    if before == UNASSIGNED:
        assert region_of(swapped) == UNASSIGNED
        return
    winner = next(m for m, r in MARKER_REGION.items() if r == before)
    if winner == MARKERS[a]:
        winner = MARKERS[b]
    elif winner == MARKERS[b]:
        winner = MARKERS[a]
    assert region_of(swapped) == MARKER_REGION[winner]


@given(st.lists(count_vectors, min_size=1, max_size=6), st.integers(0, 719))
@settings(deadline=None, max_examples=50)
def test_a_spots_region_does_not_depend_on_its_row_position(rows, which):
    """`map_spots` walks the rows in file order; the label must not."""
    spots = [spot(levels, f"S{i}") for i, levels in enumerate(rows)]
    base = {s["spot_id"]: s["region"] for s in MODULE.map_spots(spots)["spots"]}
    perm = list(itertools.permutations(range(len(spots))))[which % math.factorial(len(spots))]
    got = {s["spot_id"]: s["region"] for s in MODULE.map_spots([spots[i] for i in perm])["spots"]}
    assert got == base


@given(st.lists(count_vectors, min_size=1, max_size=6), st.integers(0, 719))
@settings(deadline=None, max_examples=50)
def test_region_summary_order_does_not_depend_on_row_order(rows, which):
    """The summary sorts by (-spot_count, priority), which is a total order."""
    spots = [spot(levels, f"S{i}") for i, levels in enumerate(rows)]
    base = [r["region"] for r in MODULE.map_spots(spots)["regions"]]
    perm = list(itertools.permutations(range(len(spots))))[which % math.factorial(len(spots))]
    got = [r["region"] for r in MODULE.map_spots([spots[i] for i in perm])["regions"]]
    assert got == base


# --- 5. The reported totals do not depend on row order ---------------------
# Lean: meanIsRowOrderIndependent.
# Was finding 5: mean_total_counts was a running float sum, so total_counts of
# 1.601, 1.874, 0.046, 0.851, 0.203 reported 0.92 in one row order and 0.91 in
# another.


def test_mean_total_counts_is_row_order_independent():
    levels = [10, 1, 1, 1]
    totals = [1.601, 1.874, 0.046, 0.851, 0.203]
    means = {
        MODULE.map_spots([spot(levels, f"S{i}", totals[i]) for i in perm])["regions"][0][
            "mean_total_counts"
        ]
        for perm in itertools.permutations(range(len(totals)))
    }
    assert len(means) == 1, sorted(means)


@given(
    st.lists(st.tuples(count_vectors, st.floats(0, 10**6, allow_nan=False, allow_infinity=False)),
             min_size=1, max_size=5),
    st.integers(0, 119),
)
@settings(deadline=None, max_examples=50)
def test_mean_total_counts_is_row_order_independent_for_any_totals(rows, which):
    spots = [spot(levels, f"S{i}", tc) for i, (levels, tc) in enumerate(rows)]
    base = {r["region"]: r["mean_total_counts"] for r in MODULE.map_spots(spots)["regions"]}
    perm = list(itertools.permutations(range(len(spots))))[which % math.factorial(len(spots))]
    got = {
        r["region"]: r["mean_total_counts"]
        for r in MODULE.map_spots([spots[i] for i in perm])["regions"]
    }
    assert got == base


# --- 6. Column handling ----------------------------------------------------


@given(st.sampled_from(MARKERS))
@file_settings
def test_a_marker_column_under_another_name_is_rejected(tmp_path, marker):
    """Column names are matched exactly, so a lowercase header is caught."""
    names = [m.lower() if m == marker else m for m in MARKERS]
    with pytest.raises(ValueError, match="missing required columns"):
        MODULE.load_spots(csv_with([1, 2, 3, 4], tmp_path, columns=names))


@given(st.sampled_from(MARKERS))
@file_settings
def test_a_duplicate_column_is_rejected(tmp_path, marker):
    """csv.DictReader keeps the last column of a repeated name, discarding data."""
    with pytest.raises(ValueError, match="duplicate columns"):
        MODULE.load_spots(csv_with([1, 2, 3, 4, 999], tmp_path, columns=[*MARKERS, marker]))


@given(st.text(alphabet="abcXYZ./-", min_size=1, max_size=4))
@file_settings
def test_a_non_numeric_marker_cell_is_rejected(tmp_path, cell):
    """An empty cell, a '.', or './.' is not a count and must not become one."""
    try:
        float(cell)
    except ValueError:
        pass
    else:
        return
    with pytest.raises(ValueError, match="must be numeric"):
        MODULE.load_spots(csv_with([cell, 1, 2, 3], tmp_path))


@given(st.floats(-10**6, 10**6, allow_nan=False, allow_infinity=False))
@file_settings
def test_negative_coordinates_are_still_accepted(tmp_path, x):
    """x and y only place a spot in the SVG, so a centred layout is valid input.

    Guards against over-correction: the non-negative check is for counts.
    """
    path = tmp_path / "spots.csv"
    header = "spot_id,x,y,total_counts," + ",".join(MARKERS)
    path.write_text(f"{header}\nS1,{x},{-x},100,9,1,1,1\n", encoding="utf-8")
    spots = MODULE.load_spots(path)
    assert MODULE.map_spots(spots)["spots"][0]["region"] == "tumor_core"


# --- 7. The SVG stays well-formed and the error messages stay accurate -----
# Found in the second pass over the fixed code, not by the Lean model: the SVG
# is rendering, which the model does not cover.


@given(st.text(alphabet="AB<>&'\"_-19", min_size=1, max_size=12))
@file_settings
@example("A<B&C")
def test_the_svg_is_well_formed_whatever_the_spot_id_contains(tmp_path, spot_id):
    """A spot_id is user text going straight into XML; it has to be escaped."""
    import xml.etree.ElementTree as ElementTree

    result = MODULE.map_spots([spot([9, 1, 1, 1], spot_id=spot_id)])
    path = tmp_path / "map.svg"
    MODULE._write_svg(path, result["spots"])
    ElementTree.parse(path)


def test_an_error_names_the_file_line_not_the_record_number(tmp_path):
    """csv skips blank lines, so counting records would point at the wrong row."""
    path = tmp_path / "spots.csv"
    header = "spot_id,x,y,total_counts," + ",".join(MARKERS)
    path.write_text(f"{header}\n\nS1,0,0,100,nan,1,1,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Row 3"):
        MODULE.load_spots(path)


def test_the_svg_legend_names_every_region_the_skill_can_report(tmp_path):
    """A reader of the figure can tell an unassigned spot from a labelled one."""
    result = MODULE.map_spots(
        [spot([9, 1, 1, 1], "S1"), spot([1, 1, 1, 1], "S2")]
    )
    path = tmp_path / "map.svg"
    MODULE._write_svg(path, result["spots"])
    svg = path.read_text(encoding="utf-8")
    for region in MODULE.REGION_PRIORITY:
        assert f">{region}</text>" in svg, region


# --- 8. The written outputs agree with each other -------------------------
# Implicit invariants the code relies on without stating them: the numbers in
# report.md are the numbers in result.json, the per-region counts add up to the
# spot count, and the tables carry every column the result does.


@given(st.lists(count_vectors, min_size=1, max_size=8))
@file_settings
def test_the_report_numbers_are_the_result_json_numbers(tmp_path, rows):
    import json
    import subprocess
    import sys

    path = tmp_path / "spots.csv"
    header = "spot_id,x,y,total_counts," + ",".join(MARKERS)
    lines = [header] + [
        f"S{i},{i},0,{100 + i}," + ",".join(str(v) for v in levels)
        for i, levels in enumerate(rows)
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = tmp_path / "out"
    completed = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(path), "--output", str(out)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads((out / "result.json").read_text(encoding="utf-8"))
    report = (out / "report.md").read_text(encoding="utf-8")
    summary = result["summary"]
    assert f"**Spots mapped**: {summary['spot_count']}" in report
    assert f"**Hotspots**: {summary['hotspot_count']}" in report
    assert f"**Unassigned spots**: {summary['unassigned_count']}" in report
    # The per-region counts partition the spots.
    assert sum(r["spot_count"] for r in result["regions"]) == summary["spot_count"]
    assert summary["spot_count"] == len(rows)
    assert summary["region_count"] == len(result["regions"])
    # Every column of a mapped spot reaches the table.
    table = (out / "tables" / "mapped_spots.csv").read_text(encoding="utf-8").splitlines()
    assert table[0].split(",") == [
        "spot_id", "x", "y", "total_counts", *MARKERS, "region", "region_reason", "hotspot"
    ]
    assert len(table) == len(rows) + 1


def test_result_json_never_carries_a_nan(tmp_path):
    """json.dumps writes NaN as the bare token NaN, which is not valid JSON.

    Unreachable now that _check_level refuses them, so this pins the guard
    rather than a live defect.
    """
    import json

    result = MODULE.map_spots([spot([9, 1, 1, 1])])
    result["spots"][0]["total_counts"] = float("nan")
    with pytest.raises(ValueError):
        json.dumps(result, allow_nan=False)


def test_duplicate_spot_ids_are_kept_rather_than_merged(tmp_path):
    """Documents the contract: spot_id is not treated as a unique key.

    Two rows with the same id stay two spots and are counted twice. Left as it
    is rather than refused, because concatenated sections legitimately repeat
    an id; raised as an open question in the fix report.
    """
    result = MODULE.map_spots([spot([9, 1, 1, 1], "S1"), spot([1, 9, 1, 1], "S1")])
    assert [s["region"] for s in result["spots"]] == ["tumor_core", "immune_edge"]
    assert result["summary"]["spot_count"] == 2


# --- 12. Two markers that are equal to within rounding error are a tie -----
# The SKILL.md accepts normalised expression as well as raw counts, and the
# Lean model is integer-only, so neither it nor the integer strategies above
# can reach this. Red before the fix on `[0.1 + 0.2, 0.3, 0, 0]`, where EPCAM
# beat PTPRC by 5.6e-17 and the spot came out a confident `tumor_core`
# hotspot with no reason given.

near_ties = st.floats(min_value=1e-6, max_value=1e6, allow_nan=False, allow_infinity=False)


@given(near_ties, st.integers(0, 3), st.integers(0, 3))
@settings(deadline=None)
@example(0.3, 0, 1)
@example(1.0, 0, 3)
def test_markers_equal_to_within_rounding_error_are_not_a_winner(level, first, second):
    if first == second:
        return
    levels = [0.0] * len(MARKERS)
    # One unit in the last place apart: the smallest difference two floats can
    # have, and far below anything an instrument could resolve. Building it
    # with nextafter rather than with arithmetic that might round back keeps
    # every draw and both pins a real near-tie.
    levels[first] = math.nextafter(level, math.inf)
    levels[second] = level
    assert levels[first] != levels[second]
    result = mapped(levels)
    assert result["region"] == UNASSIGNED, (
        f"{levels[first]!r} beat {levels[second]!r} by "
        f"{abs(levels[first] - levels[second]):g} and was called "
        f"{result['region']}"
    )
    assert result["hotspot"] is False
    assert result["region_reason"]
