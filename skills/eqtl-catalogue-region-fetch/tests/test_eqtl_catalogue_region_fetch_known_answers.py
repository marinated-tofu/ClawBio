"""Known answers for the eQTL Catalogue region fetcher.

Column meanings are the catalogue's own (eQTL-Catalogue-resources, tabix/Columns.md): `alt` is the effect allele,
`ac` counts the alternative allele, `an` counts all alleles. One rsID is stored per line, so a variant with several
rsIDs is repeated (https://www.ebi.ac.uk/eqtl/Data_access). The files used here are synthetic; the answers are what
the test, or plain gzip + split on the bundled synthetic file, says is in them.
"""

from __future__ import annotations

import csv
import gzip
import http.server
import json
import os
import re
import subprocess
import sys
import threading
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL))
import eqtl_catalogue_region_fetch as eq  # noqa: E402

GENE = "ENSG00000134243"
DEMO = SKILL / "examples" / "synthetic" / "QTD000000.all.tsv.gz"


def line(trait=GENE, chrom="1", pos=1000, ref="A", alt="G", maf="0.2", p="1e-9", beta="0.5", se="0.08", ac="320", an="400",
         gene=None, rsid="rs1", variant=None):
    variant = f"chr{chrom}_{pos}_{ref}_{alt}" if variant is None else variant
    return "\t".join(map(str, [trait, chrom, pos, ref, alt, variant, 70, maf, p, beta, se, "SNP", ac, an, "NA", gene or trait, gene or trait, "5.1", rsid]))


def write(path, rows, header=True):
    text = "\n".join(([("\t".join(eq.FTP_COLUMNS))] if header else []) + rows) + "\n"
    path.write_bytes(gzip.compress(text.encode()))
    return path


def run(tmp_path, rows=None, name="QTD000266.all.tsv.gz", **config):
    """One CLI run on a local file."""
    cfg = {"dataset_id": "QTD000266", "chromosome": "1", "start_bp": 1, "end_bp": 10_000} | config
    if rows is not None:
        write(tmp_path / name, rows)
        cfg["sumstats_file"] = name
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    out = tmp_path / "out"
    return eq.main(["--input", str(tmp_path / "config.json"), "--output", str(out), "--no-cache"]), out


def table(out):
    with open(out / "variants.tsv") as f:
        return list(csv.DictReader((x for x in f if not x.startswith("#")), delimiter="\t"))


# ---- values ----


def test_effect_allele_frequency_is_ac_over_an(tmp_path):
    """ALT is the common allele here (320 of 400), which `maf` = 0.2 hides."""
    code, out = run(tmp_path, [line()])
    assert code == 0
    row = table(out)[0]
    assert (row["allele_b"], row["maf"], row["eaf"]) == ("G", "0.2", "0.8")
    assert "| G | 0.800 | 0.5 (0.08) | 1e-09 |" in (out / "report.md").read_text()


@pytest.mark.parametrize("ac,an", [("NA", "400"), ("10", "0"), ("500", "400"), ("", "")])
def test_frequency_is_blank_when_the_counts_cannot_give_it(tmp_path, ac, an):
    _, out = run(tmp_path, [line(ac=ac, an=an)])
    assert table(out)[0]["eaf"] == ""


@pytest.mark.parametrize("p", ["3.2e-310", "1.25e-330", "4.75e-1024"])
def test_p_below_the_float_range_is_kept(tmp_path, p):
    _, out = run(tmp_path, [line(p=p), line(pos=1001, p="1e-200")])
    assert Decimal(table(out)[0]["p"]) == Decimal(p)
    first = next(x for x in (out / "report.md").read_text().splitlines() if x.startswith("| 1_"))
    assert first.startswith("| 1_1000_A_G ")


@given(st.integers(1, 5000), st.integers(100, 999))
def test_p_text_round_trips(exponent, digits):
    text = f"{digits / 100}e-{exponent}"
    v = eq._normalise_row(dict(zip(eq.FTP_COLUMNS, line(p=text).split("\t"))))
    assert float(Decimal(eq.p_text(v)) / Decimal(text)) == pytest.approx(1, abs=1e-5)


def test_variant_without_an_id_is_named_by_its_alleles(tmp_path):
    """An rsID is shared by all alleles of a site, so it cannot stand in for the id."""
    _, out = run(tmp_path, [line(variant=""), line(variant="", alt="T")])
    assert [r["variant_id"] for r in table(out)] == ["1_1000_A_G", "1_1000_A_T"]


def test_all_rsids_reach_the_table(tmp_path):
    _, out = run(tmp_path, [line(rsid="rs1"), line(rsid="rs2")])
    assert [r["rsids"] for r in table(out)] == ["rs1;rs2"]


# ---- which rows ----


