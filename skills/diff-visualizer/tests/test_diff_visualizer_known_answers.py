"""Known-answer, property and error-path tests for diff-visualizer.

Expected values are counted or computed by hand from the small tables written here.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "diff_visualizer.py"
sys.path.insert(0, str(SKILL))

import diff_visualizer as dv  # noqa: E402

# At padj <= 0.05 and |log2FC| >= 1, counted by hand: UP1, UP2, LOWUP are up and DN1 is down.
# SMALL has too small a change, NS too large a p-value, NOTEST no adjusted p-value.
DESEQ = """gene,baseMean,log2FoldChange,pvalue,padj
UP1,500,3.0,1e-9,1e-7
UP2,300,1.0,1e-4,0.01
DN1,800,-2.0,1e-6,1e-4
LOWUP,4,5.0,1e-3,0.02
SMALL,900,0.5,1e-8,1e-6
NS,700,2.0,0.2,0.4
NOTEST,2,2.5,0.01,
"""


def run(folder: Path, table: str, *flags: str, name: str = "de.csv"):
    (folder / name).write_text(table)
    out = folder / "out"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--input", str(folder / name), "--output", str(out), *flags],
        capture_output=True, text=True,
    )
    if done.returncode:
        return done, None, out
    return done, json.loads((out / "result.json").read_text()), out


def notes(result: dict) -> str:
    return "\n".join(result["data"]["notes"])


def test_significant_genes_counted_by_hand(tmp_path):
    """LOWUP passes both thresholds; the baseMean display filter used to drop it from the count."""
    _, result, out = run(tmp_path, DESEQ)
    assert result["summary"]["n_significant"] == 4
    assert (result["summary"]["n_up"], result["summary"]["n_down"]) == (3, 1)
    assert set(pd.read_csv(out / "tables" / "significant_genes.csv")["gene"]) == {"UP1", "UP2", "DN1", "LOWUP"}
    assert "1 significant gene(s) with baseMean of 10 or less" in notes(result)


def test_missing_padj_is_called_untested_not_unchanged(tmp_path):
    _, result, _ = run(tmp_path, DESEQ)
    assert "1 gene(s) have no adjusted p-value" in notes(result)


@pytest.mark.parametrize(
    "header, tool",
    [
        ("symbol,AveExpr,logFC,P.Value,adj.P.Val", "limma topTable"),
        ("gene_id,logCPM,logFC,PValue,FDR", "edgeR topTags"),
        (",baseline,avg_log2FC,p_val,p_val_adj", "Seurat FindMarkers"),
        (",baseMean,log2FoldChange,pvalue,padj", "DESeq2 write.csv"),
    ],
)
def test_other_tools_column_names_give_the_same_count(tmp_path, header, tool):
    """Column names from the limma, edgeR, Seurat and DESeq2 reference manuals."""
    table = header + "\n" + DESEQ.split("\n", 1)[1]
    _, result, _ = run(tmp_path, table)
    assert result is not None, tool
    assert result["summary"]["n_significant"] == 4
    assert result["summary"]["p_value_column"] == "padj"


def test_raw_p_values_are_not_called_adjusted(tmp_path):
    """With no padj column, NOTEST (p = 0.01) also passes, so 5 rows do and the label must differ."""
    table = "\n".join(line.rsplit(",", 1)[0] for line in DESEQ.strip().splitlines())
    _, result, out = run(tmp_path, table)
    assert result["summary"]["p_value_column"] == "pvalue"
    assert result["summary"]["n_significant"] == 5
    report = (out / "report.md").read_text()
    assert "0.05 on unadjusted p-value" in report
    assert "no adjusted p-values" in report


@pytest.mark.parametrize("bad", ["7.0", "-0.2"])
def test_minus_log10_column_is_refused(tmp_path, bad):
    """A p-value lies in [0, 1]. Clipping turned -0.2 into 1e-300, the strongest hit in the plot."""
    done, result, out = run(tmp_path, DESEQ.replace("1e-7", bad))
    assert result is None
    assert "not a p-value" in done.stderr
    assert not out.exists()


def test_nothing_significant_is_said_plainly(tmp_path):
    table = "gene,baseMean,log2FoldChange,pvalue,padj\nA,100,2,0.3,0.9\nB,200,-1.5,0.4,0.9\n"
    _, result, _ = run(tmp_path, table)
    assert result["summary"]["n_significant"] == 0
    assert "must not be called differentially expressed" in notes(result)


def test_seurat_all_clusters_table_is_refused(tmp_path):
    table = "gene,cluster,avg_log2FC,p_val,p_val_adj\nCD3D,0,2,0.001,0.01\nCD3D,1,-2,0.001,0.01\n"
    done, result, _ = run(tmp_path, table)
    assert result is None and "one cluster" in done.stderr


def test_direction_comes_from_the_upstream_contrast(tmp_path):
    source = tmp_path / "upstream"
    (source / "tables").mkdir(parents=True)
    (source / "tables" / "de_results.csv").write_text(DESEQ)
    (source / "result.json").write_text(json.dumps(
        {"skill": "rnaseq", "summary": {"contrast": "drug,dex,vehicle", "warnings": ["Fewer than 3 replicates"]}}
    ))
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(SCRIPT), "--input", str(source), "--output", str(out)], check=True, capture_output=True)
    result = json.loads((out / "result.json").read_text())
    assert result["summary"]["direction"] == "Positive log2 fold change means higher in dex than in vehicle."
    assert "Fewer than 3 replicates" in notes(result)


def test_direction_is_unknown_for_a_bare_table(tmp_path):
    _, result, _ = run(tmp_path, DESEQ)
    assert "does not say which group is the reference" in result["summary"]["direction"]


def test_log_cpm_uses_the_whole_library():
    """By hand: gene A is 100 of 1,000,000 reads in both samples, so its CPM is 100 in both.

    The old code divided by the total of the plotted genes only: A fell from 500,000 to about
    90,909 'CPM' because B rose, a five-fold drop that is not in the data.
    """
    counts = pd.DataFrame({"s1": [100, 100, 999_800], "s2": [100, 1000, 998_900]}, index=["A", "B", "rest"])
    got = dv._bulk_log_cpm_matrix(counts, ["A", "B"], ["s1", "s2"])
    np.testing.assert_allclose(np.expm1(got.loc["A"]), [100, 100])
    np.testing.assert_allclose(np.expm1(got.loc["B"]), [100, 1000])


def test_heatmap_groups_by_condition_not_by_batch():
    metadata = pd.DataFrame({"batch": ["a", "b"], "condition": ["x", "y"]}, index=["s1", "s2"])
    assert dv._infer_bulk_group_column(metadata, "") == "condition"
    assert dv._infer_bulk_group_column(metadata, "batch,a,b") == "batch"


def test_repeated_gene_names_keep_separate_bars(tmp_path, monkeypatch):
    drawn = {}
    monkeypatch.setattr(dv, "_save_current_figure", lambda path, dpi=180: drawn.setdefault("n", len(dv.plt.gca().patches)))
    df = pd.DataFrame({"gene": ["A", "A", "B"], "log2FoldChange": [3.0, -2.0, 1.0]})
    dv.plot_top_gene_bar(df, tmp_path / "x.png", top_genes=5, title="t")
    ys = [round(p.get_y(), 3) for p in dv.plt.gca().patches]
    dv.plt.close("all")
    assert drawn["n"] == 3 and len(set(ys)) == 3


CONTRAST = """names,scores,logfoldchanges,pvals,pvals_adj
CD79A,12,2.6,1e-9,1e-7
LTB,8,1.4,1e-4,4e-4
ACTB,7,0.2,1e-4,5e-4
CD3D,-9,-2.2,1e-8,1e-6
IL7R,-1,-1.5,0.2,0.4
"""


def test_scrna_count_applies_both_thresholds(tmp_path):
    """CD79A, LTB and CD3D pass both. ACTB's change is 0.2, below the stated threshold of 1."""
    _, result, _ = run(tmp_path, CONTRAST)
    assert result["summary"]["n_significant"] == 3


