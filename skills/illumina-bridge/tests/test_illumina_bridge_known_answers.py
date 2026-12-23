"""Known-answer and property tests for illumina-bridge.

Expected values come from outside this code:

* The VCF v4.2/v4.3 specification, section 1.4.1 (the `#CHROM` header line): the ninth
  column is `FORMAT` and "all additional columns are sample IDs", in the order their
  genotype columns appear. A bundle's VCF therefore states which samples it holds, and
  that statement can be checked against the SampleSheet.
  `https://samtools.github.io/hts-specs/VCFv4.3.pdf`
* Illumina's BCL Convert sample sheet documentation: `Sample_ID` is the sample identifier
  in the `[BCLConvert_Data]` / `[Data]` section.
  `https://support-docs.illumina.com/SW/BCL_Convert/Content/SW/BCLConvert/SampleSheets_swBCL.htm`
* AGENTS.md: "Output" (a `version` read from SKILL.md, not a literal) and
  "Reproducibility" (`write_portable_commands_sh`, `write_environment_yml`,
  `write_checksums`, written last so the checksums cover every output, labelled relative
  to the output directory).
* SKILL.md's own documented contract for the ICA paths and the output structure.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "illumina_bridge.py"
DEMO_BUNDLE = SKILL_DIR / "demo_bundle"

sys.path.insert(0, str(SKILL_DIR))
import illumina_bundle  # noqa: E402


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, timeout=180, cwd=str(SKILL_DIR))


def make_bundle(root: Path, sheet_ids: list[str], vcf_ids: list[str]) -> Path:
    """A minimal DRAGEN-style bundle: SampleSheet, single-sample-column VCF, QC JSON."""
    root.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(
        f"{sid},{sid} name,Proj,1,ACGTACGT,TGCATGCA" for sid in sheet_ids
    )
    (root / "SampleSheet.csv").write_text(
        "[Header]\nFileFormatVersion,2\n\n[BCLConvert_Data]\n"
        "Sample_ID,Sample_Name,Sample_Project,Lane,index,index2\n" + rows + "\n"
    )
    cols = "\t".join(vcf_ids)
    gts = "\t".join("0/1" for _ in vcf_ids)
    (root / "demo.vcf").write_text(
        "##fileformat=VCFv4.2\n##source=DRAGEN_test\n"
        '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
        f"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{cols}\n"
        f"1\t10177\trs367896724\tA\tAC\t100\tPASS\t.\tGT\t{gts}\n"
    )
    (root / "qc_metrics.json").write_text(json.dumps(
        {"run_id": "test-run-001", "instrument": "NovaSeq X Plus",
         "yield_gb": 18.4, "percent_q30": 92.7}))
    return root


def run_bundle(tmp_path: Path, sheet_ids: list[str], vcf_ids: list[str]) -> dict:
    bundle = make_bundle(tmp_path / "bundle", sheet_ids, vcf_ids)
    out = tmp_path / "out"
    proc = run_cli(["--input", str(bundle), "--output", str(out)])
    assert proc.returncode == 0, proc.stderr
    return {"result": json.loads((out / "result.json").read_text()),
            "report": (out / "report.md").read_text(),
            "dir": out, "stdout": proc.stdout}


# --------------------------------------------------------------------------
# The VCF says which samples it holds (VCF spec 1.4.1)
# --------------------------------------------------------------------------

class TestVcfSampleColumns:
    def test_sample_columns_are_read_from_the_chrom_line(self):
        """VCF v4.3 section 1.4.1: columns after FORMAT are the sample IDs, in order."""
        assert illumina_bundle.read_vcf_sample_ids(DEMO_BUNDLE / "demo.vcf") == [
            "DEMO_SAMPLE_01", "DEMO_SAMPLE_02"]

    def test_sites_only_vcf_has_no_samples(self, tmp_path):
        """A VCF may stop at INFO (a sites-only file): no FORMAT, no sample columns."""
        p = tmp_path / "sites.vcf"
        p.write_text("##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
                     "1\t10177\t.\tA\tAC\t100\tPASS\t.\n")
        assert illumina_bundle.read_vcf_sample_ids(p) == []

    @settings(max_examples=40, deadline=None)
    @given(ids=st.lists(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789",
                                min_size=1, max_size=8), min_size=0, max_size=6))
    def test_round_trip_any_sample_list(self, tmp_path_factory, ids):
        p = tmp_path_factory.mktemp("vcf") / "x.vcf"
        tail = ("\tFORMAT\t" + "\t".join(ids)) if ids else ""
        p.write_text("##fileformat=VCFv4.2\n"
                     "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO" + tail + "\n")
        assert illumina_bundle.read_vcf_sample_ids(p) == ids


# --------------------------------------------------------------------------
# A VCF that does not match the SampleSheet must be reported
# --------------------------------------------------------------------------

class TestVcfSampleSheetAgreement:
    def test_matching_bundle_is_reported_as_matching(self, tmp_path):
        got = run_bundle(tmp_path, ["S1", "S2"], ["S1", "S2"])
        check = got["result"]["data"]["vcf_samples"]
        assert check["ids"] == ["S1", "S2"]
        assert check["status"] == "match"
        assert check["in_vcf_only"] == []
        assert check["in_sheet_only"] == []
        assert got["result"]["summary"]["vcf_sample_status"] == "match"

    def test_sample_swap_is_flagged(self, tmp_path):
        """The SampleSheet names S1 and S2; the VCF holds S1 and S3. The bundle's VCF is
        not the one the sheet describes - a swapped or mis-copied export. The import must
        say so instead of reporting a clean two-sample import and pointing downstream
        skills at that VCF."""
        got = run_bundle(tmp_path, ["S1", "S2"], ["S1", "S3"])
        check = got["result"]["data"]["vcf_samples"]
        assert check["status"] == "mismatch"
        assert check["in_vcf_only"] == ["S3"]
        assert check["in_sheet_only"] == ["S2"]
        assert got["result"]["summary"]["vcf_sample_status"] == "mismatch"
        assert "S3" in got["report"]
        assert re.search(r"mismatch|does not match|do not match", got["report"], re.I)

    def test_disjoint_sets_are_flagged(self, tmp_path):
        got = run_bundle(tmp_path, ["S1"], ["OTHER_RUN_01"])
        assert got["result"]["data"]["vcf_samples"]["status"] == "mismatch"

    def test_sites_only_vcf_is_not_called_a_mismatch(self, tmp_path):
        """No sample columns is not a disagreement: there is nothing to compare."""
        bundle = make_bundle(tmp_path / "bundle", ["S1"], ["S1"])
        (bundle / "demo.vcf").write_text(
            "##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
            "1\t10177\t.\tA\tAC\t100\tPASS\t.\n")
        out = tmp_path / "out"
        proc = run_cli(["--input", str(bundle), "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        result = json.loads((out / "result.json").read_text())
        assert result["data"]["vcf_samples"]["status"] == "no_samples_in_vcf"
        assert result["summary"]["vcf_sample_status"] == "no_samples_in_vcf"

    def test_demo_bundle_matches(self, tmp_path):
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        result = json.loads((out / "result.json").read_text())
        assert result["data"]["vcf_samples"]["ids"] == ["DEMO_SAMPLE_01", "DEMO_SAMPLE_02"]
        assert result["summary"]["vcf_sample_status"] == "match"


# --------------------------------------------------------------------------
# Version and reproducibility contract (AGENTS.md)
# --------------------------------------------------------------------------

class TestVersionAndReproducibility:
    def test_version_comes_from_skill_md(self, tmp_path):
        manifest = re.search(r"version:\s*[\"']?([0-9.]+)", (SKILL_DIR / "SKILL.md").read_text())
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        assert json.loads((out / "result.json").read_text())["version"] == manifest[1]
        assert f"**Version**: {manifest[1]}" in (out / "report.md").read_text()

    def test_checksums_cover_the_outputs_not_the_inputs(self, tmp_path):
        """AGENTS.md: the bundle is written last and its checksums cover every output,
        labelled relative to the output directory so
        `cd <output_dir> && sha256sum -c reproducibility/checksums.sha256` passes."""
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        listed = {line.split(None, 1)[1].strip()
                  for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines()
                  if line.strip()}
        assert "report.md" in listed
        assert "result.json" in listed
        assert "tables/sample_manifest.csv" in listed
        verify = subprocess.run(["sha256sum", "-c", "reproducibility/checksums.sha256"],
                                cwd=out, capture_output=True, text=True)
        assert verify.returncode == 0, verify.stdout + verify.stderr

    def test_commands_sh_is_portable(self, tmp_path):
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        script = (out / "reproducibility" / "commands.sh").read_text()
        assert "CLAWBIO_ROOT" in script
        assert "$OUTPUT_DIR" in script
        assert str(out) not in script

    def test_environment_yml_is_a_conda_environment(self, tmp_path):
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        env = (out / "reproducibility" / "environment.yml").read_text()
        assert "dependencies:" in env
        assert str(SKILL_DIR) not in env   # no checkout path in a shared bundle


# --------------------------------------------------------------------------
# ICA: metadata-only, and never a silent success
# --------------------------------------------------------------------------

class TestIcaBoundaries:
    def test_ica_without_a_key_sends_no_request_and_says_so(self, tmp_path, monkeypatch):
        """SKILL.md "ICA Error Handling": with no API key, no HTTP request is sent and the
        local import still completes."""
        monkeypatch.delenv("ILLUMINA_ICA_API_KEY", raising=False)
        bundle = make_bundle(tmp_path / "bundle", ["S1"], ["S1"])
        out = tmp_path / "out"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--input", str(bundle), "--output", str(out),
             "--metadata-provider", "ica", "--ica-project-id", "p", "--ica-run-id", "a"],
            capture_output=True, text=True, timeout=180, cwd=str(SKILL_DIR),
            env={k: v for k, v in __import__("os").environ.items()
                 if k != "ILLUMINA_ICA_API_KEY"},
        )
        assert proc.returncode == 0, proc.stderr
        result = json.loads((out / "result.json").read_text())
        status = result["summary"]["metadata_status"]
        assert status in {"skipped", "warning"}
        assert result["data"]["metadata_enrichment"]["samples"] == []
        assert result["data"]["metadata_enrichment"]["merge"]["samples_enriched"] == 0

    def test_ica_never_claims_sample_enrichment(self, tmp_path):
        """SKILL.md "No sample matching": a v3 project/analysis lookup carries no sample
        records, so the manifest's ICA columns stay empty."""
        out = tmp_path / "out"
        proc = run_cli(["--demo", "--output", str(out), "--metadata-provider", "ica",
                        "--ica-project-id", "demo-project", "--ica-run-id", "demo-analysis"])
        assert proc.returncode == 0, proc.stderr
        rows = (out / "tables" / "sample_manifest.csv").read_text().splitlines()
        header = rows[0].split(",")
        for row in rows[1:]:
            cells = dict(zip(header, row.split(",")))
            assert cells["ica_sample_id"] == ""
            assert cells["ica_analysis_status"] == ""