@pytest.mark.parametrize("key", ["gene_id", "molecular_trait_id"])
@pytest.mark.parametrize("asked", [GENE, GENE + ".17"])
def test_versioned_and_bare_gene_ids_match(tmp_path, key, asked):
    code, out = run(tmp_path, [line(), line(trait="ENSG00000000002")], **{key: asked})
    assert code == 0
    assert [r["molecular_trait_id"] for r in table(out)] == [GENE]


def test_gene_id_finds_splicing_clusters(tmp_path):
    """Splicing rows are named by cluster; only the gene_id column holds the gene."""
    rows = [line(trait="1:900:950:clu_1_+", gene=GENE), line(trait="1:400:450:clu_2_+", gene="ENSG00000000002")]
    _, out = run(tmp_path, rows, name="QTD000270.cc.tsv.gz", dataset_id="QTD000270", gene_id=GENE)
    assert [r["molecular_trait_id"] for r in table(out)] == ["1:900:950:clu_1_+"]
    report = (out / "report.md").read_text()
    assert "splicing" in report and "not necessarily untested" in report


def test_a_filter_that_matches_nothing_says_so(tmp_path):
    code, out = run(tmp_path, [line()], gene_id="ENSG00000999999")
    assert code == 0 and table(out) == []
    assert "The window has 1 rows, but none for ENSG00000999999" in (out / "report.md").read_text()


def test_an_empty_window_is_not_reported_as_no_eqtl(tmp_path):
    _, out = run(tmp_path, [line()], start_bp=5000)
    assert "not evidence of no eQTL" in (out / "report.md").read_text()


def test_a_mix_of_genes_is_pointed_out(tmp_path):
    _, out = run(tmp_path, [line(), line(trait="ENSG00000000002")])
    assert "mixes 2 molecular traits (1 different variants)" in (out / "report.md").read_text()


@pytest.mark.parametrize("asked", ["X", "chrX", "23"])
@pytest.mark.parametrize("stored", ["X", "chrX", "23"])
def test_chromosome_x_under_any_name(tmp_path, asked, stored):
    _, out = run(tmp_path, [line(chrom=stored, variant="")], chromosome=asked)
    assert [r["variant_id"] for r in table(out)] == ["X_1000_A_G"]


def test_report_states_tissue_and_donors(tmp_path):
    """QTD000266 is GTEx liver, 208 donors, in the catalogue's dataset table."""
    _, out = run(tmp_path, [line()])
    report = (out / "report.md").read_text()
    assert "GTEx | liver | quantification = gene expression" in report
    assert "**Donors:** 208" in report


# ---- the offline demo ----


def test_offline_demo_equals_the_file_filtered_by_hand(tmp_path):
    rows = [x.split("\t") for x in gzip.open(DEMO, "rt").read().splitlines()[1:]]
    want = {r[5][3:]: r for r in rows if r[16] == "ENSG00000000001" and 49_900_000 <= int(r[2]) <= 50_100_000}
    out = tmp_path / "demo"
    assert eq.main(["--demo", "synthetic_offline", "--output", str(out)]) == 0
    got = table(out)
    assert {r["variant_id"] for r in got} == set(want) and len(got) == len(want) == 33
    for r in got:
        source = want[r["variant_id"]]
        assert float(r["beta"]) == pytest.approx(float(source[9]), rel=1e-5)
        assert float(r["eaf"]) == pytest.approx(int(source[12]) / int(source[13]), rel=1e-5)
    assert "made up" in (out / "report.md").read_text()


# ---- errors: message, exit 2, no output folder ----


@pytest.mark.parametrize(("config", "says"), [
    ({"dataset_id": "GTEx liver"}, "QTD000276"),
    ({"chromosome": "99"}, "1-22, X, Y or MT"),
    ({"start_bp": 10, "end_bp": 5}, "not above end_bp"),
    ({"start_bp": "108,774,968"}, "whole numbers"),
    ({"file_class": "permuted"}, "'all' or 'cc'"),
    ({"sumstats_file": "absent.tsv.gz"}, "not found"),
    ({"dataset_id": "QTD999999"}, "not in the bundled eQTL Catalogue index"),
])
def test_bad_config(tmp_path, capsys, config, says):
    code, out = run(tmp_path, **config)
    assert code == 2 and not out.exists()
    err = capsys.readouterr().err
    assert says in err and "nothing was written" in err


def test_file_of_another_dataset_is_refused(tmp_path, capsys):
    """Its tissue label would otherwise be put on the wrong numbers."""
    code, _ = run(tmp_path, [line()], name="QTD000276.all.tsv.gz")
    assert code == 2 and "is the file of QTD000276" in capsys.readouterr().err


def test_damaged_or_foreign_file(tmp_path, capsys):
    path = write(tmp_path / "QTD000266.all.tsv.gz", [line(pos=i, beta=i / 977) for i in range(1, 500)])
    path.write_bytes(path.read_bytes()[:900])
    code, out = run(tmp_path, sumstats_file=path.name)
    assert code == 2 and not out.exists() and "cannot read" in capsys.readouterr().err
    path.write_bytes(gzip.compress(b"molecular_trait_id\tpvalue\nENSG1\t0.1\n"))
    code, out = run(tmp_path, sumstats_file=path.name)
    assert code == 2 and "does not have the columns" in capsys.readouterr().err


