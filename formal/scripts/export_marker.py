"""Export marker-dominance-mapper's marker tables to Lean for formal/lean.

ClawBio/Marker/Markers.lean is generated, so a marker, region, hotspot or
summary-priority change in the skill reaches the proofs without being
retyped. Everything here is derived by *running* the real code rather than by
reading it: the marker comparison order comes from the module's own MARKERS
list, and the marker->region map, the hotspot set and the region summary
priority are recovered by feeding probe spots through the shipped
`_region_for` and `map_spots`. A rename or a reordering in the Python
therefore cannot leave a stale table behind in Lean.

Usage: python formal/scripts/export_marker.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "marker-dominance-mapper" / "marker_dominance_mapper.py"
OUT = ROOT / "formal" / "lean" / "ClawBio" / "Marker" / "Markers.lean"

# One unit is one UMI count. The probe values only have to be far enough apart
# to make a single marker the unique maximum.
HIGH = 100.0
LOW = 1.0


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ctor(name: str) -> str:
    """EPCAM -> epcam, tumor_core -> tumorCore."""
    parts = name.lower().split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def probe_spot(module, high: str | None) -> dict:
    """A spot where `high` is the unique maximum, or all markers are equal."""
    row: dict[str, float | str] = {"spot_id": "PROBE", "x": 0.0, "y": 0.0, "total_counts": 1.0}
    for marker in module.MARKERS:
        row[marker] = HIGH if marker == high else LOW
    return row


def probe_spots(module) -> list[dict]:
    """One spot per marker, each a unique maximum, plus one tied spot.

    The tied spot is what makes the `unassigned` region reachable, so every
    region in the skill's priority table is exercised.
    """
    spots = [probe_spot(module, m) | {"spot_id": f"PROBE_{m}"} for m in module.MARKERS]
    return spots + [probe_spot(module, None) | {"spot_id": "PROBE_TIED"}]


def derive_marker_regions(module) -> dict[str, str]:
    """Run `_region_for` on a one-hot spot per marker."""
    regions = {}
    for marker in module.MARKERS:
        region, reason = module._region_for(probe_spot(module, marker))
        if reason is not None:
            raise SystemExit(f"probe spot for {marker} was not a unique maximum: {reason}")
        regions[marker] = region
    if regions != dict(module.REGION_BY_MARKER):
        raise SystemExit(f"REGION_BY_MARKER disagrees with _region_for: {regions} vs {module.REGION_BY_MARKER}")
    return regions


def derive_unassigned(module) -> str:
    """Run `_region_for` on a spot with every marker at the same level."""
    region, reason = module._region_for(probe_spot(module, None))
    if reason is None:
        raise SystemExit("a spot with every marker equal was given a confident region")
    if region != module.UNASSIGNED:
        raise SystemExit(f"a tied spot was labelled {region!r}, not {module.UNASSIGNED!r}")
    return region


def derive_hotspots(module, regions: list[str]) -> dict[str, bool]:
    """Run `map_spots` and read back the hotspot flag each region earned."""
    result = module.map_spots(probe_spots(module))
    hotspots: dict[str, bool] = {}
    for spot in result["spots"]:
        hotspots[str(spot["region"])] = bool(spot["hotspot"])
    missing = set(regions) - set(hotspots)
    if missing:
        raise SystemExit(f"probe spots did not reach every region: {sorted(missing)}")
    if {r for r, flag in hotspots.items() if flag} != set(module.HOTSPOT_REGIONS):
        raise SystemExit(f"HOTSPOT_REGIONS disagrees with map_spots: {hotspots}")
    return hotspots


def derive_priority(module) -> list[str]:
    """Recover the region summary tie-break order.

    `map_spots` sorts regions by (-spot_count, priority). One probe spot per
    region gives every region a count of 1, so the surviving order is the
    priority order itself. Cross-checked against the module's own table, so a
    constant that no longer matches behaviour fails here.
    """
    result = module.map_spots(probe_spots(module))
    counts = {str(r["region"]): int(r["spot_count"]) for r in result["regions"]}
    if set(counts.values()) != {1}:
        raise SystemExit(f"probe spots did not give every region one spot: {counts}")
    order = [str(r["region"]) for r in result["regions"]]
    declared = sorted(module.REGION_PRIORITY, key=lambda r: module.REGION_PRIORITY[r])
    if order != declared:
        raise SystemExit(f"REGION_PRIORITY disagrees with map_spots: {order} vs {declared}")
    return order


def render() -> str:
    module = load_module()
    markers = list(module.MARKERS)
    marker_regions = derive_marker_regions(module)
    unassigned = derive_unassigned(module)
    priority = derive_priority(module)
    hotspots = derive_hotspots(module, priority)
    if unassigned not in priority:
        raise SystemExit(f"{unassigned!r} is missing from the region summary priority table")

    required = set(module.REQUIRED_COLUMNS)
    if not set(markers) <= required:
        raise SystemExit(f"MARKERS not all required columns: {sorted(set(markers) - required)}")

    lines = [
        "-- Generated by formal/scripts/export_marker.py from",
        "-- skills/marker-dominance-mapper/marker_dominance_mapper.py. Do not edit.",
        "--",
        "-- Derived by running the shipped code, not by reading it: the marker order",
        "-- is the module's own MARKERS list (which is the order Python's `max` walks",
        "-- when it breaks a tie), and the region map, hotspot set and summary",
        "-- priority come from `_region_for` and `map_spots` on probe spots.",
        "",
        "namespace ClawBio.Marker",
        "",
        "/-- The marker columns, as `MARKERS` names them. -/",
        "inductive Marker where",
    ]
    lines += [f"  | {ctor(m)}" for m in markers]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "/-- `MARKERS`, in order. This is the order `max(values, key=values.get)`",
        "    compares the columns in, so it is also the tie-break order. -/",
        "def markers : List Marker :=",
        "  [" + ", ".join(f"Marker.{ctor(m)}" for m in markers) + "]",
        "",
        "def markerName : Marker → String",
    ]
    lines += [f"  | Marker.{ctor(m)} => {lean_str(m)}" for m in markers]
    regions = priority  # priority order is a deterministic total order over regions
    lines += [
        "",
        "/-- The tissue regions `_region_for` can return, including the",
        "    `unassigned` label a spot with no dominant marker is given. -/",
        "inductive Region where",
    ]
    lines += [f"  | {ctor(r)}" for r in regions]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "/-- Every region, in the summary's priority order. -/",
        "def allRegions : List Region :=",
        "  [" + ", ".join(f"Region.{ctor(r)}" for r in regions) + "]",
        "",
        "def regionName : Region → String",
    ]
    lines += [f"  | Region.{ctor(r)} => {lean_str(r)}" for r in regions]
    lines += [
        "",
        "/-- The label for a spot whose highest marker level is shared. -/",
        f"def unassigned : Region := Region.{ctor(unassigned)}",
        "",
        "/-- `_region_for`'s dominant-marker lookup table. -/",
        "def markerRegion : Marker → Region",
    ]
    lines += [f"  | Marker.{ctor(m)} => Region.{ctor(marker_regions[m])}" for m in markers]
    lines += [
        "",
        "/-- `map_spots`: `region in {\"tumor_core\", \"proliferative_core\"}`. -/",
        "def isHotspot : Region → Bool",
    ]
    lines += [
        f"  | Region.{ctor(r)} => {'true' if hotspots[r] else 'false'}" for r in regions
    ]
    lines += [
        "",
        "/-- `map_spots`'s `priority` dict: the tie-break when two regions hold the",
        "    same number of spots. -/",
        "def regionPriority : Region → Nat",
    ]
    lines += [f"  | Region.{ctor(r)} => {i}" for i, r in enumerate(regions)]
    lines += ["", "end ClawBio.Marker", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    text = render()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit(f"{OUT} is stale: run python formal/scripts/export_marker.py")
        print(f"{OUT} is up to date")
        sys.exit(0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT}")