def test_scores_without_p_values_are_never_significant(tmp_path):
    """The top 10% of scores used to be reported as 'Significant rows'."""
    table = "names,scores\n" + "".join(f"G{i},{i}\n" for i in range(1, 31))
    _, result, out = run(tmp_path, table)
    assert result["summary"]["n_significant"] is None
    assert "Significant rows: **not assessed**" in (out / "report.md").read_text()


def test_marker_table_is_not_reported_as_zero_significant(tmp_path):
    _, result, _ = run(tmp_path, "cluster,names,scores\n0,CD79A,12\n1,CD3D,10\n")
    assert result["summary"]["n_significant"] is None


def test_adata_without_a_known_group_column_is_still_grouped(tmp_path):
    """Falls back to the only text column. Text columns are 'str', not 'object', in pandas 3."""
    obs = pd.DataFrame({"donor_type": ["p", "p", "q", "q"]}, index=list("wxyz"))
    adata = ad.AnnData(np.ones((4, 2)), obs=obs, var=pd.DataFrame(index=["CD79A", "CD3D"]))
    assert dv._infer_scrna_groupby(adata) == "donor_type"


def test_bundle_verifies_and_replays(tmp_path):
    folder = tmp_path / "my data"
    folder.mkdir()
    _, _, out = run(folder, DESEQ, "--padj-threshold", "0.01")
    for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines():
        digest, label = line.split("  ", 1)
        assert hashlib.sha256((out / label).read_bytes()).hexdigest() == digest
    done = subprocess.run(
        ["bash", str(out / "reproducibility" / "commands.sh")], capture_output=True, text=True, cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL.parents[1])},
    )
    assert done.returncode == 0, done.stderr
    first = (out / "tables" / "significant_genes.csv").read_bytes()
    assert (out / "replay" / "tables" / "significant_genes.csv").read_bytes() == first


def test_report_names_no_absolute_path(tmp_path):
    _, _, out = run(tmp_path, CONTRAST, "--adata", str(tmp_path / "gone.h5ad"))
    for name in ("report.md", "report.html", "result.json"):
        assert str(tmp_path) not in (out / name).read_text(), name


P = st.floats(0, 1) | st.just(float("nan"))
ROW = st.tuples(st.floats(-8, 8), P)


@settings(deadline=None)
@given(st.lists(ROW, min_size=1, max_size=30), st.randoms())
def test_significant_set_is_exact_and_order_free(rows, rnd):
    df = pd.DataFrame(rows, columns=["log2FoldChange", "padj"])
    df.insert(0, "gene", [f"G{i}" for i in range(len(df))])
    expected = {f"G{i}" for i, (lfc, p) in enumerate(rows) if p <= 0.05 and abs(lfc) >= 1}
    _, sig = dv._sorted_significant_bulk(df, padj_threshold=0.05, lfc_threshold=1.0)
    order = list(df.index)
    rnd.shuffle(order)
    _, shuffled = dv._sorted_significant_bulk(df.loc[order], padj_threshold=0.05, lfc_threshold=1.0)
    assert set(sig["gene"]) == set(shuffled["gene"]) == expected
