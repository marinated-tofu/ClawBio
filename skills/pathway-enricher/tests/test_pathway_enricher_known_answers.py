"""Known-answer, property and error-path tests for pathway-enricher.

No test uses the network. Enrichr rows are replayed from a published example.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))

import pathway_enricher as pe  # noqa: E402

# First row of the example in the CRAN enrichR README (GO_Molecular_Function / Biological_Process
# table), https://cran.r-project.org/web/packages/enrichR/readme/README.html, read 2026-12-23:
# overlap 3/12, P 0.0012685, adjusted 0.7123925, odds ratio 17.577061, combined score 117.23788.
README_ROW = [1, "Mitochondrial Transcription (GO:0006390)", 0.0012685, 17.577061, 117.23788,
              ["TFAM", "POLRMT", "TFB1M"], 0.7123925, 0, 0]


class FakeEnrichr:
    """Answers like Enrichr: every library gets the same rows."""

    def __init__(self, monkeypatch, rows=(README_ROW,), error: Exception | None = None):
        self.sent: list[str] = []

        class Reply:
            def __init__(self, body): self.body = body
            def raise_for_status(self): pass
            def json(self): return self.body

        def post(url, files, timeout):
            if error:
                raise error
            self.sent = files["list"][1].split("\n")
            return Reply({"userListId": 1})

        monkeypatch.setattr(pe.requests, "post", post)
        monkeypatch.setattr(pe.requests, "get", lambda url, params, timeout: Reply({params["backgroundType"]: list(rows)}))
        monkeypatch.setattr(pe.time, "sleep", lambda s: None)


def run(folder: Path, text: str, *flags, name="genes.txt") -> tuple[int, Path]:
    (folder / name).write_text(text)
    out = folder / "out"
    return pe.main(["--input", str(folder / name), "--output", str(out), *map(str, flags)]), out


# --- what Enrichr's columns mean ------------------------------------------------------------


def test_column_three_is_the_odds_ratio(monkeypatch):
    """-ln(0.0012685) * 17.577061 = 117.238, the published combined score, so column 3 is the
    odds ratio (Xie et al. 2021, Curr Protoc 1:e90) and the log is natural."""
    FakeEnrichr(monkeypatch)
    row = pe._query_library("1", "KEGG_2021_Human")[0]
    assert row["odds_ratio"] == 17.577061
    assert -math.log(row["pvalue"]) * row["odds_ratio"] == pytest.approx(row["combined_score"], rel=1e-4)


def test_unsignificant_term_is_never_shown_as_a_finding(tmp_path, monkeypatch):
    """The published row has adjusted p = 0.71."""
    FakeEnrichr(monkeypatch)
    code, out = run(tmp_path, "TFAM\nPOLRMT\nTFB1M\n", "--databases", "kegg")
    assert code == 0
    result = json.loads((out / "result.json").read_text())
    assert result["significant_counts"] == {"kegg": 0}
    assert result["top_results"]["kegg"][0]["significant"] is False
    assert any("No term is significant" in w for w in result["warnings"])
    assert "| no | 117.2 |" in (out / "report.md").read_text()


def test_top_n_limits_the_report_table(tmp_path, monkeypatch):
    FakeEnrichr(monkeypatch, [[i, f"Term{i}", 0.001, 5, 34, ["TFAM"], 0.01, 0, 0] for i in range(1, 9)])
    _, out = run(tmp_path, "TFAM\n", "--databases", "kegg", "--top-n", 2)
    report = (out / "report.md").read_text()
    assert "Term2" in report and "Term3" not in report
    assert "8 of 8 significant terms rest on one gene" in report


# --- reading the gene list --------------------------------------------------------------------

DE_TABLE = "gene,log2FoldChange,padj\nAPOE,2.1,0.001\nTREM2,1.5,0.04\nACTB,0.1,0.9\nBIN1,-2,\n"


def test_results_table_sends_only_its_significant_genes(tmp_path, monkeypatch):
    """The old parser sent every cell: GENE, LOG2FOLDCHANGE, 2.1, 0.001, ACTB..."""
    fake = FakeEnrichr(monkeypatch)
    _, out = run(tmp_path, DE_TABLE, "--databases", "kegg", name="de.csv")
    assert fake.sent == ["APOE", "TREM2"]
    assert "2 of 4 rows with padj < 0.05" in (out / "report.md").read_text()


@pytest.mark.parametrize("text", ["APOE TREM2 BIN1", "APOE;TREM2;BIN1", "APOE\tTREM2\tBIN1", "\ufeffAPOE\r\nTREM2\r\nBIN1\r\n", "gene\nAPOE\nTREM2\nBIN1\n"])
def test_common_list_layouts(tmp_path, text):
    path = tmp_path / "g.txt"
    path.write_text(text, encoding="utf-8")
    assert pe.parse_gene_file(path) == ["APOE", "TREM2", "BIN1"]


@pytest.mark.parametrize("text", ["ENSG00000130203\nENSG00000095970.12\n", "348\n54209\n", "rs429358\nrs7412\n"])
def test_ids_are_refused_not_reported_as_no_enrichment(tmp_path, monkeypatch, text):
    fake = FakeEnrichr(monkeypatch)
    code, out = run(tmp_path, text)
    assert code == 1 and fake.sent == [] and not out.exists()


def test_spreadsheet_dates_and_numbers_are_dropped_and_named(tmp_path):
    path = tmp_path / "g.txt"
    path.write_text("APOE\n1-Mar\n2-Sep\nHLA-DRB5\nNKX2-1\nC9orf72\n")
    genes, notes = pe.read_gene_list(path)
    assert genes == ["APOE", "HLA-DRB5", "NKX2-1", "C9ORF72"]
    assert "1-MAR" in notes[0] and "dates" in notes[1]


def test_mouse_symbols_are_flagged(tmp_path):
    path = tmp_path / "g.txt"
    path.write_text("Trem2\nApoe\nBin1\n")
    assert "mouse or rat" in " ".join(pe.read_gene_list(path)[1])


@settings(deadline=None)
@given(st.lists(st.sampled_from(["APOE", "TREM2", "HLA-A", "C9ORF72", "TP53"]), min_size=1), st.sampled_from(["\n", ",", ", ", "\r\n", ";"]))
def test_parsing_keeps_first_order_and_no_repeats(tmp_path_factory, genes, sep):
    path = tmp_path_factory.mktemp("g") / "g.txt"
    path.write_text(sep.join(genes), newline="")
    assert pe.parse_gene_file(path) == list(dict.fromkeys(genes))


# --- failures ----------------------------------------------------------------------------------


@pytest.mark.parametrize("error", [requests.exceptions.ProxyError("403"), requests.exceptions.ReadTimeout("slow"), ValueError("not JSON")])
def test_unreachable_enrichr_writes_nothing(tmp_path, monkeypatch, caplog, error):
    FakeEnrichr(monkeypatch, error=error)
    code, out = run(tmp_path, "APOE\n")
    assert code == 1 and not out.exists()
    assert "No enrichment was computed" in caplog.text


def test_existing_folder_is_not_overwritten(tmp_path, monkeypatch):
    FakeEnrichr(monkeypatch)
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "report.md").write_text("mine")
    assert run(tmp_path, "APOE\n")[0] == 1
    assert (tmp_path / "out" / "report.md").read_text() == "mine"


# --- local test --------------------------------------------------------------------------------


def local_files(folder: Path, gmt: str) -> list:
    (folder / "sets.gmt").write_text(gmt)
    (folder / "bg.txt").write_text("\n".join("ABCDEFGHIJ"))
    return ["--gmt", folder / "sets.gmt", "--background", folder / "bg.txt"]


def test_local_test_by_hand(tmp_path, monkeypatch):
    """Ten genes tested, four picked (A-D), a set of four that holds three of them.

    P(at least 3 of 4) = [C(4,3)*C(6,1) + C(4,4)*C(6,0)] / C(10,4) = (24 + 1) / 210 = 0.119048.
    A second set holding exactly the four picked genes: 1/210 = 0.0047619.
    Benjamini-Hochberg over two tests: 2 * 1/210 = 0.0095238, and 0.119048.
    """
    fake = FakeEnrichr(monkeypatch, error=AssertionError("must not go online"))
    flags = local_files(tmp_path, "THREE\tx\tA\tB\tC\tE\nALL\tx\tA\tB\tC\tD\nNONE\tx\tH\tI\n")
    code, out = run(tmp_path, "A\nB\nC\nD\n", *flags)
    assert code == 0 and fake.sent == []
    table = pd.read_csv(out / "tables" / "local_enrichment.csv").set_index("term")
    assert table.loc["THREE", "pvalue"] == pytest.approx(25 / 210)
    assert table.loc["ALL", "pvalue"] == pytest.approx(1 / 210)
    assert table.loc["ALL", "adj_pvalue"] == pytest.approx(2 / 210)
    assert table.loc["THREE", "adj_pvalue"] == pytest.approx(25 / 210)
    assert "NONE" not in table.index
    assert "nothing sent online" in (out / "report.md").read_text()


def test_background_changes_the_answer():
    """By hand: list = set = 5 genes. In a panel of 5 genes P = 1; in 100 genes P = 1/C(100,5)."""
    genes = list("ABCDE")
    assert pe.run_local(genes, {"S": set(genes)}, set(genes))[0]["pvalue"] == pytest.approx(1.0)
    wide = set(genes) | {f"X{i}" for i in range(95)}
    assert pe.run_local(genes, {"S": set(genes)}, wide)[0]["pvalue"] == pytest.approx(1 / math.comb(100, 5))


def test_gmt_needs_a_background(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, "A\n", "--gmt", tmp_path / "x.gmt")


def test_genes_outside_the_background_are_reported(tmp_path):
    flags = local_files(tmp_path, "S\tx\tA\tB\n")
    _, out = run(tmp_path, "A\nB\nZZZ\n", *flags)
    assert any("not in the background and were not tested: ZZZ" in w for w in json.loads((out / "result.json").read_text())["warnings"])


@settings(deadline=None)
@given(st.sets(st.sampled_from("ABCDEFGHIJKLMNOP"), min_size=1), st.sets(st.sampled_from("ABCDEFGHIJKLMNOP"), min_size=1))
def test_local_p_values_are_probabilities_and_overlap_is_symmetric(query, members):
    background = set("ABCDEFGHIJKLMNOP")
    there = pe.run_local(sorted(query), {"S": members}, background)
    back = pe.run_local(sorted(members), {"S": query}, background)
    assert bool(there) == bool(query & members)
    if there:
        assert 0 < there[0]["pvalue"] <= 1 + 1e-12
        assert there[0]["pvalue"] == pytest.approx(back[0]["pvalue"])


def test_bundle_verifies_and_replays(tmp_path):
    flags = local_files(tmp_path, "ALL\tx\tA\tB\tC\tD\n")
    _, out = run(tmp_path, "A\nB\nC\nD\n", *flags)
    for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines():
        digest, label = line.split("  ", 1)
        assert hashlib.sha256((out / label).read_bytes()).hexdigest() == digest
    done = subprocess.run(
        ["bash", str(out / "reproducibility" / "commands.sh")], capture_output=True, text=True,
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable, "CLAWBIO_ROOT": str(SKILL.parents[1])},
    )
    assert done.returncode == 0, done.stderr
    name = Path("tables") / "local_enrichment.csv"
    assert (out / "replay" / name).read_bytes() == (out / name).read_bytes()


def test_demo_replay_command_is_valid(tmp_path, monkeypatch):
    """It used to read `--input --demo`, which argparse rejects."""
    FakeEnrichr(monkeypatch)
    assert pe.main(["--demo", "--output", str(tmp_path / "o"), "--databases", "kegg"]) == 0
    text = (tmp_path / "o" / "reproducibility" / "commands.sh").read_text()
    assert "--demo" in text and "--input" not in text
    assert (tmp_path / "o" / "figures" / "bubble_chart_kegg.png").exists()
