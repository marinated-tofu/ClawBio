"""Known-answer, property and error-path tests for de-summary.

Expected counts and ranks are read off the small tables below by hand.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from inline_snapshot import snapshot

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "de_summary.py"
sys.path.insert(0, str(SKILL))

import de_summary as ds  # noqa: E402

# By hand at padj < 0.05 and |log2FC| >= 1: IL6, CXCL8 and EDGE_FC pass up, COL1A1 passes down.
# EDGE_P has padj exactly 0.05 (not below it), SMALL changes too little, NA_P was not judged.
TABLE = """gene,baseMean,log2FoldChange,pvalue,padj
SMALL,900,0.9,1e-12,1e-10
COL1A1,4000,-2.0,1e-9,1e-6
CXCL8,300,2.0,1e-8,1e-5
IL6,250,-0,1,1
IL6R,250,0.1,0.8,0.9
EDGE_FC,100,1.0,0.001,0.01
EDGE_P,100,3.0,0.01,0.05
NA_P,1,4.0,0.02,
ACTB,9000,0.1,0.5,0.7
""".replace("IL6,250,-0,1,1", "IL6,250,3.0,1e-8,1e-5")


def summarise(folder: Path, text: str, name: str = "de.csv", **kw) -> dict:
    (folder / name).write_text(text)
    return ds.run(folder / name, folder / "out", **kw)


def test_counts_and_ranking_by_hand(tmp_path):
    result = summarise(tmp_path, TABLE)
    stats = result["summary_statistics"]
    assert stats["total_genes_tested"] == 8
    assert (stats["significant_genes"], stats["up_regulated"], stats["down_regulated"]) == (4, 3, 1)
    top = pd.read_csv(tmp_path / "out" / "tables" / "top_genes.csv")
    # IL6 and CXCL8 tie on padj, so the larger change comes first (SKILL.md, step 3).
    assert list(top["gene"]) == ["COL1A1", "IL6", "CXCL8", "EDGE_FC"]
    assert list(top["direction"]) == ["down", "up", "up", "up"]


@pytest.mark.parametrize(
    "header",
    ["SYMBOL,AveExpr,logFC,P.Value,adj.P.Val", "gene_id,logCPM,logFC,PValue,FDR",
     ",pct,avg_log2FC,p_val,p_val_adj", ",baseMean,log2FoldChange,pvalue,padj"],
)
@pytest.mark.parametrize("sep", [",", "\t", ";"])
def test_every_tool_and_separator_gives_the_same_count(tmp_path, header, sep):
    """Column names from the limma, edgeR, Seurat and DESeq2 manuals. The file is called .txt."""
    text = (header + "\n" + TABLE.split("\n", 1)[1]).replace(",", sep)
    assert summarise(tmp_path, text, "table.txt")["summary_statistics"]["significant_genes"] == 4


def test_prefiltered_list_is_recognised(tmp_path):
    """If the largest padj is under the cut-off, unchanged genes were removed before we saw it."""
    text = "gene,log2FoldChange,padj\nA,2,0.001\nB,-3,0.01\n"
    warnings = " ".join(summarise(tmp_path, text)["warnings"])
    assert "pre-filtered" in warnings
    assert "100%" not in warnings


def test_dates_from_a_spreadsheet_are_caught(tmp_path):
    """Ziemann, Eren & El-Osta 2016 (Genome Biology 17:177): SEPT2 becomes 2-Sep, MARCH1 1-Mar."""
    text = TABLE + "2-Sep,100,2.5,1e-5,1e-3\n1-Mar,100,0.1,0.5,0.6\n"
    warnings = " ".join(summarise(tmp_path, text)["warnings"])
    assert "2 gene name(s) were turned into dates" in warnings


@pytest.mark.parametrize("name", ["SEPTIN2", "MARCHF1", "DEC1", "MARC1", "H2-Ab1", "7SK", "NKX2-1", "HLA-A", "OCT4"])
def test_real_gene_names_are_not_called_dates(name):
    assert not ds.EXCEL_DATE.match(name)


def test_share_of_significant_genes(tmp_path):
    """4 of 10 tested is 40%, above the 30% in SKILL.md; 3 of 10 is exactly 30% and is not."""
    row = "{},100,{},1e-5,{}\n"
    header = "gene,baseMean,log2FoldChange,pvalue,padj\n"
    make = lambda k: header + "".join(row.format(f"G{i}", 2 if i < k else 0, 0.001 if i < k else 0.9) for i in range(10))
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    assert any("40% of tested genes" in w for w in summarise(tmp_path / "a", make(4))["warnings"])
    assert summarise(tmp_path / "b", make(3))["warnings"] == []


def test_housekeeping_gene_is_flagged(tmp_path):
    text = TABLE.replace("ACTB,9000,0.1,0.5,0.7", "ACTB,9000,-1.6,1e-6,1e-4")
    assert any("ACTB" in w and "normalisation" in w for w in summarise(tmp_path, text)["warnings"])


def test_ensembl_ids_are_not_named_from_memory(tmp_path):
    text = "gene_id,log2FoldChange,padj\nENSG00000136244.12,3,0.001\nENSG00000075624,0.1,0.8\n"
    assert any("database IDs" in w for w in summarise(tmp_path, text)["warnings"])


def test_lookup_reports_each_kind_of_status(tmp_path):
    result = summarise(tmp_path, TABLE, genes=["il6", "COL1A1", "SMALL", "ACTB", "NA_P", "TP53"])
    status = {item["gene"]: item["status"] for item in result["genes_asked_about"]}
    assert status == {
        "IL6": "significant, up", "COL1A1": "significant, down",
        "SMALL": "significant, but changes less than 2-fold", "ACTB": "not significant",
        "NA_P": "not judged (no adjusted p-value)", "TP53": "not in the table",
    }


def test_direction_is_read_from_the_rnaseq_de_run(tmp_path):
    (tmp_path / "tables").mkdir()
    (tmp_path / "result.json").write_text(
        json.dumps({"summary": {"positive_log2fc_means": "higher in dex than in vehicle"}})
    )
    table = tmp_path / "tables" / "de_results.csv"
    table.write_text(TABLE)
    assert "higher in dex than in vehicle" in ds.run(table, tmp_path / "out")["direction"]


@pytest.mark.parametrize(
    "text, message",
    [
        ("gene,log2FoldChange,pvalue\nA,2,0.01\n", "No adjusted p-value column"),
        ("gene,padj\nA,0.01\n", "No gene or log2 fold change column"),
        ("gene,log2FoldChange,padj\nA,2,12.5\n", "outside 0 to 1"),
        ("gene,log2FoldChange,padj\nA,high,0.01\n", "not finite numbers"),
        ("gene,log2FoldChange,padj\nA,2,\nB,1,\n", "no numbers in it"),
        ("gene,cluster,avg_log2FC,p_val_adj\nA,0,2,0.01\nA,1,2,0.01\n", "one cluster"),
        ("gene,log2FoldChange,padj\n", "no rows"),
    ],
)
def test_unusable_tables_are_refused(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        summarise(tmp_path, text)
    assert not (tmp_path / "out").exists()


def test_no_hits_is_said_plainly(tmp_path):
    summarise(tmp_path, "gene,log2FoldChange,padj\nA,2,0.6\nB,0.1,0.9\n")
    assert "No gene passes both thresholds" in (tmp_path / "out" / "report.md").read_text()


def test_bundle_verifies_and_replays(tmp_path):
    out = tmp_path / "out"
    summarise(tmp_path, TABLE, comparison="up = higher in tumour", genes=["TP53"])
    for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines():
        digest, label = line.split("  ", 1)
        assert hashlib.sha256((out / label).read_bytes()).hexdigest() == digest
    done = subprocess.run(
        ["bash", str(out / "reproducibility" / "commands.sh")], capture_output=True, text=True,
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL.parents[1])},
    )
    assert done.returncode == 0, done.stderr
    name = Path("tables") / "significant_genes.csv"
    assert (out / "replay" / name).read_bytes() == (out / name).read_bytes()


def test_cli_demo_and_error(tmp_path):
    done = subprocess.run([sys.executable, str(SCRIPT), "--demo", "--output", str(tmp_path / "d")], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    report = (tmp_path / "d" / "report.md").read_text()
    assert "Synthetic demo data" in report and "not a medical device" in report
    again = subprocess.run([sys.executable, str(SCRIPT), "--demo", "--output", str(tmp_path / "d")], capture_output=True, text=True)
    assert again.returncode != 0 and again.stderr.startswith("ERROR:") and "not empty" in again.stderr


def test_demo_matches_its_snapshot(tmp_path):
    result = ds.run(ds.DEMO, tmp_path / "d", demo=True)
    assert result["summary_statistics"] == snapshot(
        {
            "rows": 197,
            "total_genes_tested": 197,
            "significant_genes": 17,
            "up_regulated": 12,
            "down_regulated": 5,
            "thresholds": {"padj_below": 0.05, "abs_log2fc_at_least": 1.0},
        }
    )


@settings(deadline=None)
@given(
    st.lists(st.tuples(st.floats(-6, 6), st.floats(0, 1) | st.just(float("nan"))), min_size=1, max_size=30),
    st.randoms(),
)
def test_hits_are_exact_sorted_and_independent_of_row_order(rows, rnd):
    frame = pd.DataFrame(rows, columns=["log2FC", "padj"]).assign(gene=[f"G{i}" for i in range(len(rows))])
    hits = ds.significant(frame)
    assert set(hits["gene"]) == {f"G{i}" for i, (fc, p) in enumerate(rows) if p < 0.05 and abs(fc) >= 1}
    assert hits["padj"].is_monotonic_increasing
    order = list(frame.index)
    rnd.shuffle(order)
    assert list(ds.significant(frame.loc[order])["gene"]) == list(hits["gene"])
