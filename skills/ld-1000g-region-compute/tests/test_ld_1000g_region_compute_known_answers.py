"""Known-answer, property and failure tests for the LD CLI.

Where the expected values come from:
- PLINK_R2: output of PLINK v1.9.0 (`--r2 --ld-snp`) on examples/synthetic/region.vcf.gz, EUR samples, recorded 2026-12-23.
  A test repeats the comparison live when a plink 1.9 binary is present.
- r2 and D' of hand-made haplotype tables: worked out in the test from D = p(AB) - p(A)p(B) (Lewontin 1964).
- Panel identity (EMBL-EBI calls on GRCh38, low coverage, biallelic SNV and indel): Lowy-Gallego et al. 2019,
  doi:10.12688/wellcomeopenres.15126.2.
"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
import ld_1000g_region_compute as ld  # noqa: E402
import ondemand_client as oc  # noqa: E402
from vcf_ld import _dprime, _r2, ld_with_lead, parse_variant  # noqa: E402

SYN = SKILL_DIR / "examples" / "synthetic"
PLINK_R2 = {
    "1_49980000_G_A": 0.883791, "1_49995000_C_T": 1.0, "1_50001000_T_C": 0.467742,
    "1_50004000_A_ATTTTTTTTTTTTTTTTTTTTTTTTTTTTTTG": 0.778143, "1_50009000_A_G": 0.0232987, "1_50015000_T_A": 0.00290718,
}
PLINK = os.environ.get("PLINK_BIN") or shutil.which("plink")


def config(tmp_path, **changes) -> Path:
    cfg = {"lead": "1_50000000_G_T", "partners": None, "chromosome": "1", "window_bp": 100_000, "super_pop": "EUR",
           "region_vcf": str(SYN / "region.vcf.gz"), "panel_tsv": str(SYN / "panel.tsv")} | changes
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps({k: v for k, v in cfg.items() if v != "drop"}))
    return path


def run(tmp_path, **changes):
    out = tmp_path / "out"
    code = ld.main(["--input", str(config(tmp_path, **changes)), "--output", str(out)])
    if code:
        return code, None, None
    lines = [x.split("\t") for x in (out / "ld_pairs.tsv").read_text().splitlines() if not x.startswith("#")]
    return code, [dict(zip(lines[0], x)) for x in lines[1:]], yaml.safe_load((out / "manifest.yaml").read_text())


# ------------------------------------------------------------------ numbers
def test_r2_matches_plink(tmp_path):
    code, rows, man = run(tmp_path)
    assert code == 0
    assert {r["partner_variant_id"]: float(r["r2"]) for r in rows} == pytest.approx(PLINK_R2, abs=2e-6)
    assert man["n_samples"] == 100 and man["engine"] == "built-in"


@pytest.mark.skipif(not PLINK, reason="plink 1.9 not installed")
def test_plink_client_and_built_in_agree_live(tmp_path, monkeypatch):
    """Runs the real program, including the indel whose name is longer than plink's 23-letter default."""
    monkeypatch.setattr(oc, "_fetch_region_vcf", lambda *a: SYN / "region.vcf.gz")
    monkeypatch.setattr(oc, "_resolve_super_pop_samples", lambda *a: ld._panel_samples(SYN / "panel.tsv", "EUR"))
    client = oc.OnDemand1000GLDClient("EUR", PLINK, tmp_path)
    r = client.r2_with_lead("chr1_50000000_G_T", [*PLINK_R2, "1_50012000_C_G"], "chr1", 100_000)
    assert {p.partner_variant_id: p.r2 for p in r.pairs} == pytest.approx(PLINK_R2, rel=1e-4)
    assert any("1_50012000_C_G" in n for n in r.notes), "a variant that does not vary in EUR must be reported"


def test_r2_and_dprime_by_hand():
    """Haplotypes AB 4, Ab 1, aB 0, ab 5: p(A)=.5, p(B)=.4, D=.2; r2=.04/.06=2/3; Dmax=min(.3,.2)=.2, so D'=1."""
    a = np.array([1.0] * 5 + [0] * 5)
    b = np.array([1.0] * 4 + [0] * 6)
    assert _r2(a, b) == pytest.approx(2 / 3)
    assert _dprime(a, b) == pytest.approx(1.0)


def test_negative_d_uses_the_other_maximum():
    """AB 1, Ab 4, aB 3, ab 2: D = .1 - .5*.4 = -.1; Dmax = min(.5*.4, .5*.6) = .2, so |D'| = .5."""
    a = np.array([1.0] * 5 + [0] * 5)
    b = np.array([1.0] + [0] * 4 + [1] * 3 + [0] * 2)
    assert _dprime(a, b) == pytest.approx(0.5)


