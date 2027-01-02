#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from xml.sax.saxutils import escape as xml_escape
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

SKILL_DIR = Path(__file__).resolve().parent
DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare professional "
    "before making any medical decisions."
)
REQUIRED_COLUMNS = {"spot_id", "x", "y", "total_counts", "EPCAM", "PTPRC", "COL1A1", "MKI67"}
MARKERS = ["EPCAM", "PTPRC", "COL1A1", "MKI67"]
REGION_BY_MARKER = {
    "PTPRC": "immune_edge",
    "EPCAM": "tumor_core",
    "COL1A1": "stromal_zone",
    "MKI67": "proliferative_core",
}
HOTSPOT_REGIONS = {"tumor_core", "proliferative_core"}
# No marker is highest on its own, so there is no dominant marker to read a
# region from. Reported rather than resolved: the alternative is to break the
# tie by column order, which reports the order of the file instead of the data.
UNASSIGNED = "unassigned"
# Columns that hold counts. Counts cannot be negative. The coordinates x and y
# are not counts: they only place a spot in the SVG, so a user who centres them
# on the tissue may legitimately pass negative values.
COUNT_COLUMNS = ["total_counts", *MARKERS]
# Relative gap below which two marker levels count as the same measurement.
# SKILL.md accepts normalised expression as well as raw counts, and a
# normalised level carries representation error of order 1e-16.
LEVEL_TOLERANCE = 1e-9
# Tie-break for the region summary when two regions hold the same number of
# spots. Not a biological ordering; it only makes the output deterministic.
# UNASSIGNED sorts last so a reader sees the assigned regions first.
REGION_PRIORITY = {"tumor_core": 0, "immune_edge": 1, "stromal_zone": 2, "proliferative_core": 3, UNASSIGNED: 4}


def _check_level(where: str, column: str, value: float) -> None:
    """Reject a value that cannot be a count before anything reads it.

    `float()` accepts "nan", "inf" and "1e400", and every IEEE-754 comparison
    with a NaN is false, so a NaN level survives `max` as an unbeatable
    incumbent and a spot with no measurement at all comes out as a confident
    call. Negative counts are impossible for the same reason the columns are
    called counts.
    """
    if math.isnan(value):
        raise ValueError(f"{where}, column {column}: value is not a number (NaN)")
    if math.isinf(value):
        raise ValueError(f"{where}, column {column}: value is infinite")
    if column in COUNT_COLUMNS and value < 0:
        raise ValueError(f"{where}, column {column}: counts cannot be negative ({value:g})")


