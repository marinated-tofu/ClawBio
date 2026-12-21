"""Check marker-dominance-mapper against the Lean model of its region calls.

formal/lean/ClawBio/Marker/ holds a Lean mirror of `_region_for` and of the
`hotspot` flag and region-summary ordering `map_spots` derives from it.
Rules.lean proves the rules the mirror keeps over every one of the 1,296 level
vectors in its input space, and ClawBio/Marker/Table.lean writes the mirror's
answer for each of those inputs to formal/marker/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. A mismatch means the
model and the implementation have drifted apart, and whichever is wrong, the
pair can no longer be trusted. See formal/README.md.

A level of `null` in the table is a CSV cell that `float()` turned into a NaN:
`load_spots` accepts `nan`, `inf` and `1e400`, and every IEEE-754 comparison
with a NaN is false, which is what the model's absent level stands for.
"""

from __future__ import annotations

import importlib.util
import json
import math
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


def case_id(row) -> str:
    return ",".join("nan" if v is None else str(v) for v in row["levels"])


def test_table_matches_the_modelled_input_space():
    """The generated table is the whole space, with one level per marker."""
    # Six levels per marker: absent, negative, zero, and three positives.
    assert len(ROWS) == 6 ** len(MODULE.MARKERS) == 1296
    assert all(len(row["levels"]) == len(MODULE.MARKERS) for row in ROWS)
    assert len({case_id(row) for row in ROWS}) == len(ROWS)


def test_python_matches_model():
    """The real map_spots agrees with the Lean model on every input.

    One test over the whole space, so a failure names each input it disagrees
    on rather than only the first.
    """
    mismatches = []
    for row in ROWS:
        result = MODULE.map_spots([spot_for(row["levels"])])
        spot = result["spots"][0]
        got = (spot["region"], bool(spot["hotspot"]))
        want = (row["region"], bool(row["hotspot"]))
        if got != want:
            mismatches.append(f"{case_id(row)}: model {want} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_every_spot_is_labelled():
    """No spot falls through to an empty or undocumented region label.

    `callIsTotal` and `everySpotIsLabelled` in Rules.lean.
    """
    regions = {"tumor_core", "immune_edge", "stromal_zone", "proliferative_core"}
    for row in ROWS:
        assert row["region"] in regions, case_id(row)


def test_distinct_dominant_markers_get_distinct_regions():
    """`regionOfMarkerIsInjective`, restated against the shipped code.

    One spot per marker, each the unique maximum: four markers, four regions.
    """
    seen = {}
    for marker in MODULE.MARKERS:
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        region = MODULE.map_spots([spot_for(levels)])["spots"][0]["region"]
        seen[marker] = region
    assert len(set(seen.values())) == len(MODULE.MARKERS), seen


def test_hotspots_are_only_epcam_or_mki67_dominant():
    """`hotspotOnlyFromTumourOrProliferation`, restated against the code.

    Restricted to spots with a unique positive maximum; the unrestricted claim
    is finding 2 and 3 and is pinned in the skill's own property tests.
    """
    for row in ROWS:
        levels = row["levels"]
        if any(v is None for v in levels):
            continue
        top = max(levels)
        if top <= 0 or levels.count(top) > 1:
            continue
        dominant = MODULE.MARKERS[levels.index(top)]
        if row["hotspot"]:
            assert dominant in ("EPCAM", "MKI67"), (case_id(row), dominant)


def test_swapping_two_markers_swaps_the_label():
    """`swapSymmetry`, restated against the shipped code.

    Over spots with all levels present and a unique maximum, exchanging two
    markers' levels exchanges their region labels.
    """
    marker_region = {}
    for marker in MODULE.MARKERS:
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        marker_region[marker] = MODULE.map_spots([spot_for(levels)])["spots"][0]["region"]

    offenders = []
    for row in ROWS:
        levels = row["levels"]
        if any(v is None for v in levels):
            continue
        top = max(levels)
        if levels.count(top) > 1:
            continue
        for i in range(len(levels)):
            for j in range(i + 1, len(levels)):
                swapped = list(levels)
                swapped[i], swapped[j] = swapped[j], swapped[i]
                got = MODULE.map_spots([spot_for(swapped)])["spots"][0]["region"]
                winner = MODULE.MARKERS[levels.index(top)]
                if winner == MODULE.MARKERS[i]:
                    winner = MODULE.MARKERS[j]
                elif winner == MODULE.MARKERS[j]:
                    winner = MODULE.MARKERS[i]
                if got != marker_region[winner]:
                    offenders.append((case_id(row), i, j, got, marker_region[winner]))
    assert offenders == [], offenders[:5]


def test_region_summary_order_is_a_function_of_the_counts():
    """`summaryKeysAreDistinct`, restated: no two regions share a sort key.

    With one spot per region every count is 1, so the order that comes out is
    the priority order, and it is total.
    """
    spots = []
    for n, marker in enumerate(MODULE.MARKERS):
        levels = [100.0 if m == marker else 1.0 for m in MODULE.MARKERS]
        spots.append(spot_for(levels) | {"spot_id": f"SPOT{n}"})
    regions = MODULE.map_spots(spots)["regions"]
    assert [r["spot_count"] for r in regions] == [1] * len(MODULE.MARKERS)
    assert len({r["region"] for r in regions}) == len(MODULE.MARKERS)


def test_nan_levels_reach_the_region_call_at_all():
    """The table's `null` rows are reachable: load_spots lets a NaN through.

    If this ever fails the NaN half of the model is vacuous, so the findings
    below it would go quiet rather than fail.
    """
    import tempfile

    path = Path(tempfile.mkdtemp()) / "nan.csv"
    path.write_text(
        "spot_id,x,y,total_counts," + ",".join(MODULE.MARKERS) + "\n"
        "S1,0,0,100," + ",".join(["nan"] * len(MODULE.MARKERS)) + "\n",
        encoding="utf-8",
    )
    spots = MODULE.load_spots(path)
    assert all(math.isnan(float(spots[0][m])) for m in MODULE.MARKERS)
    assert MODULE.map_spots(spots)["spots"][0]["region"] == "tumor_core"