@given(st.lists(st.tuples(st.integers(0, 2), st.integers(0, 2)), min_size=3, max_size=60))
@settings(max_examples=150, deadline=None)
def test_r2_properties(pairs):
    a, b = (np.array(x, float) for x in zip(*pairs))
    r = _r2(a, b)
    assert (r is None) == (len(set(a)) == 1 or len(set(b)) == 1)
    if r is not None:
        assert 0 <= r <= 1
        assert r == pytest.approx(_r2(b, a))
        assert r == pytest.approx(_r2(2 - a, b), abs=1e-9), "counting the other allele must not change r2"
        assert r == pytest.approx(np.corrcoef(a, b)[0, 1] ** 2, abs=1e-9)


def small_vcf(tmp_path, rows, samples=("A", "B", "C", "D")) -> Path:
    path = tmp_path / "s.vcf"
    path.write_text("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples) + "\n"
                    + "".join("\t".join(r) + "\n" for r in rows))
    return path


def test_missing_and_unphased_genotypes(tmp_path):
    """r2 over the samples typed at both sites, by numpy: lead 0 1 2 (D missing) against 0 1 1. No D' without phase."""
    f = small_vcf(tmp_path, [("1", "10", ".", "A", "G", ".", ".", ".", "GT", "0/0", "0/1", "1/1", "./."),
                             ("1", "20", ".", "C", "T", ".", ".", ".", "GT:DP", "0/0:9", "0/1:9", "0/1:9", "1/1:9")])
    res = ld_with_lead(f, list("ABCD"), parse_variant("1_10_A_G"), None, 1, 100)
    (p,) = res["pairs"]
    assert p["r2"] == pytest.approx(np.corrcoef([0, 1, 2], [0, 1, 1])[0, 1] ** 2)
    assert p["dprime"] is None


def test_multiallelic_row_is_split_by_allele(tmp_path):
    f = small_vcf(tmp_path, [("1", "10", ".", "A", "G", ".", ".", ".", "GT", "0|0", "0|1", "1|1", "0|1"),
                             ("1", "20", ".", "C", "T,G", ".", ".", ".", "GT", "0|2", "0|1", "1|1", "0|1")])
    res = ld_with_lead(f, list("ABCD"), parse_variant("1_10_A_G"), None, 1, 100)
    assert {p["partner_variant_id"]: round(p["r2"], 6) for p in res["pairs"]}["1_20_C_T"] == 1.0
    assert len(res["pairs"]) == 2


def test_haploid_genotypes_are_refused(tmp_path):
    f = small_vcf(tmp_path, [("1", "10", ".", "A", "G", ".", ".", ".", "GT", "0", "0|1", "1|1", "0|1")])
    with pytest.raises(ValueError, match="haploid"):
        ld_with_lead(f, list("ABCD"), parse_variant("1_10_A_G"), None, 1, 100)


# ------------------------------------------------------------------ what is missing is said
def test_every_missing_partner_has_a_reason(tmp_path):
    asked = ["1_49995000_C_T", "1_50012000_C_G", "1_50018000_A_C", "1_59000000_A_C", "2_50001000_T_C"]
    _, rows, man = run(tmp_path, partners=asked)
    assert [r["partner_variant_id"] for r in rows] == ["1_49995000_C_T"]
    assert {m["partner_variant_id"]: m["reason"] for m in man["missing_partners"]} == {
        "1_50012000_C_G": "does not vary in this population", "1_50018000_A_C": "not in the panel",
        "1_59000000_A_C": "outside the window", "2_50001000_T_C": "outside the window"}
    assert (man["n_partners_requested"], man["n_partners_returned"]) == (5, 1)


@pytest.mark.parametrize("changes,status,says", [
    ({"super_pop": "EAS"}, "monomorphic", "not r² = 0"),
    ({"lead": "1_50000001_G_T"}, "not_in_panel", "GRCh38"),
])
def test_lead_without_ld(tmp_path, changes, status, says):
    code, rows, man = run(tmp_path, **changes)
    assert (code, rows, man["lead_status"]) == (0, [], status)
    assert any(says in n for n in man["notes"])


def test_rare_partner_is_kept_and_flagged(tmp_path):
    _, rows, man = run(tmp_path)
    assert float({r["partner_variant_id"]: r["maf"] for r in rows}["1_50015000_T_A"]) == pytest.approx(1 / 200)
    assert any("MAF below 0.01" in n for n in man["notes"])


def test_default_population_is_stated(tmp_path):
    _, _, man = run(tmp_path, super_pop="drop")
    assert man["super_pop"] == "EUR" and any("not given" in n for n in man["notes"])


def test_partner_ids_come_back_as_asked(tmp_path):
    """Allele order and the chr prefix do not matter for r2; the caller's allele order is kept."""
    _, rows, _ = run(tmp_path, lead="chr1:50000000:G:T", partners=["chr1:49980000:A:G", "1_49980000_G_A"], super_pop="eur")
    assert [r["partner_variant_id"] for r in rows] == ["1_49980000_A_G"]


