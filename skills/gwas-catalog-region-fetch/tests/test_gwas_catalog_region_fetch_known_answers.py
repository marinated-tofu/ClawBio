"""Known-answer, property and failure tests for gwas-catalog-region-fetch.

Where the expected values come from:
- File layouts, hm_code meanings and the April 2023 change of layout: GWAS Catalog harmoniser documentation
  (https://ebispot.github.io/gwas-sumstats-harmoniser-documentation/, "Output folder structure") and
  https://www.ebi.ac.uk/gwas/docs/methods/summary-statistics/.
- X, Y, MT as 23, 24, 25 and the neg_log_10_p_value column: GWAS-SSF format (doi:10.1101/2022.07.15.500230).
- P-values below the float range: Python's decimal module.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests
import yaml
from hypothesis import given, settings, strategies as st

import gwas_catalog_region_fetch as grf

SKILL_DIR = Path(__file__).resolve().parent.parent
SSF = ["chromosome", "base_pair_location", "effect_allele", "other_allele", "beta", "standard_error",
       "effect_allele_frequency", "p_value", "rsid", "hm_code", "variant_id"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def fail(*a, **k):
        raise requests.ConnectionError("no network in unit tests")
    monkeypatch.setattr("requests.sessions.Session.request", fail)


def line(pos=100, chrom="1", ea="T", oa="C", beta="0.1", se="0.02", eaf="0.3", p="5e-7", rsid="rs1", code="10", vid=""):
    return [chrom, str(pos), ea, oa, beta, se, eaf, p, rsid, code, vid]


def write(path: Path, rows, header=SSF) -> Path:
    text = "\n".join("\t".join(r) for r in [header, *rows]) + "\n"
    path.write_bytes(gzip.compress(text.encode()) if path.suffix == ".gz" else text.encode())
    return path


def run(tmp_path, rows=None, header=SSF, name="GCST0001.h.tsv.gz", **changes):
    cfg = {"accession": "GCST0001", "chromosome": "1", "start_bp": 1, "end_bp": 1000}
    if rows is not None:
        cfg["harmonised_file"] = write(tmp_path / name, rows, header).name
    cfg |= changes
    (tmp_path / "cfg.json").write_text(json.dumps({k: v for k, v in cfg.items() if v != "drop"}))
    out = tmp_path / "out"
    code = grf.main(["--input", str(tmp_path / "cfg.json"), "--output", str(out), "--no-cache"])
    if code:
        return code, None, None
    lines = [x.split("\t") for x in (out / "variants.tsv").read_text().splitlines() if not x.startswith("#")]
    return code, [dict(zip(lines[0], x)) for x in lines[1:]], yaml.safe_load((out / "manifest.yaml").read_text())


# ------------------------------------------------------------------ orientation
def test_effect_belongs_to_the_effect_allele(tmp_path):
    _, (row,), man = run(tmp_path, [line()])
    assert (row["variant_id"], row["allele_a"], row["allele_b"], row["beta"], row["eaf"]) == ("1_100_C_T", "C", "T", "0.1", "0.3")
    assert man["effect_allele"] == "allele_b (alt)"


def test_blank_hm_beta_is_not_filled_from_the_authors_column():
    """Older files hold both. The author's beta is for the author's effect allele (C here), so putting it beside the
    harmonised effect allele (T) would report the opposite direction."""
    v = grf._normalise_row({
        "hm_chrom": "1", "hm_pos": "100", "hm_other_allele": "C", "hm_effect_allele": "T", "hm_beta": "",
        "hm_effect_allele_frequency": "", "effect_allele": "C", "other_allele": "T", "beta": "0.5",
        "effect_allele_frequency": "0.9", "p_value": "0.01"})
    assert (v.alt, v.beta, v.effect_allele_frequency) == ("T", None, None)


def test_unharmonised_position_is_not_filled_from_the_authors_build():
    """hm_pos NA means the lift to GRCh38 failed; base_pair_location may be GRCh37."""
    assert grf._normalise_row({
        "hm_chrom": "NA", "hm_pos": "NA", "hm_other_allele": "NA", "hm_effect_allele": "NA", "chromosome": "1",
        "base_pair_location": "100", "effect_allele": "C", "other_allele": "T", "p_value": "0.01"}) is None


def test_variants_the_catalog_could_not_align_are_left_out_and_counted(tmp_path):
    _, rows, man = run(tmp_path, [line(100), line(200, code="15"), line(300, code="16"), line(400, "1", "A", "T", code="5")])
    assert [r["position_bp"] for r in rows] == ["100", "400"]
    assert any("2 variant(s) could not be aligned" in n for n in man["notes"])
    assert any("1 palindromic" in n for n in man["notes"])


# ------------------------------------------------------------------ P-values
@pytest.mark.parametrize("text,neglog,shown", [
    ("4.2e-512", 512 - math.log10(4.2), "4.2e-512"), ("5e-8", 8 - math.log10(5), "5e-08"), ("1", 0.0, "1"), ("1E-310", 310.0, "1e-310")])
def test_small_p_values_survive(tmp_path, text, neglog, shown):
    v = grf._normalise_row(dict(zip(SSF, line(p=text))))
    assert v.neg_log10_p == pytest.approx(neglog)
    assert Decimal(grf.p_text(v)) == pytest.approx(Decimal(shown), rel=Decimal("1e-3"))


def test_strongest_variant_is_found_below_the_float_range(tmp_path):
    _, _, man = run(tmp_path, [line(100, p="1e-320"), line(200, p="3e-450"), line(300, p="1e-330")])
    assert man["smallest_p"]["variant_id"] == "1_200_C_T" and man["smallest_p"]["p"] == "3e-450"


def test_negative_log_p_column(tmp_path):
    header = ["neg_log_10_p_value" if c == "p_value" else c for c in SSF]
    _, (row,), _ = run(tmp_path, [line(p="7.5")], header)
    assert float(row["p"]) == pytest.approx(10 ** -7.5, rel=1e-5)


@pytest.mark.parametrize("bad", ["NA", "#NA", "", "1.7", "-0.1", "inf", "abc"])
def test_unusable_p_is_missing_not_zero(tmp_path, bad):
    _, (row,), man = run(tmp_path, [line(p=bad)])
    assert row["p"] == "" and any("no usable P-value" in n for n in man["notes"])


@given(st.floats(0, 3000))
@settings(max_examples=100, deadline=None)
def test_p_round_trip(nlp):
    v = grf._normalise_row({"chromosome": "1", "base_pair_location": "1", "effect_allele": "A", "other_allele": "G",
                            "neg_log_10_p_value": repr(nlp)})
    assert -float(Decimal(grf.p_text(v)).log10()) == pytest.approx(nlp, abs=1e-3)


# ------------------------------------------------------------------ region and chromosome
def test_region_is_one_based_and_inclusive(tmp_path):
    _, rows, _ = run(tmp_path, [line(p_) for p_ in (99, 100, 200, 201)], start_bp=100, end_bp=200)
    assert [r["position_bp"] for r in rows] == ["100", "200"]


@pytest.mark.parametrize("asked,stored", [("X", "23"), ("23", "X"), ("chr1", "1"), ("1", "chr1")])
def test_chromosome_names(tmp_path, asked, stored):
    _, rows, _ = run(tmp_path, [line(chrom=stored)], chromosome=asked)
    assert len(rows) == 1


def test_tabix_tries_every_name_and_reports_an_absent_chromosome(monkeypatch):
    asked = []
    tbx = MagicMock(header=["\t".join(SSF)])
    def fetch(name, *a):
        asked.append(name)
        raise ValueError("invalid contig")
    tbx.fetch = fetch
    monkeypatch.setattr("pysam.TabixFile", lambda url: tbx)
    session = MagicMock()
    session.head.return_value.status_code = 200
    with pytest.raises(grf.GWASCatalogFetchError, match="chromosome X is not in"):
        grf.GWASCatalogClient(session=session).fetch_region("GCST90475990", "X", 1, 10)
    assert asked == ["X", "23", "chrX", "chr23"]


def test_empty_region_is_not_called_no_association(tmp_path):
    code, rows, man = run(tmp_path, [line(5000)])
    assert (code, rows, man["n_variants"], man["smallest_p"]) == (0, [], 0, None)
    assert "not evidence of no association" in man["notes"][0]


def test_directory_listing_ignores_other_studies(monkeypatch):
    session = MagicMock()
    session.head.return_value.status_code = 404
    session.get.return_value = MagicMock(status_code=200, text='<a href="1-GCST90000010-EFO_1.h.tsv.gz"><a href="1-GCST9000001-EFO_1.h.tsv.gz">')
    assert grf.harmonised_file_url("GCST9000001", session=session).endswith("/1-GCST9000001-EFO_1.h.tsv.gz")
    session.get.return_value.text = '<a href="1-GCST9000001-EFO_1.h.tsv.gz"><a href="1-GCST9000001-EFO_2.h.tsv.gz">'
    with pytest.raises(grf.GWASCatalogFetchError, match="several harmonised files"):
        grf.harmonised_file_url("GCST9000001", session=session)


# ------------------------------------------------------------------ odds ratios
def test_odds_ratio_study_is_not_given_a_beta(tmp_path):
    header = ["odds_ratio" if c == "beta" else c for c in SSF] + ["ci_lower", "ci_upper"]
    _, (row,), man = run(tmp_path, [line(beta="1.2", se="NA") + ["1.1", "1.3"]], header)
    assert (row["beta"], row["se"], row["odds_ratio"], row["ci_lower"], row["ci_upper"]) == ("", "", "1.2", "1.1", "1.3")
    assert man["effect_measure"] == "odds_ratio" and any("ln(OR)" in n for n in man["notes"])


# ------------------------------------------------------------------ errors write nothing
@pytest.mark.parametrize("changes,says", [
    ({"accession": "PCSK9"}, "must look like"), ({"accession": "drop"}, "needs accession"), ({"start_bp": 900, "end_bp": 100}, "not above"),
    ({"start_bp": "1,000"}, "whole numbers"), ({"start_bp": 0}, "at least 1"), ({"end_bp": 90_000_000}, "20 Mb"),
    ({"chromosome": "27"}, "must be 1-22"), ({"window": 5}, "unknown config key"), ({"harmonised_file": "no.tsv"}, "not found"),
])
def test_bad_config(tmp_path, capsys, changes, says):
    assert run(tmp_path, [line()], **changes)[0] == 2
    err = capsys.readouterr().err
    assert says in err and "nothing was written" in err and not (tmp_path / "out").exists()


def test_raw_upload_is_refused(tmp_path, capsys):
    """The author's upload has the same column names but no hm_code; its build and strand are unknown."""
    header = [c for c in SSF if c != "hm_code"]
    row = [x for c, x in zip(SSF, line()) if c != "hm_code"]
    assert run(tmp_path, [row], header)[0] == 2
    assert "not a harmonised file" in capsys.readouterr().err