def load_spots(path: Path) -> list[dict[str, str | float]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        duplicates = sorted({name for name in fieldnames if fieldnames.count(name) > 1})
        if duplicates:
            # csv.DictReader keeps the last column of a repeated name, so a
            # duplicate header silently discards a column of data.
            raise ValueError(f"Input has duplicate columns: {duplicates}")
        missing = REQUIRED_COLUMNS - set(fieldnames)
        if missing:
            raise ValueError(f"Input is missing required columns: {sorted(missing)}")
        spots = []
        for raw in reader:
            row: dict[str, str | float] = {"spot_id": raw["spot_id"]}
            # reader.line_num is the physical line, so a blank line in the file
            # does not shift the row an error message points at.
            where = f"Row {reader.line_num} (spot {raw['spot_id']!r})"
            for column in sorted(REQUIRED_COLUMNS - {"spot_id"}):
                try:
                    value = float(raw[column])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{where}, column {column} must be numeric") from exc
                _check_level(where, column, value)
                row[column] = value
            spots.append(row)
    if not spots:
        raise ValueError("Input contains no spots")
    return spots


def _region_for(row: dict[str, str | float]) -> tuple[str, str | None]:
    """Return the spot's region and, when it has none, why not.

    `load_spots` already refuses NaN, infinite and negative levels; the check
    runs again here because `map_spots` is importable on its own and a caller
    that built its spots in memory has not been through the loader.
    """
    where = f"Spot {str(row.get('spot_id', ''))!r}"
    values = {}
    for marker in MARKERS:
        value = float(row[marker])
        _check_level(where, marker, value)
        values[marker] = value
    top = max(values.values())
    # Exact equality would call a 1e-16 gap between two normalised levels a
    # clear winner. Raw counts are whole numbers, so two distinct ones differ
    # by at least 1 and no relative tolerance this small can merge them.
    winners = [
        marker
        for marker, value in values.items()
        if value == top or math.isclose(value, top, rel_tol=LEVEL_TOLERANCE, abs_tol=0.0)
    ]
    if len(winners) > 1:
        # Includes the all-zero spot: with no negative counts, a top of zero
        # means every marker is zero, so background and off-tissue spots land
        # here rather than being labelled by whichever column comes first.
        return UNASSIGNED, f"no dominant marker: {', '.join(winners)} tied at {top:g}"
    return REGION_BY_MARKER[winners[0]], None


def map_spots(spots: list[dict[str, str | float]]) -> dict:
    mapped = []
    totals_by_region: dict[str, list[float]] = {}
    for spot in spots:
        region, reason = _region_for(spot)
        hotspot = region in HOTSPOT_REGIONS
        mapped.append({**spot, "region": region, "region_reason": reason, "hotspot": hotspot})
        totals_by_region.setdefault(region, []).append(float(spot["total_counts"]))
    regions = sorted(
        (
            {
                "region": region,
                "spot_count": len(totals),
                # math.fsum is exactly rounded, so the mean is the same whatever
                # order the rows arrived in. Adding one float at a time is not:
                # with non-integral totals the reported mean moved by 0.01
                # between row orders.
                "mean_total_counts": round(math.fsum(totals) / len(totals), 2),
            }
            for region, totals in totals_by_region.items()
        ),
        key=lambda item: (-int(item["spot_count"]), REGION_PRIORITY.get(str(item["region"]), 99)),
    )
    return {
        "skill": "marker-dominance-mapper",
        "summary": {
            "spot_count": len(mapped),
            "region_count": len(regions),
            "hotspot_count": sum(1 for spot in mapped if spot["hotspot"]),
            "unassigned_count": sum(1 for spot in mapped if spot["region"] == UNASSIGNED),
        },
        "spots": mapped,
        "regions": regions,
        "disclaimer": DISCLAIMER,
    }


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["spot_id", "x", "y", "total_counts", "EPCAM", "PTPRC", "COL1A1", "MKI67", "region", "region_reason", "hotspot"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def _write_region_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["region", "spot_count", "mean_total_counts"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def _write_svg(path: Path, spots: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    colors = {
        "immune_edge": "#2b6cb0",
        "tumor_core": "#c53030",
        "stromal_zone": "#2f855a",
        "proliferative_core": "#b7791f",
        UNASSIGNED: "#718096",
    }
    max_x = max(float(spot["x"]) for spot in spots) or 1.0
    max_y = max(float(spot["y"]) for spot in spots) or 1.0
    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="320" viewBox="0 0 420 320">',
        '<rect width="420" height="320" fill="#ffffff"/>',
        '<text x="16" y="24" font-family="Arial" font-size="16" font-weight="bold">Marker dominance map</text>',
    ]
    for spot in spots:
        x = 40 + (float(spot["x"]) / max_x) * 300
        y = 60 + (float(spot["y"]) / max_y) * 210
        region = str(spot["region"])
        radius = 13 if spot["hotspot"] else 10
        elements.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{colors.get(region, "#718096")}" opacity="0.85"/>')
        # A spot_id carrying <, > or & would otherwise produce an SVG no XML
        # parser can read.
        label = xml_escape(str(spot["spot_id"]))
        elements.append(f'<text x="{x + 12:.1f}" y="{y + 4:.1f}" font-family="Arial" font-size="10">{label}</text>')
    legend_y = 70
    for region, color in colors.items():
        elements.append(f'<circle cx="360" cy="{legend_y}" r="6" fill="{color}"/>')
        elements.append(f'<text x="372" y="{legend_y + 4}" font-family="Arial" font-size="10">{region}</text>')
        legend_y += 18
    elements.append("</svg>")
    path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def repro_command(input_path: Path, output_dir: Path, demo: bool) -> ReproCommand:
    args: list[str | ReproPath] = ["--demo"] if demo else [
        "--input",
        ReproPath(input_path, "repo_root" if input_path.is_relative_to(_PROJECT_ROOT) else "auto"),
    ]
    args += ["--output", ReproPath(output_dir, "output_dir")]
    return ReproCommand(
        script_path=Path("skills/marker-dominance-mapper/marker_dominance_mapper.py"),
        args=args,
        comment="Reproduce this marker-dominance-mapper run",
    )


def write_repro_bundle(input_path: Path, output_dir: Path, demo: bool) -> None:
    write_environment_yml(
        output_dir,
        env_name="clawbio-marker-dominance-mapper",
        pip_deps=[],
    )
    write_portable_commands_sh(
        output_dir,
        repro_command(input_path, output_dir, demo),
        repo_root=_PROJECT_ROOT,
    )
    write_checksums(
        [
            output_dir / "report.md",
            output_dir / "result.json",
            output_dir / "tables" / "mapped_spots.csv",
            output_dir / "tables" / "region_summary.csv",
            output_dir / "figures" / "marker_map.svg",
        ],
        output_dir,
        anchor=output_dir,
    )


def write_outputs(result: dict, input_path: Path, output_dir: Path, demo: bool) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"WARNING: output directory already exists and files may be overwritten: {output_dir}", file=sys.stderr)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)
    (output_dir / "reproducibility").mkdir(exist_ok=True)
    _write_csv(output_dir / "tables" / "mapped_spots.csv", result["spots"])
    _write_region_csv(output_dir / "tables" / "region_summary.csv", result["regions"])
    _write_svg(output_dir / "figures" / "marker_map.svg", result["spots"])
    (output_dir / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    rows = [
        "# Marker Dominance Mapper Report",
        "",
        f"**Input**: `{Path(input_path).name}`",
        f"**Mode**: {'Synthetic demo data' if demo else 'User-provided local data'}",
        f"**Spots mapped**: {result['summary']['spot_count']}",
        f"**Hotspots**: {result['summary']['hotspot_count']}",
        f"**Unassigned spots**: {result['summary']['unassigned_count']}",
        "",
        "| Spot | X | Y | Region | Hotspot | EPCAM | PTPRC | COL1A1 | MKI67 | Note |",
        "|---|---:|---:|---|---|---:|---:|---:|---:|---|",
    ]
    for spot in result["spots"]:
        rows.append(f"| {spot['spot_id']} | {spot['x']} | {spot['y']} | {spot['region']} | {spot['hotspot']} | {spot['EPCAM']} | {spot['PTPRC']} | {spot['COL1A1']} | {spot['MKI67']} | {spot['region_reason'] or ''} |")
    rows.extend([
        "",
        "## Interpretation",
        "",
        "Regions are assigned by dominant marker expression. Coordinates are used for SVG placement only, not for region assignment.",
        "Hotspots are tumor-core or MKI67-dominant proliferative-core spots.",
        f"A spot whose highest marker level is shared by two or more markers has no dominant marker and is reported as `{UNASSIGNED}`, with the tie named in the Note column. An all-zero spot is one such case.",
        "",
        DISCLAIMER,
        "",
    ])
    (output_dir / "report.md").write_text("\n".join(rows), encoding="utf-8")
    write_repro_bundle(input_path, output_dir, demo)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Marker Dominance Mapper")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("marker_dominance_mapper_out"))
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args(argv)
    input_path = SKILL_DIR / "demo_marker_counts.csv" if args.demo else args.input
    if input_path is None:
        parser.error("--input is required unless --demo is used")
    try:
        result = map_spots(load_spots(input_path))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    write_outputs(result, input_path, args.output, args.demo)
    print(f"Marker Dominance Mapper wrote {args.output / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
