import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from inline_snapshot import snapshot

from clawbio.common import demo_runner


SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "marker_dominance_mapper.py"
DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare professional "
    "before making any medical decisions."
)


def load_module():
    spec = importlib.util.spec_from_file_location("marker_dominance_mapper", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_load_spots_rejects_missing_marker_columns(tmp_path):
    module = load_module()
    bad = tmp_path / "bad.csv"
    bad.write_text("spot_id,x,y,total_counts\nS1,0,0,100\n", encoding="utf-8")
    try:
        module.load_spots(bad)
    except ValueError as exc:
        assert "missing required columns" in str(exc).lower()
    else:
        raise AssertionError("missing marker columns should fail")


def test_empty_input_handled(tmp_path):
    module = load_module()
    empty = tmp_path / "empty.csv"
    empty.write_text("spot_id,x,y,total_counts,EPCAM,PTPRC,COL1A1,MKI67\n", encoding="utf-8")
    try:
        module.load_spots(empty)
    except ValueError as exc:
        assert "no spots" in str(exc).lower()
    else:
        raise AssertionError("empty input should fail")


def test_cli_rejects_malformed_input_without_traceback(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("spot_id,x,y,total_counts\nS1,0,0,100\n", encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(bad), "--output", str(tmp_path / "out")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 2
    assert "ERROR:" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_mapping_assigns_regions_and_hotspots():
    module = load_module()
    spots = module.load_spots(SKILL_DIR / "demo_marker_counts.csv")
    result = module.map_spots(spots)
    assert result["summary"]["spot_count"] == 6
    assert result["summary"]["hotspot_count"] == 2
    regions = {spot["spot_id"]: spot["region"] for spot in result["spots"]}
    assert regions["SPOT_A1"] == "immune_edge"
    assert regions["SPOT_B2"] == "tumor_core"
    assert regions["SPOT_C2"] == "stromal_zone"
    assert result["regions"][0]["region"] == "tumor_core"


def test_demo_cli_writes_expected_outputs(tmp_path):
    out = tmp_path / "marker_out"
    completed = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        text=True,
        capture_output=True,
        check=True,
    )
    assert "Marker Dominance Mapper" in completed.stdout
    report = (out / "report.md").read_text(encoding="utf-8")
    assert DISCLAIMER in report
    assert "tumor_core" in report
    assert "Synthetic demo data" in report
    result = json.loads((out / "result.json").read_text(encoding="utf-8"))
    assert result["skill"] == "marker-dominance-mapper"
    assert result["summary"]["hotspot_count"] == 2
    assert (out / "tables" / "mapped_spots.csv").exists()
    assert (out / "tables" / "region_summary.csv").exists()
    assert (out / "figures" / "marker_map.svg").exists()
    assert (out / "reproducibility" / "commands.sh").exists()


def test_demo_reproducibility_bundle_is_complete(tmp_path):
    out = tmp_path / "repro_out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        text=True,
        capture_output=True,
        check=True,
    )
    repro = out / "reproducibility"

    commands_text = (repro / "commands.sh").read_text(encoding="utf-8")
    assert "CLAWBIO_ROOT" in commands_text
    assert "$OUTPUT_DIR" in commands_text
    assert str(out) not in commands_text

    environment = (repro / "environment.yml").read_text(encoding="utf-8")
    assert "name: clawbio-marker-dominance-mapper" in environment

    checksum_lines = [
        line
        for line in (repro / "checksums.sha256").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert checksum_lines
    labels = set()
    for line in checksum_lines:
        digest, label = line.split("  ", 1)
        assert len(digest) == 64
        labels.add(label)
        assert (out / label).exists()
    assert {"report.md", "result.json", "tables/mapped_spots.csv", "tables/region_summary.csv", "figures/marker_map.svg"} <= labels


def test_demo_outputs_are_byte_stable_across_hash_seeds(tmp_path):
    """Checksums are only meaningful if two identical runs produce identical bytes."""
    import os

    digests = []
    for seed in ("0", "12345"):
        out = tmp_path / f"run_{seed}"
        env = dict(os.environ, PYTHONHASHSEED=seed)
        subprocess.run(
            [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
            text=True,
            capture_output=True,
            check=True,
            env=env,
        )
        digests.append((out / "reproducibility" / "checksums.sha256").read_text(encoding="utf-8"))
    assert digests[0] == digests[1]


def test_demo_outputs_do_not_record_the_checkout_path(tmp_path):
    """Reports are shared; an absolute path leaks the user's name and folder layout."""
    outputs = demo_runner.demo_outputs("marker-dominance-mapper", tmp_path)
    leaks = [name for name, text in outputs.items() if str(demo_runner.PROJECT_ROOT) in text]
    assert leaks == []


# ── Demo output snapshot ──────────────────────────────────────────────────────
# AGENTS.md: every skill with a --demo pins its demo outputs, so a change that
# moves a demo number fails CI. Regenerate with
# `pytest skills/marker-dominance-mapper/tests -m demo_snapshot --inline-snapshot=fix`.

@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    assert demo_runner.demo_outputs("marker-dominance-mapper", tmp_path) == snapshot({'figures/marker_map.svg': """\
<svg xmlns="http://www.w3.org/2000/svg" width="420" height="320" viewBox="0 0 420 320">
<rect width="420" height="320" fill="#ffffff"/>
<text x="16" y="24" font-family="Arial" font-size="16" font-weight="bold">Marker dominance map</text>
<circle cx="40.0" cy="60.0" r="10" fill="#2b6cb0" opacity="0.85"/>
<text x="52.0" y="64.0" font-family="Arial" font-size="10">SPOT_A1</text>
<circle cx="340.0" cy="60.0" r="10" fill="#2b6cb0" opacity="0.85"/>
<text x="352.0" y="64.0" font-family="Arial" font-size="10">SPOT_A2</text>
<circle cx="40.0" cy="165.0" r="13" fill="#c53030" opacity="0.85"/>
<text x="52.0" y="169.0" font-family="Arial" font-size="10">SPOT_B1</text>
<circle cx="340.0" cy="165.0" r="13" fill="#c53030" opacity="0.85"/>
<text x="352.0" y="169.0" font-family="Arial" font-size="10">SPOT_B2</text>
<circle cx="40.0" cy="270.0" r="10" fill="#2f855a" opacity="0.85"/>
<text x="52.0" y="274.0" font-family="Arial" font-size="10">SPOT_C1</text>
<circle cx="340.0" cy="270.0" r="10" fill="#2f855a" opacity="0.85"/>
<text x="352.0" y="274.0" font-family="Arial" font-size="10">SPOT_C2</text>
<circle cx="360" cy="70" r="6" fill="#2b6cb0"/>
<text x="372" y="74" font-family="Arial" font-size="10">immune_edge</text>
<circle cx="360" cy="88" r="6" fill="#c53030"/>
<text x="372" y="92" font-family="Arial" font-size="10">tumor_core</text>
<circle cx="360" cy="106" r="6" fill="#2f855a"/>
<text x="372" y="110" font-family="Arial" font-size="10">stromal_zone</text>
<circle cx="360" cy="124" r="6" fill="#b7791f"/>
<text x="372" y="128" font-family="Arial" font-size="10">proliferative_core</text>
</svg>
""", 'report.md': """\
# Marker Dominance Mapper Report

**Input**: `demo_marker_counts.csv`
**Mode**: Synthetic demo data
**Spots mapped**: 6
**Hotspots**: 2

| Spot | X | Y | Region | Hotspot | EPCAM | PTPRC | COL1A1 | MKI67 |
|---|---:|---:|---|---|---:|---:|---:|---:|
| SPOT_A1 | 0.0 | 0.0 | immune_edge | False | 12.0 | 80.0 | 10.0 | 5.0 |
| SPOT_A2 | 1.0 | 0.0 | immune_edge | False | 18.0 | 76.0 | 12.0 | 6.0 |
| SPOT_B1 | 0.0 | 1.0 | tumor_core | True | 95.0 | 20.0 | 18.0 | 70.0 |
| SPOT_B2 | 1.0 | 1.0 | tumor_core | True | 110.0 | 18.0 | 20.0 | 75.0 |
| SPOT_C1 | 0.0 | 2.0 | stromal_zone | False | 20.0 | 15.0 | 92.0 | 8.0 |
| SPOT_C2 | 1.0 | 2.0 | stromal_zone | False | 24.0 | 16.0 | 98.0 | 10.0 |

## Interpretation

Regions are assigned by dominant marker expression. Coordinates are used for SVG placement only, not for region assignment.
Hotspots are tumor-core or MKI67-dominant proliferative-core spots.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.
""", 'result.json': """\
{
  "skill": "marker-dominance-mapper",
  "summary": {
    "spot_count": 6,
    "region_count": 3,
    "hotspot_count": 2
  },
  "spots": [
    {
      "spot_id": "SPOT_A1",
      "COL1A1": 10.0,
      "EPCAM": 12.0,
      "MKI67": 5.0,
      "PTPRC": 80.0,
      "total_counts": 900.0,
      "x": 0.0,
      "y": 0.0,
      "region": "immune_edge",
      "hotspot": false
    },
    {
      "spot_id": "SPOT_A2",
      "COL1A1": 12.0,
      "EPCAM": 18.0,
      "MKI67": 6.0,
      "PTPRC": 76.0,
      "total_counts": 870.0,
      "x": 1.0,
      "y": 0.0,
      "region": "immune_edge",
      "hotspot": false
    },
    {
      "spot_id": "SPOT_B1",
      "COL1A1": 18.0,
      "EPCAM": 95.0,
      "MKI67": 70.0,
      "PTPRC": 20.0,
      "total_counts": 1200.0,
      "x": 0.0,
      "y": 1.0,
      "region": "tumor_core",
      "hotspot": true
    },
    {
      "spot_id": "SPOT_B2",
      "COL1A1": 20.0,
      "EPCAM": 110.0,
      "MKI67": 75.0,
      "PTPRC": 18.0,
      "total_counts": 1250.0,
      "x": 1.0,
      "y": 1.0,
      "region": "tumor_core",
      "hotspot": true
    },
    {
      "spot_id": "SPOT_C1",
      "COL1A1": 92.0,
      "EPCAM": 20.0,
      "MKI67": 8.0,
      "PTPRC": 15.0,
      "total_counts": 980.0,
      "x": 0.0,
      "y": 2.0,
      "region": "stromal_zone",
      "hotspot": false
    },
    {
      "spot_id": "SPOT_C2",
      "COL1A1": 98.0,
      "EPCAM": 24.0,
      "MKI67": 10.0,
      "PTPRC": 16.0,
      "total_counts": 1010.0,
      "x": 1.0,
      "y": 2.0,
      "region": "stromal_zone",
      "hotspot": false
    }
  ],
  "regions": [
    {
      "region": "tumor_core",
      "spot_count": 2,
      "mean_total_counts": 1225.0
    },
    {
      "region": "immune_edge",
      "spot_count": 2,
      "mean_total_counts": 885.0
    },
    {
      "region": "stromal_zone",
      "spot_count": 2,
      "mean_total_counts": 995.0
    }
  ],
  "disclaimer": "ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions."
}
""", 'tables/mapped_spots.csv': """\
spot_id,x,y,total_counts,EPCAM,PTPRC,COL1A1,MKI67,region,hotspot
SPOT_A1,0.0,0.0,900.0,12.0,80.0,10.0,5.0,immune_edge,False
SPOT_A2,1.0,0.0,870.0,18.0,76.0,12.0,6.0,immune_edge,False
SPOT_B1,0.0,1.0,1200.0,95.0,20.0,18.0,70.0,tumor_core,True
SPOT_B2,1.0,1.0,1250.0,110.0,18.0,20.0,75.0,tumor_core,True
SPOT_C1,0.0,2.0,980.0,20.0,15.0,92.0,8.0,stromal_zone,False
SPOT_C2,1.0,2.0,1010.0,24.0,16.0,98.0,10.0,stromal_zone,False
""", 'tables/region_summary.csv': """\
region,spot_count,mean_total_counts
tumor_core,2,1225.0
immune_edge,2,885.0
stromal_zone,2,995.0
"""})
