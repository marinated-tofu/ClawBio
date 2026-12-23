"""Known-answer, property and error-path tests for wgs-prs.

Scores are checked against hand arithmetic over the eight weights in
skills/gwas-prs/data/CLAWBIO-T2D-8_GRCh37.txt: score = sum(copies of the effect allele * weight).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
import wgs_prs as wp  # noqa: E402

# rsid, chrom, GRCh37 position, REF, ALT, effect allele, weight. Effect allele and weight are from the panel file.
PANEL = [("rs7903146", "10", 114758349, "C", "T", "T", 0.31), ("rs1801282", "3", 12393125, "C", "G", "C", 0.14),
         ("rs5219", "11", 17409572, "C", "T", "T", 0.07), ("rs13266634", "8", 118184783, "C", "T", "C", 0.05),
         ("rs10811661", "9", 22134094, "T", "C", "T", 0.17), ("rs4402960", "3", 185511687, "G", "T", "T", 0.11),
         ("rs12255372", "10", 114808902, "G", "T", "T", 0.26), ("rs1111875", "10", 94462882, "C", "T", "C", 0.08)]
HET_EVERYWHERE = {r[0]: "0/1" for r in PANEL}


def vcf(path: Path, calls: dict, *, header: str = "", samples=("S1",), ids: bool = True, extra_het_hom=(6, 4),
        overrides: dict | None = None) -> Path:
    """Panel calls plus 150 filler SNPs with Ti/Tv 2.0 and het/hom 1.5, so ordinary QC passes."""
    rows = []
    for rsid, chrom, pos, ref, alt, *_ in PANEL:
        if rsid not in calls:
            continue
        qual, flt, dp = (overrides or {}).get(rsid, ("50", "PASS", "30"))
        rows.append((chrom, pos, rsid if ids else ".", ref, alt, qual, flt, calls[rsid], dp))
    for i in range(150):
        ref, alt = (("A", "G"), ("C", "T"), ("A", "C"))[i % 3]
        gt = "0/1" if i % 10 < extra_het_hom[0] else "1/1"
        rows.append(("1", (i + 1) * 1000, f"rs9{i:08d}" if ids else ".", ref, alt, "50", "PASS", gt, "30"))
    rows.sort(key=lambda r: (int(r[0]), r[1]))
    lines = ["##fileformat=VCFv4.2", '##FILTER=<ID=LowQual,Description="x">',
             '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
             '##FORMAT=<ID=DP,Number=1,Type=Integer,Description="Depth">']
    lines += header.splitlines() or [f"##contig=<ID={c}>" for c in dict.fromkeys(r[0] for r in rows)]
    lines.append("\t".join(["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO", "FORMAT", *samples]))
    lines += ["\t".join([c, str(p), i, r, a, q, f, ".", "GT:DP", *[f"{g}:{d}"] * len(samples)])
              for c, p, i, r, a, q, f, g, d in rows]
    text = "\n".join(lines) + "\n"
    if path.suffix == ".gz":
        with gzip.open(path, "wt") as fh:
            fh.write(text)
    else:
        path.write_text(text)
    return path


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setattr("clawbio.common.vcf_qc.shutil.which", lambda _: None)

    def _run(source: Path, **kw):
        out = tmp_path / "out"
        cfg = wp.BridgeConfig(output_dir=str(out), panel_id="CLAWBIO-T2D-8", **kw)
        rep = wp.WgsToPrsBridge(cfg).run(input_vcf=source)
        return rep, json.loads((out / "bridge_report.json").read_text()), out
    return _run


def md(out: Path) -> str:
    return (out / "bridge_report.md").read_text()


# ── Scores ────────────────────────────────────────────────────────────────────

def test_one_copy_everywhere_scores_the_sum_of_the_weights(run, tmp_path):
    """0.31+0.14+0.07+0.05+0.17+0.11+0.26+0.08 = 1.19, by hand."""
    rep, data, _ = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE))
    assert rep.succeeded()
    score = data["prs_summary"]["scores"][0]
    assert score["raw_score"] == pytest.approx(1.19)
    assert (score["variants_used"], score["variants_total"]) == (8, 8)


def test_reference_sites_missing_from_a_variants_only_vcf_block_the_percentile(run, tmp_path):
    """A variants-only VCF has no line where the person is homozygous reference (VCF v4.2 specification, GT 0/0 is
    only seen if the caller emits it). At rs10811661 the reference base T is the effect allele, so such a person
    has 2 copies and the true score includes 2 * 0.17 = 0.34 that the sum below leaves out."""
    calls = {k: v for k, v in HET_EVERYWHERE.items() if k != "rs10811661"}
    rep, data, out = run(vcf(tmp_path / "a.vcf", calls))
    score = data["prs_summary"]["scores"][0]
    assert score["raw_score"] == pytest.approx(1.19 - 0.17)
    assert score["percentile"] is None and score["risk_category"] is None
    assert "reference" in score["withheld_reason"]
    computed = json.loads((out / "prs_output" / "prs_results.json").read_text())[0]["percentile"]
    assert "withheld" in md(out) and f"{computed}" not in md(out)


def test_a_small_gap_is_a_caveat_and_recorded_reference_calls_count(run, tmp_path):
    """0/0 at rs4402960 (effect allele T) adds 0 and counts as read. The one missing weight is 0.07 of 1.19 = 5.9%,
    under the 10% limit that prs-abstain also uses."""
    calls = {k: v for k, v in HET_EVERYWHERE.items() if k != "rs5219"} | {"rs4402960": "0/0"}
    _, data, _ = run(vcf(tmp_path / "a.vcf", calls))
    score = data["prs_summary"]["scores"][0]
    assert score["raw_score"] == pytest.approx(1.19 - 0.07 - 0.11)
    assert score["percentile"] is not None


def test_vcf_without_rsids_is_a_failure_with_the_cause(run, tmp_path):
    """HaplotypeCaller writes '.' in ID unless it is given dbSNP, and gwas-prs matches on rsID only."""
    rep, data, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, ids=False))
    assert not rep.succeeded()
    stage = next(s for s in data["stages"] if s["name"] == "prs_scoring")
    assert stage["status"] == "failed" and "rsID" in stage["error"]
    assert "rsID" in md(out)


# ── Filters ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("bad", [("5", "PASS", "30"), ("50", "LowQual", "30"), ("50", "PASS", "3")])
def test_documented_filters_apply_without_bcftools(run, tmp_path, bad):
    """SKILL.md: QUAL >= 30, DP >= 10, PASS only. rs7903146 fails one of them, so its 0.31 must not be summed."""
    _, data, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, overrides={"rs7903146": bad}))
    assert data["prs_summary"]["scores"][0]["raw_score"] == pytest.approx(1.19 - 0.31)
    assert data["qc_metrics"]["metrics"]["filtered_out"] == 1


def test_values_exactly_at_the_limits_are_kept(run, tmp_path):
    """QUAL >= 30 and DP >= 10 include 30 and 10."""
    _, data, _ = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, overrides={"rs7903146": ("30", "PASS", "10")}))
    assert data["prs_summary"]["scores"][0]["raw_score"] == pytest.approx(1.19)
    assert data["qc_metrics"]["metrics"]["filtered_out"] == 0


def test_missing_rate_counts_the_calls_before_filtering(run, tmp_path):
    """One no-call in 158 records: 1/158 = 0.00633 (SKILL.md: the raw input is counted)."""
    _, data, _ = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE | {"rs5219": "./."},
                         overrides={"rs5219": ("5", "LowQual", "1")}))
    assert data["qc_metrics"]["metrics"]["missing_genotype_rate"] == pytest.approx(1 / 158)


# ── Wrong person, wrong build, wrong label ────────────────────────────────────

def test_a_score_that_gwas_prs_skips_is_a_failure(run, tmp_path, monkeypatch):
    """gwas-prs prints "variants exceeds --max-variants" and exits 0 without a results file.

    PGS000018 has 1,745,179 variants (PGS Catalog; Inouye 2018), above the default of 50,000, so this
    is what the documented example command did. It used to end as "success" with no score.
    """
    fake = tmp_path / "gwas_prs.py"
    fake.write_text("import sys, pathlib\npathlib.Path(__file__).with_name('args.txt').write_text(' '.join(sys.argv))\nsys.exit(0)\n")
    monkeypatch.setattr(wp.WgsToPrsBridge, "_find_gwas_prs_script", lambda self: fake)
    rep, data, _ = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE), pgs_ids=["PGS000018"])
    assert not rep.succeeded()
    assert "--max-variants" in next(s["error"] for s in data["stages"] if s["name"] == "prs_scoring")
    assert "--max-variants 50000" in (tmp_path / "args.txt").read_text()


def test_multi_sample_vcf_is_refused(run, tmp_path):
    """The first column would be scored and labelled with whatever --sample-id says."""
    rep, data, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, samples=("MOTHER", "CHILD")), sample_id="CHILD")
    assert not rep.succeeded()
    assert not (out / "prs_output").exists()
    assert "2 samples" in json.dumps(data["stages"])


def test_sample_name_that_differs_from_the_vcf_is_flagged(run, tmp_path):
    _, _, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, samples=("PT-002",)), sample_id="PT-001")
    assert "PT-002" in md(out) and "PT-001" in md(out) and "does not match" in md(out)


@pytest.mark.parametrize("length,build", [(249250621, "GRCh37"), (248956422, "GRCh38")])
def test_build_is_read_from_the_chromosome_1_length(run, tmp_path, length, build):
    """Chromosome 1 is 249,250,621 bases in GRCh37 and 248,956,422 in GRCh38 (Genome Reference Consortium)."""
    header = f"##contig=<ID=1,length={length}>\n" + "\n".join(f"##contig=<ID={c}>" for c in (3, 8, 9, 10, 11))
    _, data, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE, header=header))
    assert data["input_vcf"]["build"] == build
    assert f"**Genome build of the VCF:** {build}" in md(out)


def test_undeclared_build_is_reported_as_unknown(run, tmp_path):
    _, data, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE))
    assert data["input_vcf"]["build"] is None and "not stated" in md(out)


def test_illustrative_panel_is_labelled_in_the_bridge_report(run, tmp_path):
    """The panel file's header: '#weights=approximate; NOT the published betas'."""
    _, _, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE))
    assert "illustrative" in md(out).split("## Polygenic Risk Scores")[1].lower()


