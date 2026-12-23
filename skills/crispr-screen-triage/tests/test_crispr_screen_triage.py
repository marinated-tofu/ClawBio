import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from inline_snapshot import snapshot
from clawbio.common import demo_runner
from hypothesis import given
from hypothesis import strategies as st


SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "crispr_screen_triage.py"
DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare professional "
    "before making any medical decisions."
)


def load_module():
    spec = importlib.util.spec_from_file_location("crispr_screen_triage", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_load_counts_rejects_non_numeric_counts(tmp_path):
    module = load_module()
    bad = tmp_path / "bad.csv"
    bad.write_text("guide_id,gene,control_count,treatment_count,essentiality,druggability\ng1,TP53,10,nope,0.5,0.5\n", encoding="utf-8")
    try:
        module.load_counts(bad)
    except ValueError as exc:
        assert "numeric" in str(exc).lower()
    else:
        raise AssertionError("non-numeric counts should fail")


def test_empty_input_handled(tmp_path):
    module = load_module()
    empty = tmp_path / "empty.csv"
    empty.write_text("guide_id,gene,control_count,treatment_count,essentiality,druggability\n", encoding="utf-8")
    try:
        module.load_counts(empty)
    except ValueError as exc:
        assert "no guides" in str(exc).lower()
    else:
        raise AssertionError("empty input should fail")


def test_cli_rejects_malformed_input_without_traceback(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "guide_id,gene,control_count,treatment_count,essentiality,druggability\ng1,TP53,10,nope,0.5,0.5\n",
        encoding="utf-8",
    )
    completed = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(bad), "--output", str(tmp_path / "out")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 2
    assert "ERROR:" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_triage_ranks_depleted_druggable_genes():
    module = load_module()
    rows = module.load_counts(SKILL_DIR / "demo_screen_counts.csv")
    result = module.triage_genes(rows)
    assert result["summary"]["gene_count"] == 10
    assert result["summary"]["guide_count"] == 20
    assert result["top_hits"][0]["gene"] == "BRCA1"
    assert result["top_hits"][0]["priority"] == "high"
    assert result["genes"][0]["median_log2_fold_change"] < -1.0
    assert result["genes"][0]["guide_count"] == 2
    assert {hit["gene"] for hit in result["top_hits"][:3]} == {"BRCA1", "PARP1", "ATR"}


def _guide(gene, control, treated, essentiality=0.5, druggability=0.5, guide_id=None):
    return {"guide_id": guide_id or f"g{gene}_{control}_{treated}", "gene": gene,
            "control_count": float(control), "treatment_count": float(treated),
            "essentiality": essentiality, "druggability": druggability}


@pytest.mark.parametrize("score, median_log2fc, expected", [
    (1.35, -1.0, "high"),     # both "high" thresholds are inclusive
    (1.34, -1.0, "medium"),
    (1.35, -0.99, "medium"),  # a high score alone is not enough: the depletion gate decides
    (2.0, -0.5, "medium"),
    (0.75, 0.0, "medium"),
    (0.74, 0.0, "watch"),
])
def test_priority_boundaries(score, median_log2fc, expected):
    assert load_module()._priority(score, median_log2fc) == expected


def test_median_of_odd_and_even_guide_counts():
    median = load_module()._median
    assert median([5.0]) == 5.0
    assert median([3.0, 1.0, 2.0]) == 2.0
    assert median([4.0, 1.0, 3.0, 2.0]) == 2.5


def test_low_count_flag_is_below_100_total_reads():
    result = load_module().triage_genes([_guide("A", 49, 50), _guide("A", 50, 50)])
    assert [g["low_count"] for g in result["guides"]] == [True, False]
    assert result["genes"][0]["low_count_guides"] == 1


def test_genes_with_equal_scores_are_ordered_by_name():
    result = load_module().triage_genes([_guide("ZZZ", 500, 100), _guide("AAA", 500, 100)])
    assert [g["gene"] for g in result["genes"]] == ["AAA", "ZZZ"]


def test_load_counts_names_each_missing_column(tmp_path):
    module = load_module()
    for column in sorted(module.REQUIRED_COLUMNS):
        kept = sorted(module.REQUIRED_COLUMNS - {column})
        path = tmp_path / f"no_{column}.csv"
        path.write_text(",".join(kept) + "\n" + ",".join("1" for _ in kept) + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match=f"missing required columns: .*'{column}'"):
            module.load_counts(path)


_RANK = {"watch": 0, "medium": 1, "high": 2}


@given(
    control=st.integers(0, 5000),
    treated=st.integers(0, 5000),
    fewer=st.integers(0, 5000),
    essentiality=st.floats(0, 1),
    druggability=st.floats(0, 1),
)
def test_more_depletion_never_lowers_priority(control, treated, fewer, essentiality, druggability):
    module = load_module()
    depleted = min(treated, fewer)

    def gene(t):
        return module.triage_genes([_guide("G", control, t, essentiality, druggability)])["genes"][0]

    base, more = gene(treated), gene(depleted)
    assert more["priority_score"] >= base["priority_score"]
    assert _RANK[more["priority"]] >= _RANK[base["priority"]]


def test_demo_cli_writes_expected_outputs(tmp_path):
    out = tmp_path / "crispr_out"
    completed = subprocess.run(
        [sys.executable, str(MODULE_PATH), "--demo", "--output", str(out)],
        text=True,
        capture_output=True,
        check=True,
    )
    assert "CRISPR Screen Triage" in completed.stdout
    report = (out / "report.md").read_text(encoding="utf-8")
    assert DISCLAIMER in report
    assert "BRCA1" in report
    assert "Synthetic demo data" in report
    result = json.loads((out / "result.json").read_text(encoding="utf-8"))
    assert result["skill"] == "crispr-screen-triage"
    assert result["top_hits"][0]["gene"] == "BRCA1"
    assert result["summary"]["guide_count"] == 20
    assert (out / "tables" / "triaged_genes.csv").exists()
    assert (out / "tables" / "guide_metrics.csv").exists()
    assert (out / "reproducibility" / "commands.sh").exists()


@pytest.mark.parametrize(
    "report",
    ["report.md", "result.json", "tables/triaged_genes.csv", "tables/guide_metrics.csv"],
)
def test_reports_do_not_record_the_input_directory(tmp_path, report):
    """Reports are shared; an absolute input path leaks the user's name and folder layout."""
    private_dir = tmp_path / "private_user_dir"
    private_dir.mkdir()
    counts = shutil.copy(SKILL_DIR / "demo_screen_counts.csv", private_dir / "screen.csv")
    out = tmp_path / "out"
    subprocess.run(
        [sys.executable, str(MODULE_PATH), "--input", str(counts), "--output", str(out)],
        text=True,
        capture_output=True,
        check=True,
    )
    text = (out / report).read_text(encoding="utf-8")
    assert str(private_dir) not in text and str(private_dir.resolve()) not in text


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
    assert "name: clawbio-crispr-screen-triage" in environment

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
    assert {"report.md", "result.json", "tables/triaged_genes.csv", "tables/guide_metrics.csv"} <= labels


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


# ── Demo output snapshot ──────────────────────────────────────────────────────
# Fails when a code change alters any demo number. If the change is intended,
# run `pytest skills/crispr-screen-triage/tests --inline-snapshot=fix`; it rewrites the
# snapshot() values below, and the PR diff shows which numbers moved.

@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    assert demo_runner.demo_outputs("crispr-screen-triage", tmp_path) == snapshot({'report.md': """\
# CRISPR Screen Triage Report

**Input**: `demo_screen_counts.csv`
**Mode**: Synthetic demo data
**Guides scored**: 20
**Genes scored**: 10
**Treatment library size factor (median ratio)**: 0.9789

| Rank | Gene | Guides | Median log2FC | Essentiality | Druggability | Score | Priority |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | BRCA1 | 2 | -2.599 | 0.95 | 0.88 | 1.84 | high |
| 2 | PARP1 | 2 | -1.997 | 0.9 | 0.92 | 1.508 | high |
| 3 | ATR | 2 | -1.419 | 0.86 | 0.8 | 1.153 | medium |
| 4 | RPL5 | 2 | -0.841 | 0.99 | 0.2 | 0.71 | watch |
| 5 | CTRL3 | 2 | 0.051 | 0.3 | 0.25 | 0.122 | watch |
| 6 | NOISE1 | 2 | 0.374 | 0.15 | 0.3 | 0.105 | watch |
| 7 | CTRL5 | 2 | 0.031 | 0.22 | 0.2 | 0.094 | watch |
| 8 | CTRL2 | 2 | 0.05 | 0.25 | 0.15 | 0.087 | watch |
| 9 | CTRL4 | 2 | 0.026 | 0.18 | 0.12 | 0.066 | watch |
| 10 | SAFE1 | 2 | 0.001 | 0.2 | 0.1 | 0.065 | watch |

## Interpretation

Top hits show replicated guide-level depletion plus user-supplied essentiality and druggability annotations.

Treatment counts are divided by the median-ratio size factor above before any fold change is computed, so a difference in sequencing depth between the two libraries is not read as depletion (Li et al., Genome Biol 2014;15:554). Only depletion scores: a gene that gained reads cannot reach a hit priority here.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.
""", 'result.json': """\
{
  "skill": "crispr-screen-triage",
  "summary": {
    "gene_count": 10,
    "guide_count": 20,
    "top_hit_count": 3,
    "treatment_size_factor": 0.9789
  },
  "guides": [
    {
      "guide_id": "gBRCA1_1",
      "gene": "BRCA1",
      "control_count": 1200.0,
      "druggability": 0.88,
      "essentiality": 0.95,
      "treatment_count": 190.0,
      "normalised_treatment_count": 194.1,
      "log2_fold_change": -2.622,
      "low_count": false
    },
    {
      "guide_id": "gBRCA1_2",
      "gene": "BRCA1",
      "control_count": 980.0,
      "druggability": 0.88,
      "essentiality": 0.95,
      "treatment_count": 160.0,
      "normalised_treatment_count": 163.46,
      "log2_fold_change": -2.577,
      "low_count": false
    },
    {
      "guide_id": "gPARP1_1",
      "gene": "PARP1",
      "control_count": 900.0,
      "druggability": 0.92,
      "essentiality": 0.9,
      "treatment_count": 215.0,
      "normalised_treatment_count": 219.64,
      "log2_fold_change": -2.03,
      "low_count": false
    },
    {
      "guide_id": "gPARP1_2",
      "gene": "PARP1",
      "control_count": 760.0,
      "druggability": 0.92,
      "essentiality": 0.9,
      "treatment_count": 190.0,
      "normalised_treatment_count": 194.1,
      "log2_fold_change": -1.964,
      "low_count": false
    },
    {
      "guide_id": "gATR_1",
      "gene": "ATR",
      "control_count": 750.0,
      "druggability": 0.8,
      "essentiality": 0.86,
      "treatment_count": 270.0,
      "normalised_treatment_count": 275.83,
      "log2_fold_change": -1.44,
      "low_count": false
    },
    {
      "guide_id": "gATR_2",
      "gene": "ATR",
      "control_count": 810.0,
      "druggability": 0.8,
      "essentiality": 0.86,
      "treatment_count": 300.0,
      "normalised_treatment_count": 306.48,
      "log2_fold_change": -1.399,
      "low_count": false
    },
    {
      "guide_id": "gRPL5_1",
      "gene": "RPL5",
      "control_count": 1500.0,
      "druggability": 0.2,
      "essentiality": 0.99,
      "treatment_count": 820.0,
      "normalised_treatment_count": 837.71,
      "log2_fold_change": -0.84,
      "low_count": false
    },
    {
      "guide_id": "gRPL5_2",
      "gene": "RPL5",
      "control_count": 1300.0,
      "druggability": 0.2,
      "essentiality": 0.99,
      "treatment_count": 710.0,
      "normalised_treatment_count": 725.34,
      "log2_fold_change": -0.841,
      "low_count": false
    },
    {
      "guide_id": "gSAFE1_1",
      "gene": "SAFE1",
      "control_count": 1000.0,
      "druggability": 0.1,
      "essentiality": 0.2,
      "treatment_count": 970.0,
      "normalised_treatment_count": 990.95,
      "log2_fold_change": -0.013,
      "low_count": false
    },
    {
      "guide_id": "gSAFE1_2",
      "gene": "SAFE1",
      "control_count": 940.0,
      "druggability": 0.1,
      "essentiality": 0.2,
      "treatment_count": 930.0,
      "normalised_treatment_count": 950.09,
      "log2_fold_change": 0.015,
      "low_count": false
    },
    {
      "guide_id": "gNOISE1_1",
      "gene": "NOISE1",
      "control_count": 600.0,
      "druggability": 0.3,
      "essentiality": 0.15,
      "treatment_count": 760.0,
      "normalised_treatment_count": 776.42,
      "log2_fold_change": 0.371,
      "low_count": false
    },
    {
      "guide_id": "gNOISE1_2",
      "gene": "NOISE1",
      "control_count": 550.0,
      "druggability": 0.3,
      "essentiality": 0.15,
      "treatment_count": 700.0,
      "normalised_treatment_count": 715.12,
      "log2_fold_change": 0.378,
      "low_count": false
    },
    {
      "guide_id": "gCTRL2_1",
      "gene": "CTRL2",
      "control_count": 820.0,
      "druggability": 0.15,
      "essentiality": 0.25,
      "treatment_count": 810.0,
      "normalised_treatment_count": 827.5,
      "log2_fold_change": 0.013,
      "low_count": false
    },
    {
      "guide_id": "gCTRL2_2",
      "gene": "CTRL2",
      "control_count": 760.0,
      "druggability": 0.15,
      "essentiality": 0.25,
      "treatment_count": 790.0,
      "normalised_treatment_count": 807.06,
      "log2_fold_change": 0.087,
      "low_count": false
    },
    {
      "guide_id": "gCTRL3_1",
      "gene": "CTRL3",
      "control_count": 1100.0,
      "druggability": 0.25,
      "essentiality": 0.3,
      "treatment_count": 1080.0,
      "normalised_treatment_count": 1103.33,
      "log2_fold_change": 0.004,
      "low_count": false
    },
    {
      "guide_id": "gCTRL3_2",
      "gene": "CTRL3",
      "control_count": 1050.0,
      "druggability": 0.25,
      "essentiality": 0.3,
      "treatment_count": 1100.0,
      "normalised_treatment_count": 1123.76,
      "log2_fold_change": 0.098,
      "low_count": false
    },
    {
      "guide_id": "gCTRL4_1",
      "gene": "CTRL4",
      "control_count": 690.0,
      "druggability": 0.12,
      "essentiality": 0.18,
      "treatment_count": 700.0,
      "normalised_treatment_count": 715.12,
      "log2_fold_change": 0.052,
      "low_count": false
    },
    {
      "guide_id": "gCTRL4_2",
      "gene": "CTRL4",
      "control_count": 720.0,
      "druggability": 0.12,
      "essentiality": 0.18,
      "treatment_count": 705.0,
      "normalised_treatment_count": 720.23,
      "log2_fold_change": 0.0,
      "low_count": false
    },
    {
      "guide_id": "gCTRL5_1",
      "gene": "CTRL5",
      "control_count": 880.0,
      "druggability": 0.2,
      "essentiality": 0.22,
      "treatment_count": 900.0,
      "normalised_treatment_count": 919.44,
      "log2_fold_change": 0.063,
      "low_count": false
    },
    {
      "guide_id": "gCTRL5_2",
      "gene": "CTRL5",
      "control_count": 930.0,
      "druggability": 0.2,
      "essentiality": 0.22,
      "treatment_count": 910.0,
      "normalised_treatment_count": 929.66,
      "log2_fold_change": -0.001,
      "low_count": false
    }
  ],
  "genes": [
    {
      "gene": "BRCA1",
      "guide_count": 2,
      "median_log2_fold_change": -2.599,
      "essentiality": 0.95,
      "druggability": 0.88,
      "low_count_guides": 0,
      "priority_score": 1.84,
      "priority": "high"
    },
    {
      "gene": "PARP1",
      "guide_count": 2,
      "median_log2_fold_change": -1.997,
      "essentiality": 0.9,
      "druggability": 0.92,
      "low_count_guides": 0,
      "priority_score": 1.508,
      "priority": "high"
    },
    {
      "gene": "ATR",
      "guide_count": 2,
      "median_log2_fold_change": -1.419,
      "essentiality": 0.86,
      "druggability": 0.8,
      "low_count_guides": 0,
      "priority_score": 1.153,
      "priority": "medium"
    },
    {
      "gene": "RPL5",
      "guide_count": 2,
      "median_log2_fold_change": -0.841,
      "essentiality": 0.99,
      "druggability": 0.2,
      "low_count_guides": 0,
      "priority_score": 0.71,
      "priority": "watch"
    },
    {
      "gene": "CTRL3",
      "guide_count": 2,
      "median_log2_fold_change": 0.051,
      "essentiality": 0.3,
      "druggability": 0.25,
      "low_count_guides": 0,
      "priority_score": 0.122,
      "priority": "watch"
    },
    {
      "gene": "NOISE1",
      "guide_count": 2,
      "median_log2_fold_change": 0.374,
      "essentiality": 0.15,
      "druggability": 0.3,
      "low_count_guides": 0,
      "priority_score": 0.105,
      "priority": "watch"
    },
    {
      "gene": "CTRL5",
      "guide_count": 2,
      "median_log2_fold_change": 0.031,
      "essentiality": 0.22,
      "druggability": 0.2,
      "low_count_guides": 0,
      "priority_score": 0.094,
      "priority": "watch"
    },
    {
      "gene": "CTRL2",
      "guide_count": 2,
      "median_log2_fold_change": 0.05,
      "essentiality": 0.25,
      "druggability": 0.15,
      "low_count_guides": 0,
      "priority_score": 0.087,
      "priority": "watch"
    },
    {
      "gene": "CTRL4",
      "guide_count": 2,
      "median_log2_fold_change": 0.026,
      "essentiality": 0.18,
      "druggability": 0.12,
      "low_count_guides": 0,
      "priority_score": 0.066,
      "priority": "watch"
    },
    {
      "gene": "SAFE1",
      "guide_count": 2,
      "median_log2_fold_change": 0.001,
      "essentiality": 0.2,
      "druggability": 0.1,
      "low_count_guides": 0,
      "priority_score": 0.065,
      "priority": "watch"
    }
  ],
  "top_hits": [
    {
      "gene": "BRCA1",
      "guide_count": 2,
      "median_log2_fold_change": -2.599,
      "essentiality": 0.95,
      "druggability": 0.88,
      "low_count_guides": 0,
      "priority_score": 1.84,
      "priority": "high"
    },
    {
      "gene": "PARP1",
      "guide_count": 2,
      "median_log2_fold_change": -1.997,
      "essentiality": 0.9,
      "druggability": 0.92,
      "low_count_guides": 0,
      "priority_score": 1.508,
      "priority": "high"
    },
    {
      "gene": "ATR",
      "guide_count": 2,
      "median_log2_fold_change": -1.419,
      "essentiality": 0.86,
      "druggability": 0.8,
      "low_count_guides": 0,
      "priority_score": 1.153,
      "priority": "medium"
    }
  ],
  "disclaimer": "ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions."
}
""", 'tables/guide_metrics.csv': """\
guide_id,gene,control_count,treatment_count,normalised_treatment_count,log2_fold_change,essentiality,druggability,low_count
gBRCA1_1,BRCA1,1200.0,190.0,194.1,-2.622,0.95,0.88,False
gBRCA1_2,BRCA1,980.0,160.0,163.46,-2.577,0.95,0.88,False
gPARP1_1,PARP1,900.0,215.0,219.64,-2.03,0.9,0.92,False
gPARP1_2,PARP1,760.0,190.0,194.1,-1.964,0.9,0.92,False
gATR_1,ATR,750.0,270.0,275.83,-1.44,0.86,0.8,False
gATR_2,ATR,810.0,300.0,306.48,-1.399,0.86,0.8,False
gRPL5_1,RPL5,1500.0,820.0,837.71,-0.84,0.99,0.2,False
gRPL5_2,RPL5,1300.0,710.0,725.34,-0.841,0.99,0.2,False
gSAFE1_1,SAFE1,1000.0,970.0,990.95,-0.013,0.2,0.1,False
gSAFE1_2,SAFE1,940.0,930.0,950.09,0.015,0.2,0.1,False
gNOISE1_1,NOISE1,600.0,760.0,776.42,0.371,0.15,0.3,False
gNOISE1_2,NOISE1,550.0,700.0,715.12,0.378,0.15,0.3,False
gCTRL2_1,CTRL2,820.0,810.0,827.5,0.013,0.25,0.15,False
gCTRL2_2,CTRL2,760.0,790.0,807.06,0.087,0.25,0.15,False
gCTRL3_1,CTRL3,1100.0,1080.0,1103.33,0.004,0.3,0.25,False
gCTRL3_2,CTRL3,1050.0,1100.0,1123.76,0.098,0.3,0.25,False
gCTRL4_1,CTRL4,690.0,700.0,715.12,0.052,0.18,0.12,False
gCTRL4_2,CTRL4,720.0,705.0,720.23,0.0,0.18,0.12,False
gCTRL5_1,CTRL5,880.0,900.0,919.44,0.063,0.22,0.2,False
gCTRL5_2,CTRL5,930.0,910.0,929.66,-0.001,0.22,0.2,False
""", 'tables/triaged_genes.csv': """\
gene,guide_count,median_log2_fold_change,essentiality,druggability,low_count_guides,priority_score,priority
BRCA1,2,-2.599,0.95,0.88,0,1.84,high
PARP1,2,-1.997,0.9,0.92,0,1.508,high
ATR,2,-1.419,0.86,0.8,0,1.153,medium
RPL5,2,-0.841,0.99,0.2,0,0.71,watch
CTRL3,2,0.051,0.3,0.25,0,0.122,watch
NOISE1,2,0.374,0.15,0.3,0,0.105,watch
CTRL5,2,0.031,0.22,0.2,0,0.094,watch
CTRL2,2,0.05,0.25,0.15,0,0.087,watch
CTRL4,2,0.026,0.18,0.12,0,0.066,watch
SAFE1,2,0.001,0.2,0.1,0,0.065,watch
"""})