# ------------------------------------------------------------------ errors write nothing
@pytest.mark.parametrize("changes,says", [
    ({"lead": "rs12740374"}, "rsIDs are not looked up"), ({"lead": "drop"}, "needs 'lead'"), ({"lead": "1_5_A_A"}, "same allele"),
    ({"partners": "1_49995000_C_T"}, "must be a list"), ({"partners": []}, "no variant other than the lead"),
    ({"chromosome": "2"}, "chromosome 1"), ({"lead": "X_5_A_G", "chromosome": "X"}, "only autosomes"),
    ({"super_pop": "GBR"}, "must be one of"), ({"window_bp": -5}, "window_bp"), ({"window_bp": "1 Mb"}, "whole number"),
    ({"region_vcf": "nope.vcf"}, "not found"), ({"panel_tsv": "drop"}, "give both"), ({"window": 5}, "unknown config key"),
    ({"super_pop": "SAS"}, "no SAS sample"),
])
def test_bad_config(tmp_path, capsys, changes, says):
    assert run(tmp_path, **changes)[0] == 2
    assert says in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_source_unreachable(tmp_path, capsys, monkeypatch):
    def down(*a, **k):
        raise oc.requests.ConnectionError("no route")
    monkeypatch.setattr(oc.requests, "get", down)
    monkeypatch.setattr(oc, "DEFAULT_CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(ld, "DEFAULT_LD_RESULT_CACHE_DIR", tmp_path / "ldcache")
    assert ld.main(["--demo", "--output", str(tmp_path / "out")]) == 2
    err = capsys.readouterr().err
    assert "could not download" in err and "No LD was computed" in err
    assert not (tmp_path / "out").exists()
    assert not list((tmp_path / "cache").glob("*"))


def test_truncated_file_is_an_error(tmp_path):
    broken = tmp_path / "broken.vcf.gz"
    whole = (SYN / "region.vcf.gz").read_bytes()
    broken.write_bytes(whole[:len(whole) // 2])
    assert run(tmp_path, region_vcf=str(broken))[0] == 2


# ------------------------------------------------------------------ cache, demo, replay
def test_result_cache_depends_on_population(tmp_path, monkeypatch):
    calls = []
    def fetch(*a):
        calls.append(a)
        return SYN / "region.vcf.gz"
    monkeypatch.setattr(oc, "_fetch_region_vcf", fetch)
    monkeypatch.setattr(oc, "_resolve_super_pop_samples", lambda pop, _c: ld._panel_samples(SYN / "panel.tsv", pop))
    monkeypatch.setattr(ld, "DEFAULT_LD_RESULT_CACHE_DIR", tmp_path / "ldcache")
    net = {"region_vcf": "drop", "panel_tsv": "drop"}
    first = run(tmp_path, **net)
    again = run(tmp_path, **net)
    other = run(tmp_path, super_pop="EAS", **net)
    assert len(calls) == 2
    assert first[1] == again[1] and again[2]["cache_hit"] and not first[2]["cache_hit"]
    assert other[2]["lead_status"] == "monomorphic"


def test_offline_demo_is_labelled_synthetic_and_replays(tmp_path):
    out = tmp_path / "out dir"
    script = [sys.executable, str(SKILL_DIR / "ld_1000g_region_compute.py")]
    r = subprocess.run([*script, "--demo", "synthetic_offline", "--output", str(out)], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "SYNTHETIC DATA" in (out / "report.md").read_text()
    before = (out / "ld_pairs.tsv").read_bytes()
    (out / "ld_pairs.tsv").unlink()
    r = subprocess.run(["bash", str(out / "reproducibility" / "commands.sh")], capture_output=True, text=True, cwd=tmp_path,
                       env={**os.environ, "CLAWBIO_ROOT": str(SKILL_DIR.parent.parent), "PYTHON": sys.executable})
    assert r.returncode == 0, r.stderr
    assert (out / "ld_pairs.tsv").read_bytes() == before


def test_panel_is_not_described_as_nygc_or_v5b():
    text = (SKILL_DIR / "SKILL.md").read_text()
    assert "v5b" not in oc.PANEL_ID_DEFAULT and "imputed" not in text
    header = gzip.open(SYN / "region.vcf.gz", "rt").read(200)
    assert "synthetic" in header


def test_remote_index_is_not_saved_in_the_working_folder(tmp_path, monkeypatch):
    """htslib writes the .tbi of a remote file to the working directory and trusts one it finds there."""
    pysam = pytest.importorskip("pysam")
    seen = []

    def refuse(url):
        seen.append(Path.cwd())
        raise OSError("no route")

    monkeypatch.setattr(pysam, "VariantFile", refuse)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(oc.OnDemandLDError):
        oc._fetch_region_vcf("1", 1, 2, tmp_path / "cache")
    assert seen and seen[0] != tmp_path and Path.cwd() == tmp_path