# ── Command line and files ────────────────────────────────────────────────────

def cli(*args):
    return subprocess.run([sys.executable, str(SKILL / "wgs_prs.py"), *map(str, args)], capture_output=True, text=True)


def test_demo_report_says_it_is_synthetic(tmp_path):
    r = cli("--demo", "--output", tmp_path / "d")
    assert r.returncode == 0, r.stderr
    assert "SYNTHETIC" in md(tmp_path / "d")


@pytest.mark.parametrize("source", ["--input-vcf", "--fastq-r1"])
def test_no_score_named_is_refused_before_any_work(tmp_path, source):
    """gwas-prs needs a score, trait or panel; finding out after hours of variant calling is no use."""
    f = vcf(tmp_path / "a.vcf", HET_EVERYWHERE)
    r = cli(source, f, "--output-dir", tmp_path / "o")
    assert r.returncode == 2 and "--trait" in r.stderr
    assert not (tmp_path / "o").exists()


def test_missing_input_file_is_named(tmp_path):
    r = cli("--input-vcf", tmp_path / "gone.vcf", "--panel-id", "CLAWBIO-T2D-8", "--output-dir", tmp_path / "o")
    assert r.returncode == 2 and "gone.vcf" in r.stderr and "Traceback" not in r.stderr


def test_dry_run_works_without_nextflow_and_claims_no_result(tmp_path):
    """The point of a dry run is to preview the commands before installing anything."""
    for name in ("R1.fastq.gz", "R2.fastq.gz"):
        (tmp_path / name).write_bytes(b"")
    r = cli("--fastq-r1", tmp_path / "R1.fastq.gz", "--fastq-r2", tmp_path / "R2.fastq.gz", "--dry-run",
            "--output-dir", tmp_path / "o")
    assert r.returncode == 0, r.stderr
    assert "DRY RUN" in md(tmp_path / "o")
    status = {s["name"]: s["status"] for s in json.loads((tmp_path / "o" / "bridge_report.json").read_text())["stages"]}
    assert status["vcf_qc"] == status["prs_scoring"] == "skipped"
    assert "nf-core/sarek" in r.stderr + r.stdout


