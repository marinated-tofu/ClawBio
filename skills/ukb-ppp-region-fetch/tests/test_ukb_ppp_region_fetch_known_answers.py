"""Known answers for the UKB-PPP region fetcher.

Two kinds of expected value, neither computed by the code under test:

* counted or read with gzip + json directly from the bundled SORT1 slice, which holds the REGENIE rows of
  Sun et al. 2023 (doi:10.1038/s41586-023-06592-6) in each variant's `raw` field;
* synthetic archives in the published layout (one gzipped REGENIE file per chromosome inside a tar), where the
  answer is what the test wrote in.

Column meanings are those of the REGENIE documentation: ALLELE1 is the tested allele, A1FREQ its frequency,
BETA its effect, LOG10P is -log10(P), and chromosome X is written 23.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import os
import subprocess
import sys
import tarfile
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL))
import ukb_ppp_region_fetch as ppp  # noqa: E402

SLICE = SKILL / "bundled_slices" / "SORT1__EUR__chr1__108774968_109774968.json.gz"
SORT1 = {"protein_label": "SORT1", "ancestry": "EUR", "chromosome": "1", "start_bp": 109174968, "end_bp": 109374968}


@pytest.fixture(scope="module")
def raw_rows():
    with gzip.open(SLICE, "rt") as f:
        return [v["raw"] for v in json.load(f)["variants"]]


@pytest.fixture(autouse=True)
def no_token(monkeypatch):
    monkeypatch.delenv("SYNAPSE_AUTH_TOKEN", raising=False)


def run(tmp_path, config, name="out"):
    cfg = tmp_path / "config.json"
    cfg.write_text(config if isinstance(config, str) else json.dumps(config))
    out = tmp_path / name
    return ppp.main(["--input", str(cfg), "--output", str(out)]), out


def table(out):
    with open(out / "variants.tsv") as f:
        return list(csv.DictReader((x for x in f if not x.startswith("#")), delimiter="\t"))


def regenie(chrom="1", pos=1000, a0="A", a1="G", freq="0.2", info="0.99", n="33000", test="ADD", beta="0.1", se="0.01", log10p="22.9"):
    return f"{chrom} {pos} {chrom}:{pos}:{a0}:{a1}:imp:v1 {a0} {a1} {freq} {info} {n} {test} {beta} {se} 100 {log10p} NA"


def archive(path, rows, member="discovery_chr1_SORT1.regenie.gz", header=" ".join(ppp.REGENIE_COLUMNS)):
    blob = gzip.compress(("\n".join([header, *rows]) + "\n").encode())
    with tarfile.open(path, "w") as tf:
        info = tarfile.TarInfo(member)
        info.size = len(blob)
        tf.addfile(info, io.BytesIO(blob))
    return path


def extract(path, chrom="1", start=1, end=10_000):
    return ppp._extract_region_from_tar(tar_path=path, chromosome=chrom, start_bp=start, end_bp=end)[0]


def index(*names):
    lister = MagicMock()
    lister.list_folder.return_value = [{"name": n, "id": f"syn{i}"} for i, n in enumerate(names)]
    return ppp._ProteinIndex(lister, "EUR")


# ---- the bundled slice ----


def test_lead_variant_of_the_demo(tmp_path, raw_rows):
    """The smallest P is at 109330668 (LOG10P 96.75), not at rs12740374 (109274968, LOG10P 40.3)."""
    top = max(raw_rows, key=lambda r: float(r["LOG10P"]))
    assert (top["GENPOS"], top["ALLELE0"], top["ALLELE1"]) == ("109330668", "G", "A")
    out = tmp_path / "demo"
    assert ppp.main(["--demo", "--output", str(out)]) == 0
    rows = table(out)
    assert len(rows) == len(raw_rows) == 5205
    best = min(rows, key=lambda r: float(r["p"]))
    assert best["variant_id"] == "1_109330668_G_A"
    assert float(best["beta"]) == pytest.approx(-0.186534)
    first_line = next(x for x in (out / "report.md").read_text().splitlines() if x.startswith("| 1_"))
    assert first_line.startswith("| 1_109330668_G_A | A | 0.227 | -0.1865")


@pytest.mark.parametrize("label", ["SORT1", "sort1", "Q99523", "OID20213"])
def test_window_inside_the_bundled_slice_needs_no_token(tmp_path, raw_rows, label):
    code, out = run(tmp_path, SORT1 | {"protein_label": label})
    assert code == 0
    want = [r["GENPOS"] for r in raw_rows if 109174968 <= int(r["GENPOS"]) <= 109374968]
    assert [r["position_bp"] for r in table(out)] == want
    assert len(want) == 966


@pytest.mark.parametrize("change", [{"end_bp": 109774969}, {"start_bp": 108774967}, {"ancestry": "AFR"}, {"protein_label": "PCSK9"}, {"chromosome": "2"}])
def test_anything_outside_the_bundle_is_refused_without_a_token(tmp_path, capsys, change):
    """A window that is only partly covered must not come back as if it were complete."""
    code, out = run(tmp_path, SORT1 | change)
    assert code == 2 and not out.exists()
    err = capsys.readouterr().err
    assert "SYNAPSE_AUTH_TOKEN" in err and "nothing was written" in err


@settings(max_examples=25, deadline=None)
@given(st.integers(108774968, 109774968), st.integers(0, 300_000))
def test_any_contained_window_equals_the_filtered_rows(raw_rows, start, width):
    end = min(start + width, 109774968)
    got = ppp.UKBPPPClient(allow_live_fetch=False).fetch_region(**(SORT1 | {"start_bp": start, "end_bp": end}))
    want = [(r["GENPOS"], r["ALLELE0"], r["ALLELE1"]) for r in raw_rows if start <= int(r["GENPOS"]) <= end]
    assert [(str(v.position), v.ref, v.alt) for v in got.variants] == want
    assert got.n_variants == len(want)


def test_table_states_the_effect_allele_frequency(tmp_path, raw_rows):
    """`maf` alone cannot tell which allele is rare: 109430765 A>G has A1FREQ above 0.5."""
    code, out = run(tmp_path, SORT1 | {"end_bp": 109774968})
    assert code == 0
    row = next(r for r in table(out) if r["position_bp"] == "109430765")
    src = next(r for r in raw_rows if r["GENPOS"] == "109430765")
    assert float(row["eaf"]) == pytest.approx(float(src["A1FREQ"]), rel=1e-5)
    assert float(row["eaf"]) > 0.5 > float(row["maf"])
    assert row["n"] == src["N"] == "33628"


def test_empty_window_is_not_reported_as_no_signal(tmp_path):
    code, out = run(tmp_path, SORT1 | {"start_bp": 108774968, "end_bp": 108774968})
    assert code == 0
    assert "not evidence of no pQTL" in (out / "report.md").read_text()


# ---- REGENIE rows ----


@pytest.mark.parametrize("log10p", ["307.6", "323.4", "412.35", "2512.0817"])
def test_p_below_the_float_range_is_written_exactly(tmp_path, log10p):
    v = extract(archive(tmp_path / "a.tar", [regenie(log10p=log10p)]))[0]
    text = ppp.p_text(v)
    assert float(-Decimal(text).log10()) == pytest.approx(float(log10p), abs=1e-3)


@given(st.floats(0, 5000, allow_nan=False))
def test_p_text_keeps_log10p(log10p):
    v = ppp._normalise_row(dict(zip(ppp.REGENIE_COLUMNS, regenie(log10p=repr(log10p)).split())))
    assert float(-Decimal(ppp.p_text(v)).log10()) == pytest.approx(log10p, abs=1e-3)


@pytest.mark.parametrize("asked", ["X", "chrX", "23"])
@pytest.mark.parametrize(("member", "row"), [("d_chrX_P.regenie.gz", "23"), ("d_chr23_P.regenie.gz", "23"), ("d_chrX_P.regenie.gz", "X")])
def test_chromosome_x_under_either_name(tmp_path, asked, member, row):
    got = extract(archive(tmp_path / "x.tar", [regenie(chrom=row)], member), chrom=asked)
    assert [v.variant_id for v in got] == ["X_1000_A_G"]


def test_only_the_additive_test_is_returned(tmp_path):
    got = extract(archive(tmp_path / "a.tar", [regenie(), regenie(test="DOM", beta="0.9"), regenie(test="REC", beta="1.9")]))
    assert [v.beta for v in got] == [0.1]


def test_infinite_or_missing_numbers_are_blank(tmp_path):
    v = extract(archive(tmp_path / "a.tar", [regenie(beta="inf", se="NA", log10p="nan")]))[0]
    assert (v.beta, v.se, v.p_value) == (None, None, None)


def test_archive_without_an_effect_column_is_an_error(tmp_path):
    header = " ".join(ppp.REGENIE_COLUMNS).replace("BETA", "EFFECT")
    with pytest.raises(ppp.UKBPPPAccessError, match="BETA"):
        extract(archive(tmp_path / "a.tar", [regenie()], header=header))


@pytest.mark.parametrize("keep", [0, 300, 700])
def test_damaged_archive_is_an_error_with_advice(tmp_path, keep):
    path = archive(tmp_path / "a.tar", [regenie(pos=i, beta=str(i / 977)) for i in range(1, 400)])
    path.write_bytes(path.read_bytes()[:keep])
    with pytest.raises(ppp.UKBPPPAccessError, match="damaged or incomplete"):
        extract(path)


# ---- which protein file ----


def test_several_reagents_for_one_protein_must_be_chosen():
    """Different reagents are different assays; the first of the list is not "the" protein."""
    idx = index("ABC1_P11111_OID30001_v1_Oncology.tar", "ABC1_P11111_OID20002_v1_Neurology.tar")
    for label in ("ABC1", "P11111"):
        with pytest.raises(ppp.UKBPPPAccessError, match="OID20002.*OID30001"):
            idx.resolve(label)
    assert idx.resolve("OID30001")["olink_panel"] == "Oncology"


def test_symbols_with_lower_case_letters_and_complexes_are_found():
    idx = index("C1orf56_Q9BUN1_OID30003_v1_Oncology_II.tar", "AMY1A_AMY1B_P0DUB6_P0DTE7_OID30004_v1_Neurology_II.tar")
    assert idx.resolve("C1orf56")["olink_id"] == idx.resolve("c1ORF56")["olink_id"] == "OID30003"
    for label in ("AMY1A", "AMY1B", "P0DUB6", "P0DTE7"):
        assert idx.resolve(label)["olink_id"] == "OID30004"


# ---- errors: message, exit 2, no output folder ----


@pytest.mark.parametrize(("config", "says"), [
    ("{}", "protein_label"),
    ("[1, 2]", "object"),
    ("{not json", "error:"),
    (SORT1 | {"start_bp": 5, "end_bp": 4}, "not above end_bp"),
    (SORT1 | {"start_bp": "109,174,968"}, "whole numbers"),
    (SORT1 | {"chromosome": "99"}, "1-22 or X"),
    (SORT1 | {"ancestry": "Klingon"}, "ancestry must be one of"),
    (SORT1 | {"window": 5}, "unknown config key"),
])
def test_bad_config(tmp_path, capsys, config, says):
    code, out = run(tmp_path, config)
    assert code == 2 and not out.exists()
    assert says in capsys.readouterr().err


def test_network_failure_with_a_token(tmp_path, capsys, monkeypatch):
    import requests

    def refuse(*a, **k):
        raise requests.ConnectionError("no route")

    monkeypatch.setenv("SYNAPSE_AUTH_TOKEN", "not-a-real-token")
    monkeypatch.setattr(requests, "post", refuse)
    code, out = run(tmp_path, SORT1 | {"protein_label": "PCSK9"})
    assert code == 2 and not out.exists()
    err = capsys.readouterr().err
    assert "could not list Synapse folder" in err and "not-a-real-token" not in err


# ---- replay ----


def test_commands_sh_replays_a_config_run(tmp_path):
    code, out = run(tmp_path, SORT1)
    assert code == 0
    env = os.environ | {"CLAWBIO_ROOT": str(SKILL.parents[1]), "PYTHON": sys.executable}
    before = (out / "variants.tsv").read_bytes()
    script = (out / "reproducibility" / "commands.sh").read_text()
    assert str(tmp_path) not in script
    done = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], env=env, capture_output=True, text=True, timeout=90)
    assert done.returncode == 0, done.stderr
    assert (out / "variants.tsv").read_bytes() == before