def test_unreachable_server(tmp_path, capsys, monkeypatch):
    pytest.importorskip("pysam")
    monkeypatch.setattr(eq.EQTLCatalogueClient.__init__, "__defaults__",
                        (None, "http://127.0.0.1:9/none", *eq.EQTLCatalogueClient.__init__.__defaults__[2:]))
    code, out = run(tmp_path)
    assert code == 2 and not out.exists()
    assert "could not open tabix index" in capsys.readouterr().err


# ---- cache and remote files ----


def test_damaged_cache_entry_is_fetched_again(tmp_path):
    cfg = {"dataset_id": "QTD000266", "chromosome": "1", "start_bp": 1, "end_bp": 10_000}

    class Client:
        dataset_index_path = eq.DATASET_INDEX_PATH

        def fetch_region(self, **k):
            path = write(tmp_path / "x.tsv.gz", [line()])
            return eq.fetch_region_from_file(path, "QTD000266", "1", 1, 10_000)

    cache = tmp_path / "cache"
    cache.mkdir()
    entry = cache / eq._cache_key(cfg)
    entry.write_text('{"dataset_id": "QTD0002')
    assert eq._fetch_with_cache(client=Client(), cfg=cfg, cache_dir=cache).n_variants == 1
    again = eq._fetch_with_cache(client=None or Client(), cfg=cfg, cache_dir=cache)
    assert (again.release.sample_size, again.variants[0].effect_allele_frequency) == (208, 0.8)
    assert [p.name for p in cache.iterdir()] == [entry.name]


def test_cache_key_separates_genes():
    cfg = {"dataset_id": "QTD000270", "chromosome": "1", "start_bp": 1, "end_bp": 2}
    assert len({eq._cache_key(cfg), eq._cache_key(cfg | {"gene_id": GENE}), eq._cache_key(cfg | {"gene_id": "ENSG00000000002"})}) == 3


@pytest.fixture
def server(tmp_path, monkeypatch):
    """A local web server with byte ranges, holding one indexed per-variant file."""
    pysam = pytest.importorskip("pysam")
    folder = tmp_path / "srv" / "QTS000015" / "QTD000266"
    folder.mkdir(parents=True)
    plain = folder / "t.tsv"
    plain.write_text("\n".join(["\t".join(eq.FTP_COLUMNS), *(line(pos=i) for i in range(1, 3000))]) + "\n")
    gz = str(folder / "QTD000266.all.tsv.gz")
    pysam.tabix_compress(str(plain), gz)
    pysam.tabix_index(gz, seq_col=1, start_col=2, end_col=2, line_skip=1)

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = tmp_path / "srv" / self.path.strip("/")
            if not path.is_file():
                return self.send_error(404)
            data = path.read_bytes()
            m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range") or "")
            self.send_response(206 if m else 200)
            if m:
                self.send_header("Content-Range", f"bytes {m[1]}-{len(data) - 1}/{len(data)}")
                data = data[int(m[1]):int(m[2] or len(data) - 1) + 1]
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except OSError:
                pass

        do_HEAD = do_GET

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.setenv(name, "127.0.0.1")
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def test_remote_fetch_leaves_nothing_in_the_working_folder(tmp_path, server, monkeypatch):
    """htslib saves the .tbi of a remote file in the working directory, and trusts one it finds there."""
    work = tmp_path / "work"
    work.mkdir()
    (work / "QTD000266.all.tsv.gz.tbi").write_bytes(b"stale")
    monkeypatch.chdir(work)
    got = eq.EQTLCatalogueClient(ftp_base=server).fetch_region("QTD000266", "1", 100, 102)
    assert [v.position for v in got.variants] == [100, 101, 102]
    assert [p.name for p in work.iterdir()] == ["QTD000266.all.tsv.gz.tbi"]
    assert Path.cwd() == work


def test_remote_chromosome_that_is_not_in_the_file(server):
    with pytest.raises(eq.EQTLCatalogueAPIError, match="no rows for chromosome 9"):
        eq.EQTLCatalogueClient(ftp_base=server).fetch_region("QTD000266", "9", 1, 2)


# ---- replay ----


def test_commands_sh_replays_the_offline_demo(tmp_path):
    out = tmp_path / "demo"
    assert eq.main(["--demo", "synthetic_offline", "--output", str(out)]) == 0
    before = (out / "variants.tsv").read_bytes()
    env = os.environ | {"CLAWBIO_ROOT": str(SKILL.parents[1]), "PYTHON": sys.executable}
    done = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], env=env, capture_output=True, text=True, timeout=90)
    assert done.returncode == 0, done.stderr
    assert (out / "variants.tsv").read_bytes() == before