def test_gzipped_vcf_gives_the_same_score(run, tmp_path):
    _, data, _ = run(vcf(tmp_path / "a.vcf.gz", HET_EVERYWHERE))
    assert data["prs_summary"]["scores"][0]["raw_score"] == pytest.approx(1.19)


def test_checksums_match(run, tmp_path):
    _, _, out = run(vcf(tmp_path / "a.vcf", HET_EVERYWHERE))
    lines = (out / "reproducibility" / "checksums.sha256").read_text().split("\n")
    assert any("bridge_report.md" in x for x in lines)
    for line in filter(None, lines):
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest


# ── Property ──────────────────────────────────────────────────────────────────

@settings(deadline=None, max_examples=60)
@given(rows=st.lists(st.tuples(st.sampled_from(["10", "29.9", "30", "99", "."]), st.sampled_from(["PASS", ".", "LowQual"]),
                               st.sampled_from(["9", "10", "40", "."])), max_size=12))
def test_filter_keeps_exactly_the_records_that_meet_the_rule(rows, tmp_path_factory):
    """Rule from SKILL.md; an unreported QUAL or DP is not evidence of failure, as in bcftools."""
    d = tmp_path_factory.mktemp("f")
    body = "".join(f"1\t{i + 1}\trs{i}\tA\tG\t{q}\t{f}\t.\tGT:DP\t0/1:{dp}\n" for i, (q, f, dp) in enumerate(rows))
    (d / "i.vcf").write_text("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n" + body)
    dropped = wp.python_hard_filter(d / "i.vcf", d / "o.vcf", min_qual=30, min_depth=10)
    kept = {x.split("\t")[2] for x in (d / "o.vcf").read_text().splitlines() if not x.startswith("#")}
    want = {f"rs{i}" for i, (q, f, dp) in enumerate(rows)
            if (q == "." or float(q) >= 30) and f in ("PASS", ".") and (dp == "." or int(dp) >= 10)}
    assert kept == want and dropped == len(rows) - len(want)


