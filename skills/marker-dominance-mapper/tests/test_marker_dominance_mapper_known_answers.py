"""Known-answer tests for marker-dominance-mapper.

The region vocabulary is this skill's own, but the marker-to-cell-type mapping
behind it is published biology, and the geometry and the means are arithmetic
anyone can redo by hand. Each expected value below comes from one of those,
never from the skill's output:

* **PTPRC** encodes CD45, the receptor-type protein tyrosine phosphatase C
  expressed on essentially all nucleated haematopoietic cells and used as the
  pan-leukocyte marker (HGNC:9666; UniProt P08575). A spot dominated by PTPRC is
  immune-cell-rich.
* **EPCAM** encodes the epithelial cell adhesion molecule, restricted to
  epithelium and carcinoma (HGNC:11529; UniProt P16422).
* **COL1A1** encodes the alpha-1 chain of type I collagen, the dominant
  fibroblast/stromal transcript (HGNC:2197; UniProt P02452).
* **MKI67** encodes Ki-67, expressed in all active phases of the cell cycle and
  absent in G0; the standard proliferation marker (HGNC:7107; UniProt P46013).
* The SVG layout and the region means are checked against arithmetic done here,
  independently of the code.
* The invariants ("coordinates do not alter labels") are the contracts stated in
  this skill's own SKILL.md, which the code must honour.
"""

import importlib.util
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "marker_dominance_mapper.py"


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper_ka", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_module()
MARKERS = ["EPCAM", "PTPRC", "COL1A1", "MKI67"]


def spot(levels, spot_id="S1", x=0.0, y=0.0, total_counts=1000.0):
    row = {"spot_id": spot_id, "x": float(x), "y": float(y),
           "total_counts": float(total_counts)}
    row.update({marker: float(level) for marker, level in zip(MARKERS, levels)})
    return row


def region_of(levels, **kw):
    return MOD.map_spots([spot(levels, **kw)])["spots"][0]["region"]


def write_csv(path, rows, header=None, bom=False):
    columns = ["spot_id", "x", "y", "total_counts", *MARKERS]
    lines = [",".join(header or columns)]
    for row in rows:
        lines.append(",".join(str(row[column]) for column in columns))
    text = "\n".join(lines) + "\n"
    path.write_text(text, encoding="utf-8-sig" if bom else "utf-8")
    return path


# ── marker biology → region label ─────────────────────────────────────────────


@pytest.mark.parametrize("dominant,levels,expected", [
    # One marker clearly above the other three, in each of the four positions.
    ("PTPRC (CD45, pan-leukocyte)", [12, 80, 10, 5], "immune_edge"),
    ("EPCAM (epithelial adhesion molecule)", [110, 18, 20, 15], "tumor_core"),
    ("COL1A1 (type I collagen alpha-1)", [20, 15, 92, 8], "stromal_zone"),
    ("MKI67 (Ki-67 proliferation antigen)", [30, 12, 14, 140], "proliferative_core"),
])
def test_dominant_marker_picks_the_matching_region(dominant, levels, expected):
    """A spot whose highest marker is the pan-leukocyte phosphatase CD45
    (PTPRC) is immune, the epithelial adhesion molecule (EPCAM) is epithelial or
    carcinoma, type I collagen (COL1A1) is stroma, and Ki-67 (MKI67) is
    proliferating cells. Sources: UniProt P08575, P16422, P02452, P46013."""
    assert region_of(levels) == expected, dominant


def test_high_epcam_with_high_mki67_is_still_epithelial_when_epcam_leads():
    """A proliferating carcinoma spot expresses both EPCAM and MKI67. The rule
    documented in SKILL.md is dominance, not presence, so the label follows the
    larger of the two: with EPCAM 110 and MKI67 75 the spot is tumour, as in the
    shipped demo's SPOT_B2."""
    assert region_of([110, 18, 20, 75]) == "tumor_core"
    # And when Ki-67 overtakes it, the same spot becomes proliferative.
    assert region_of([75, 18, 20, 110]) == "proliferative_core"


def test_hotspots_are_the_epithelial_and_proliferative_regions():
    """SKILL.md: 'Hotspots are tumor-core or MKI67-dominant proliferative-core
    spots.' Immune and stromal spots are not hotspots."""
    expected = {"tumor_core": True, "proliferative_core": True,
                "immune_edge": False, "stromal_zone": False}
    for levels in ([110, 1, 1, 1], [1, 1, 1, 110], [1, 110, 1, 1], [1, 1, 110, 1]):
        mapped = MOD.map_spots([spot(levels)])["spots"][0]
        assert mapped["hotspot"] is expected[mapped["region"]]


