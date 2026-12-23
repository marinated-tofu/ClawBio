"""Check marker-dominance-mapper against the Lean model of its region calls.

formal/lean/ClawBio/Marker/ holds a Lean mirror of `_check_level`,
`_region_for` and of the `hotspot` flag and region-summary ordering `map_spots`
derives from them. Rules.lean proves the rules the mirror keeps over every one
of the 1,296 level vectors in its input space, and ClawBio/Marker/Table.lean
writes the mirror's answer for each of those inputs to
formal/marker/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. A mismatch means the model
and the implementation have drifted apart, and whichever is wrong, the pair can
no longer be trusted. See formal/README.md.

A level of `null` in the table is a CSV cell that `float()` turned into a NaN,
which `_check_level` refuses; a `region` of `null` is the model saying the spot
is refused, which the real code does by raising `ValueError`.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "marker-dominance-mapper" / "marker_dominance_mapper.py"
EXPECTED = ROOT / "formal" / "marker" / "expected.generated.json"


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
ROWS = json.loads(EXPECTED.read_text())


def spot_for(levels: list[float | None]) -> dict:
    """Build one spot row from a level vector, in MARKERS order."""
    row: dict[str, str | float] = {
        "spot_id": "SPOT",
        "x": 0.0,
        "y": 0.0,
        "total_counts": 1.0,
    }
    for marker, level in zip(MODULE.MARKERS, levels, strict=True):
        row[marker] = float("nan") if level is None else float(level)
    return row


def answer_for(levels: list[float | None]) -> tuple[str | None, bool, bool]:
    """What the real code does with one spot: region, hotspot, has a reason.

    A region of None means the code refused the spot, which is `map_spots`
    raising `ValueError` through the skill's clean error path.
    """
    try:
        result = MODULE.map_spots([spot_for(levels)])
    except ValueError:
        return None, False, False
    spot = result["spots"][0]
    return str(spot["region"]), bool(spot["hotspot"]), spot["region_reason"] is not None


def case_id(row) -> str:
    return ",".join("nan" if v is None else str(v) for v in row["levels"])


def test_table_matches_the_modelled_input_space():
    """The generated table is the whole space, with one level per marker."""
    # Six levels per marker: not a number, negative, zero, and three positives.
    assert len(ROWS) == 6 ** len(MODULE.MARKERS) == 1296
    assert all(len(row["levels"]) == len(MODULE.MARKERS) for row in ROWS)
    assert len({case_id(row) for row in ROWS}) == len(ROWS)


def test_python_matches_model():
    """The real map_spots agrees with the Lean model on every input.

    One test over the whole space, so a failure names each input it disagrees on
    rather than only the first.
    """
    mismatches = []
    for row in ROWS:
        got = answer_for(row["levels"])
        want = (row["region"], bool(row["hotspot"]), bool(row["reason"]))
        if got != want:
            mismatches.append(f"{case_id(row)}: model {want} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_the_refused_rows_are_reachable_through_the_loader():
    """A `null` row is a file the loader refuses, not an unreachable state.

    Without this the refusal half of the model could go quiet instead of
    failing. `map_spots` and `load_spots` must agree about what is refusable,
    since `map_spots` is importable on its own.
    """
    refusable = [row for row in ROWS if row["region"] is None]
    assert len(refusable) == 1296 - 4 ** len(MODULE.MARKERS)
    for levels, expected in (
        ([float("nan"), 1, 2, 3], "is not a number"),
        ([float("inf"), 1, 2, 3], "is infinite"),
        ([-1, 1, 2, 3], "cannot be negative"),
    ):
        with pytest.raises(ValueError, match=expected):
            MODULE.map_spots([spot_for(levels)])


def test_only_counts_are_scored():
    """`onlyCountsAreScored`: a spot is refused exactly when a level is not a count."""
    for row in ROWS:
        bad = any(v is None or v < 0 for v in row["levels"])
        assert (row["region"] is None) == bad, case_id(row)


def test_every_scored_spot_has_exactly_one_documented_region():
    """`everyScoredSpotHasARegion` and `everySpotIsLabelled`."""
    regions = {"tumor_core", "immune_edge", "stromal_zone", "proliferative_core", "unassigned"}
    for row in ROWS:
        if row["region"] is not None:
            assert row["region"] in regions, case_id(row)


def test_a_tied_spot_is_unassigned_and_carries_a_reason():
    """`tiedSpotIsUnassigned`, `tiedSpotIsNeverAHotspot`, `reasonAccompaniesUnassigned`."""
    for row in ROWS:
        if row["region"] is None:
            continue
        levels = row["levels"]
        tied = levels.count(max(levels)) > 1
        assert (row["region"] == "unassigned") == tied, case_id(row)
        assert bool(row["reason"]) == tied, case_id(row)
        if tied:
            assert not row["hotspot"], case_id(row)


def test_a_spot_with_no_positive_count_is_never_a_hotspot():
    """`noPositiveSignalIsNeverAHotspot`, restated against the shipped code."""
    for row in ROWS:
        if row["region"] is not None and max(row["levels"]) <= 0:
            assert not row["hotspot"], case_id(row)


def test_distinct_dominant_markers_get_distinct_regions():
    """`regionOfMarkerIsInjective`, restated against the shipped code."""
    seen = {}
    for marker in MODULE.MARKERS:
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        seen[marker] = answer_for(levels)[0]
    assert len(set(seen.values())) == len(MODULE.MARKERS), seen
    assert "unassigned" not in set(seen.values()), seen


def test_hotspots_are_only_epcam_or_mki67_dominant():
    """`hotspotOnlyFromTumourOrProliferation`, over the whole table.

    No exclusions now: a tie is `unassigned` and never a hotspot, so every
    hotspot has a unique dominant marker.
    """
    for row in ROWS:
        if not row["hotspot"]:
            continue
        levels = row["levels"]
        top = max(levels)
        assert levels.count(top) == 1, case_id(row)
        assert MODULE.MARKERS[levels.index(top)] in ("EPCAM", "MKI67"), case_id(row)


def test_swapping_two_markers_swaps_the_label():
    """`swapSymmetry`, restated against the shipped code.

    Every row and every marker pair, with no exclusion for ties or refusals.
    """
    marker_region = {}
    for marker in MODULE.MARKERS:
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        marker_region[marker] = answer_for(levels)[0]

    offenders = []
    for row in ROWS:
        levels = row["levels"]
        for i in range(len(levels)):
            for j in range(i + 1, len(levels)):
                swapped = list(levels)
                swapped[i], swapped[j] = swapped[j], swapped[i]
                got = answer_for(swapped)[0]
                before = row["region"]
                if before is None or before == "unassigned":
                    want = before
                else:
                    winner = next(m for m, r in marker_region.items() if r == before)
                    if winner == MODULE.MARKERS[i]:
                        winner = MODULE.MARKERS[j]
                    elif winner == MODULE.MARKERS[j]:
                        winner = MODULE.MARKERS[i]
                    want = marker_region[winner]
                if got != want:
                    offenders.append((case_id(row), i, j, got, want))
    assert offenders == [], offenders[:5]


def test_region_summary_order_is_a_function_of_the_counts():
    """`summaryKeysAreDistinct`, restated: no two regions share a sort key.

    One spot per region, including a tied spot for `unassigned`, so every count
    is 1 and the order that comes out is the priority order.
    """
    spots = []
    for n, marker in enumerate(MODULE.MARKERS):
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        spots.append(spot_for(levels) | {"spot_id": f"SPOT{n}"})
    spots.append(spot_for([1.0] * len(MODULE.MARKERS)) | {"spot_id": "TIED"})
    regions = MODULE.map_spots(spots)["regions"]
    assert [r["spot_count"] for r in regions] == [1] * (len(MODULE.MARKERS) + 1)
    assert len({r["region"] for r in regions}) == len(MODULE.MARKERS) + 1
    assert [r["region"] for r in regions] == sorted(
        MODULE.REGION_PRIORITY, key=lambda r: MODULE.REGION_PRIORITY[r]
    )


def test_the_loader_refuses_a_level_that_is_not_a_count(tmp_path):
    """The refusal reaches the user through the loader, naming row and column."""
    header = "spot_id,x,y,total_counts," + ",".join(MODULE.MARKERS)
    path = tmp_path / "spots.csv"
    path.write_text(f"{header}\nS1,0,0,100,1,2,3,4\nS2,1,0,100,nan,2,3,4\n", encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        MODULE.load_spots(path)
    message = str(excinfo.value)
    assert "Row 3" in message and "S2" in message and "EPCAM" in message