# ── With real bcftools (pysam bundles it) ─────────────────────────────────────

SHIM = """#!{python}
import sys, pysam.bcftools as b
args = sys.argv[1:]
out = getattr(b, args[0])(*args[1:], catch_stdout="-o" not in args)
if out:
    sys.stdout.write(out if isinstance(out, str) else out.decode())
"""


@pytest.mark.parametrize("gt,want,bases", [("1/2", 1.19, "AT"), ("0/1", 1.19 - 0.31, "AC")])
def test_multiallelic_genotype_survives_the_bcftools_path(tmp_path, monkeypatch, gt, want, bases):
    """rs7903146 with ALT 'A,T' and GT 1/2 is A/T: one copy of T, so it still adds 0.31, and with GT 0/1 (C/A) it
    adds none. Splitting such a line gives two records with one rsID; gwas-prs keeps the last and reads C/T for both."""
    pytest.importorskip("pysam")
    source = vcf(tmp_path / "a.vcf", HET_EVERYWHERE | {"rs7903146": gt})
    source.write_text(source.read_text().replace("rs7903146\tC\tT", "rs7903146\tC\tA,T"))
    shim = tmp_path / "bcftools"
    shim.write_text(SHIM.format(python=sys.executable))
    shim.chmod(0o755)
    monkeypatch.setattr("clawbio.common.vcf_qc.shutil.which", lambda _: str(shim))
    out = tmp_path / "out"
    rep = wp.WgsToPrsBridge(wp.BridgeConfig(output_dir=str(out), panel_id="CLAWBIO-T2D-8")).run(input_vcf=source)
    assert rep.succeeded(), [s.error for s in rep.stages]
    variants = (out / "prs_output" / "prs_variants.csv").read_text()
    genotype = next(x for x in variants.splitlines() if "rs7903146" in x).split(",")[3]
    assert "".join(sorted(genotype)) == bases
    assert rep.prs_summary["scores"][0]["raw_score"] == pytest.approx(want)