# ── arithmetic the report publishes ───────────────────────────────────────────


def test_region_mean_total_counts_is_the_arithmetic_mean():
    """Two immune spots with 900 and 870 total counts average 885.0; two
    epithelial spots with 1200 and 1250 average 1225.0. Hand arithmetic over the
    shipped demo's values."""
    spots = [
        spot([12, 80, 10, 5], "A1", total_counts=900),
        spot([18, 76, 12, 6], "A2", total_counts=870),
        spot([95, 20, 18, 70], "B1", total_counts=1200),
        spot([110, 18, 20, 75], "B2", total_counts=1250),
    ]
    means = {r["region"]: r["mean_total_counts"] for r in MOD.map_spots(spots)["regions"]}
    assert means == {"immune_edge": 885.0, "tumor_core": 1225.0}


def test_summary_counts_match_the_rows():
    """Six demo spots: two immune, two epithelial, two stromal; three regions and
    two hotspots (the two epithelial spots). Counted by hand from
    demo_marker_counts.csv."""
    demo = list(MOD.load_spots(SKILL_DIR / "demo_marker_counts.csv"))
    result = MOD.map_spots(demo)
    assert result["summary"]["spot_count"] == 6
    assert result["summary"]["region_count"] == 3
    assert result["summary"]["hotspot_count"] == 2


# ── the SVG has to place the spots where the coordinates say ──────────────────


def circle_centres(svg_path):
    """(cx, cy) of each spot circle, legend swatches excluded.

    The legend sits at a fixed cx of 360 with r=6; spot circles carry r=10 or
    r=13.
    """
    root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    return [(float(c.get("cx")), float(c.get("cy")))
            for c in root.iter("{http://www.w3.org/2000/svg}circle")
            if float(c.get("r")) > 6]


def test_svg_spreads_spots_across_the_plot_area(tmp_path):
    """Three spots on a diagonal, one plot area: the leftmost must sit at the
    left edge of the plot area and the rightmost at its right edge, with the
    middle one halfway between, whatever absolute coordinates the array uses.
    Array platforms number their spots in the thousands (a Visium array's pixel
    coordinates start in the thousands, not at zero), and dividing by the maximum
    alone mapped x of 4000, 4250 and 4500 to 88.9, 94.4 and 100 per cent of the
    width: the whole tissue collapsed into the right-hand ninth of the canvas and
    overlapped the legend. The spacing below is hand-computed from the geometry,
    not read from the code."""
    rows = [spot([80, 10, 10, 5], "V1", x=4000, y=3000),
            spot([10, 80, 10, 5], "V2", x=4250, y=3300),
            spot([10, 10, 80, 5], "V3", x=4500, y=3600)]
    MOD.write_outputs(MOD.map_spots(rows), tmp_path / "in.csv", tmp_path / "out", False)
    centres = circle_centres(tmp_path / "out" / "figures" / "marker_map.svg")
    xs = [cx for cx, _ in centres]
    ys = [cy for _, cy in centres]
    assert xs == sorted(xs) and ys == sorted(ys)
    # Evenly spaced, because the input coordinates are evenly spaced.
    assert xs[1] - xs[0] == pytest.approx(xs[2] - xs[1], abs=0.2)
    assert ys[1] - ys[0] == pytest.approx(ys[2] - ys[1], abs=0.2)
    # And the span uses the plot area rather than a ninth of it.
    assert xs[-1] - xs[0] > 200
    assert ys[-1] - ys[0] > 140


def test_svg_keeps_every_spot_inside_the_canvas_and_clear_of_the_legend(tmp_path):
    """The canvas is 420 by 320 and the legend column is drawn at cx 360. A spot
    circle of radius 13 centred beyond 347 overlaps it, and one centred beyond
    407 leaves the canvas. Both bounds are read off the SVG header the skill
    writes, not off the placement code."""
    rows = [spot([80, 10, 10, 5], f"S{i}", x=10_000 + i * 37, y=20_000 + i * 53)
            for i in range(12)]
    MOD.write_outputs(MOD.map_spots(rows), tmp_path / "in.csv", tmp_path / "out", False)
    for cx, cy in circle_centres(tmp_path / "out" / "figures" / "marker_map.svg"):
        assert 13 <= cx <= 347, cx
        assert 13 <= cy <= 307, cy