def test_truncated_file(tmp_path):
    f = write(tmp_path / "x.h.tsv.gz", [line(i, rsid=f"rs{i * 7919}") for i in range(1, 900)])
    f.write_bytes(f.read_bytes()[:len(f.read_bytes()) // 2])
    assert run(tmp_path, harmonised_file="x.h.tsv.gz")[0] == 2


def test_source_unreachable(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(grf, "DEFAULT_CACHE_DIR", tmp_path / "cache")
    assert grf.main(["--demo", "--output", str(tmp_path / "out")]) == 2
    assert "No summary statistics were retrieved" in capsys.readouterr().err
    assert not (tmp_path / "out").exists() and not list((tmp_path / "cache").glob("*.json"))


def test_damaged_cache_entry_is_fetched_again(tmp_path):
    cfg = {"accession": "GCST0001", "chromosome": "1", "start_bp": 1, "end_bp": 1000}
    (tmp_path / grf._cache_key(cfg)).write_text('{"half": ')
    fresh = grf.fetch_region_from_file(write(tmp_path / "f.tsv", [line()]), "GCST0001", "1", 1, 1000)
    client = MagicMock()
    client.fetch_region.return_value = fresh
    for _ in range(2):
        got = grf._fetch_with_cache(client=client, cfg=cfg, cache_dir=tmp_path)
        assert got.variants[0].rsid == "rs1" and got.variants[0].neg_log10_p == pytest.approx(7 - math.log10(5))
    client.fetch_region.assert_called_once()


def test_offline_demo_is_labelled_and_replays(tmp_path):
    out = tmp_path / "out dir"
    r = subprocess.run([sys.executable, str(SKILL_DIR / "gwas_catalog_region_fetch.py"), "--demo", "synthetic_offline", "--output", str(out)],
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "SYNTHETIC DATA" in (out / "report.md").read_text()
    assert yaml.safe_load((out / "manifest.yaml").read_text())["synthetic"] is True
    before = (out / "variants.tsv").read_bytes()
    (out / "variants.tsv").unlink()
    r = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], capture_output=True, text=True, cwd=tmp_path,
                       env={**os.environ, "CLAWBIO_ROOT": str(SKILL_DIR.parent.parent), "PYTHON": sys.executable})
    assert r.returncode == 0, r.stderr
    assert (out / "variants.tsv").read_bytes() == before


def test_remote_index_is_not_saved_in_the_working_folder(tmp_path, monkeypatch):
    """htslib writes the .tbi of a remote file to the working directory and trusts one it finds there."""
    pysam = pytest.importorskip("pysam")
    seen = []

    def refuse(url):
        seen.append(Path.cwd())
        raise OSError("no route")

    monkeypatch.setattr(pysam, "TabixFile", refuse)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(grf.GWASCatalogFetchError):
        grf.GWASCatalogClient()._tabix_fetch_rows("https://example.invalid/x.h.tsv.gz", "1", 1, 2, [])
    assert seen and seen[0] != tmp_path and Path.cwd() == tmp_path