def test_svg_centres_a_single_spot_rather_than_pinning_it_to_an_edge(tmp_path):
    """With one spot, or with every spot on one line, there is no range to scale
    against. The map then has to place them in the middle of the axis; dividing
    by a zero range would be undefined and dividing by the maximum pins them to
    an edge."""
    MOD.write_outputs(MOD.map_spots([spot([80, 10, 10, 5], "ONE", x=7_500, y=7_500)]),
                      tmp_path / "in.csv", tmp_path / "out", False)
    (cx, cy), = circle_centres(tmp_path / "out" / "figures" / "marker_map.svg")
    assert 150 <= cx <= 230
    assert 120 <= cy <= 200


# ── input a spreadsheet really produces ───────────────────────────────────────


def test_csv_saved_from_a_spreadsheet_with_a_byte_order_mark_is_read(tmp_path):
    """Excel and Numbers write "CSV UTF-8" with a byte-order mark, so the first
    header cell arrives as "\\ufeffspot_id". The mark is metadata, not part of
    the column name (Unicode 15.0, U+FEFF as a signature), and reading the file
    as plain UTF-8 made the skill reject a file whose spot_id column is plainly
    there, with the self-contradicting message "missing required columns:
    ['spot_id']"."""
    path = write_csv(tmp_path / "spots.csv",
                     [spot([80, 10, 10, 5], "S1"), spot([10, 80, 10, 5], "S2")],
                     bom=True)
    assert "\ufeff" in path.read_text(encoding="utf-8")[:2]
    spots = MOD.load_spots(path)
    assert [s["spot_id"] for s in spots] == ["S1", "S2"]
    assert MOD.map_spots(spots)["spots"][0]["region"] == "tumor_core"


# ── contracts SKILL.md states ────────────────────────────────────────────────


@settings(deadline=None, max_examples=60)
@given(
    levels=st.lists(st.integers(min_value=0, max_value=5000), min_size=4, max_size=4),
    x=st.floats(0, 10_000, allow_nan=False, allow_infinity=False),
    y=st.floats(0, 10_000, allow_nan=False, allow_infinity=False),
)
def test_coordinates_never_change_the_region(levels, x, y):
    """SKILL.md: "The `x` and `y` coordinates are used only to draw the SVG
    layout, not to assign regions." Moving a spot must leave its label alone."""
    assert region_of(levels, x=x, y=y) == region_of(levels, x=0.0, y=0.0)


@settings(deadline=None, max_examples=60)
@given(
    levels=st.lists(st.integers(min_value=0, max_value=2000), min_size=4, max_size=4),
    factor=st.integers(min_value=2, max_value=50),
)
def test_region_depends_on_the_ranking_not_the_depth(levels, factor):
    """Dominance is ordinal: multiplying every marker in a spot by the same
    positive number leaves the ranking, and therefore the label, unchanged. A
    rule that compared against an absolute cut-off would fail this."""
    assert region_of([v * factor for v in levels]) == region_of(levels)


@settings(deadline=None, max_examples=40)
@given(totals=st.lists(st.integers(min_value=1, max_value=10_000),
                       min_size=2, max_size=5))
def test_total_counts_never_change_a_region(totals):
    """Sequencing depth is not a marker. Two spots with identical marker levels
    and different total counts get the same label."""
    spots = [spot([80, 10, 10, 5], f"S{i}", total_counts=t) for i, t in enumerate(totals)]
    regions = {s["region"] for s in MOD.map_spots(spots)["spots"]}
    assert regions == {"tumor_core"}


def test_result_json_carries_the_disclaimer_and_every_spot(tmp_path):
    """Safety boundary: every ClawBio report carries the medical disclaimer, and
    no spot may be dropped between the input table and the outputs."""
    rows = [spot([80, 10, 10, 5], f"S{i}", x=i, y=i) for i in range(5)]
    out = tmp_path / "out"
    MOD.write_outputs(MOD.map_spots(rows), tmp_path / "in.csv", out, False)
    result = json.loads((out / "result.json").read_text())
    assert "not a medical device" in result["disclaimer"]
    assert len(result["spots"]) == 5
    assert "not a medical device" in (out / "report.md").read_text()
    table = (out / "tables" / "mapped_spots.csv").read_text().splitlines()
    assert len(table) == 6  # header plus five spots
