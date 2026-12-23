#!/usr/bin/env python3
"""
wgs_prs.py: WGS-PRS Skill: End-to-end WGS to Polygenic Risk Scores
ClawBio WGS-PRS Skill v0.3.0
Author: David de Lorenzo
License: MIT

Wires together:
  1. nf-core/sarek  (FASTQ → aligned BAM → genotyped VCF)
  2. vcf_qc         (normalisation → hard filtering → QC metrics)
  3. ClawBio gwas-prs (VCF → polygenic risk scores)
  4. Aggregated report (Markdown + JSON)

The canonical entry-point is the `WgsToPrsBridge` class or the CLI.

Usage:
    # Python API
    from skills.wgs_prs.wgs_prs import WgsToPrsBridge, BridgeConfig
    bridge = WgsToPrsBridge(BridgeConfig(output_dir="results"))
    report = bridge.run(
        fastq_r1="sample_R1.fastq.gz",
        fastq_r2="sample_R2.fastq.gz",
    )

    # Start from an existing VCF (skip sarek)
    report = bridge.run(input_vcf="sample.vcf.gz")

    # CLI
    python skills/wgs-prs/wgs_prs.py --fastq-r1 sample_R1.fastq.gz \\
        --fastq-r2 sample_R2.fastq.gz --output-dir results/
"""

from __future__ import annotations

import csv
import gzip
import json
import logging
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Imports: clawbio.common shared library
# ---------------------------------------------------------------------------

_SKILL_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SKILL_DIR.parent.parent
for _import_path in (_PROJECT_ROOT, _SKILL_DIR):
    if str(_import_path) not in sys.path:
        sys.path.insert(0, str(_import_path))

from clawbio.common.sarek import SarekConfig, SarekWrapper
from clawbio.common.vcf_qc import QcConfig, VcfQC, QcResult

from wgs_prs_repro_bundle import create_reproducibility_bundle  # noqa: E402

log = logging.getLogger(__name__)

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Polygenic risk scores reflect "
    "statistical associations from population studies and do not determine "
    "individual outcomes. Consult a healthcare professional before making "
    "any medical decisions based on genetic information."
)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

@dataclass
class BridgeConfig:
    """Master configuration for the WGS-PRS bridge."""

    output_dir: str = "wgs_prs_output"
    sample_id: str = "SAMPLE"
    sex: str = "XX"                        # XX / XY

    # Stage 1: sarek
    sarek: SarekConfig = field(default_factory=SarekConfig)

    # Stage 2: VCF QC
    qc: QcConfig = field(default_factory=QcConfig)

    # Stage 3: PRS
    clawbio_root: str = ""                 # path to ClawBio-0.5.0; auto-detected if empty
    prs_traits: list[str] = field(default_factory=list)   # empty = all curated scores
    pgs_ids: list[str] = field(default_factory=list)      # explicit PGS IDs to compute
    max_variants: int = 50000              # gwas-prs skips larger scores
    panel_id: str = ""                     # bundled ClawBio curated panel for gwas-prs

    # Bridge behaviour
    skip_sarek: bool = False               # set True when providing a VCF directly
    dry_run: bool = False                  # skip all subprocess calls
    fail_fast: bool = True                 # abort on QC failure (False = warn and continue)
    demo: bool = False                     # synthetic VCF entry; replay is --demo
    log_level: str = "INFO"


# ---------------------------------------------------------------------------
# Stage result containers
# ---------------------------------------------------------------------------

@dataclass
class StageResult:
    name: str
    status: str = "pending"   # pending | running | success | skipped | failed
    output: Optional[Path] = None
    error: str = ""
    duration_s: float = 0.0


@dataclass
class BridgeReport:
    sample_id: str
    timestamp: str
    output_dir: Path
    stages: list[StageResult] = field(default_factory=list)
    qc_metrics: Optional[dict] = None
    prs_summary: Optional[dict] = None
    overall_status: str = "pending"
    report_md: Optional[Path] = None
    report_json: Optional[Path] = None
    input_vcf: Optional[dict] = None
    notes: list[str] = field(default_factory=list)

    def succeeded(self) -> bool:
        return self.overall_status == "success"


# ---------------------------------------------------------------------------
# VCF inspection and the filter used when bcftools is absent
# ---------------------------------------------------------------------------

# Length of chromosome 1 in each assembly (Genome Reference Consortium).
CHR1_LENGTH = {249250621: "GRCh37", 248956422: "GRCh38"}
# Largest share of a score's total |weight| that may be absent before its percentile is
# withheld. The same 90% coverage floor as prs-abstain.
MAX_MISSING_WEIGHT = 0.10
VCF_RSID_HELP = (
    "None of the score's variants were found. gwas-prs matches on rsID, and {n} of {total} records in this VCF "
    "have one. Variant callers write '.' unless given dbSNP: add rsIDs with "
    "'bcftools annotate -c ID -a dbsnp.vcf.gz' on the same genome build, then run again."
)


def _open_text(path: Path):
    return gzip.open(path, "rt") if str(path).endswith((".gz", ".bgz")) else open(path, "rt")


def inspect_vcf(path: Path) -> dict:
    """Sample names, declared genome build and rsID counts of a VCF."""
    samples: list[str] = []
    build = None
    records = with_rsid = 0
    with _open_text(path) as fh:
        for line in fh:
            if line.startswith("##"):
                match = re.match(r"##contig=<ID=(?:chr)?1,.*?length=(\d+)", line)
                if match:
                    build = CHR1_LENGTH.get(int(match.group(1)), build)
                elif build is None and line.lower().startswith(("##reference", "##assembly")):
                    if re.search(r"grch38|hg38|b38", line, re.I):
                        build = "GRCh38"
                    elif re.search(r"grch37|hg19|b37|hs37", line, re.I):
                        build = "GRCh37"
            elif line.startswith("#CHROM"):
                samples = line.rstrip("\r\n").split("\t")[9:]
            elif line.strip():
                records += 1
                fields = line.split("\t", 3)
                with_rsid += len(fields) > 2 and fields[2].startswith("rs")
    return {"samples": samples, "build": build, "records": records, "records_with_rsid": with_rsid}


def python_hard_filter(source: Path, target: Path, min_qual: float, min_depth: int) -> int:
    """Write the records that pass FILTER, QUAL and FORMAT/DP to `target`; return how many were dropped.

    Same rule as the bcftools step: an unreported QUAL or DP does not fail a record.
    Indels are not left-aligned.
    """
    def below(text: str, limit: float) -> bool:
        try:
            return float(text) < limit
        except ValueError:
            return False

    dropped = 0
    with _open_text(source) as fh, open(target, "w", encoding="utf-8") as out:
        for line in fh:
            if line.startswith("#") or not line.strip():
                out.write(line)
                continue
            parts = line.rstrip("\r\n").split("\t")
            depth = "."
            if len(parts) > 9 and "DP" in parts[8].split(":"):
                index = parts[8].split(":").index("DP")
                values = parts[9].split(":")
                depth = values[index] if index < len(values) else "."
            if len(parts) > 6 and (below(parts[5], min_qual) or parts[6] not in ("PASS", ".")
                                   or below(depth, min_depth)):
                dropped += 1
                continue
            out.write(line)
    return dropped


class UnsplitVcfQC(VcfQC):
    """VcfQC that keeps multi-allelic sites as one record.

    Splitting "ALT A,T" gives two records with one rsID, and gwas-prs keeps only the last, so A/T
    would be scored as REF/T. It reads the unsplit record correctly.
    """

    def _normalise(self, input_vcf: Path, output_dir: Path) -> Path:
        self.config.split_multiallelics = False
        if self.config.reference_fasta:
            return super()._normalise(input_vcf, output_dir)
        # bcftools norm needs a reference or a split; with neither there is nothing to normalise.
        out = output_dir / "normalised.vcf.gz"
        self._run_cmd([self._bcftools, "view", "-O", "z", "-o", str(out), str(input_vcf)], step="compress")
        self._run_cmd([self._bcftools, "index", "-f", str(out)], step="index-norm")
        return out


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

class WgsToPrsBridge:
    """End-to-end WGS → PRS pipeline orchestrator.

    Stages:
      1. Variant calling    nf-core/sarek  (FASTQ → VCF)
      2. VCF QC             bcftools norm + filter + stats
      3. PRS scoring        ClawBio gwas-prs skill
      4. Report generation  Markdown + JSON
    """

    def __init__(self, config: BridgeConfig | None = None) -> None:
        self.config = config or BridgeConfig()
        self._output_dir = Path(self.config.output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._setup_logging()
        self._clawbio_root = self._find_clawbio_root()
        self._run_fastq_r1: Path | None = None
        self._run_fastq_r2: Path | None = None
        self._run_input_vcf: Path | None = None
        self._run_samplesheet: Path | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(
        self,
        fastq_r1: str | Path | None = None,
        fastq_r2: str | Path | None = None,
        input_vcf: str | Path | None = None,
        samplesheet: str | Path | None = None,
    ) -> BridgeReport:
        """Execute the full bridge pipeline.

        Call with either FASTQ inputs or a pre-existing VCF:
          bridge.run(fastq_r1=..., fastq_r2=...)    # full pipeline
          bridge.run(input_vcf=...)                  # skip sarek

        Args:
            fastq_r1: Forward reads FASTQ.gz (required unless input_vcf is given).
            fastq_r2: Reverse reads FASTQ.gz (optional, paired-end recommended).
            input_vcf: Pre-existing VCF, skips Stage 1.
            samplesheet: Pre-built sarek samplesheet CSV (overrides fastq_r1/r2).

        Returns:
            BridgeReport with status, metrics, and output file paths.
        """
        self._run_fastq_r1 = Path(fastq_r1) if fastq_r1 else None
        self._run_fastq_r2 = Path(fastq_r2) if fastq_r2 else None
        self._run_input_vcf = Path(input_vcf) if input_vcf else None
        self._run_samplesheet = Path(samplesheet) if samplesheet else None

        report = BridgeReport(
            sample_id=self.config.sample_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            output_dir=self._output_dir,
        )

        log.info("=" * 60)
        log.info("ClawBio WGS-PRS Bridge  |  sample: %s", self.config.sample_id)
        log.info("Output dir: %s", self._output_dir)
        log.info("=" * 60)

        # ---- Stage 1: Variant calling --------------------------------
        vcf_path: Optional[Path] = None
        if input_vcf:
            log.info("Stage 1: SKIPPED (using provided VCF: %s)", input_vcf)
            vcf_path = Path(input_vcf)
            report.stages.append(StageResult(name="sarek", status="skipped", output=vcf_path))
            if self.config.demo:
                report.notes.append("**SYNTHETIC demo data.** The genotypes are invented and describe no person.")
        else:
            stage1 = self._run_stage1(fastq_r1, fastq_r2, samplesheet)
            report.stages.append(stage1)
            if stage1.status == "failed":
                report.overall_status = "failed"
                self._write_report(report)
                return report
            vcf_path = stage1.output
            if self.config.dry_run:
                report.notes.append("**DRY RUN.** The commands were prepared and nothing was executed. "
                                    "There is no VCF, no QC result and no score.")
                stage1.status = "skipped"
                report.stages += [StageResult(name=n, status="skipped") for n in ("vcf_qc", "prs_scoring")]
                report.report_md = self._write_markdown_report(report)
                report.overall_status = "success"
                self._write_report(report)
                return report

        # ---- Is this one person's VCF? -------------------------------
        try:
            report.input_vcf = inspect_vcf(vcf_path)
        except (OSError, UnicodeDecodeError) as exc:
            return self._abort(report, "vcf_qc", f"Cannot read the VCF: {exc}")
        names = report.input_vcf["samples"]
        if len(names) > 1:
            return self._abort(report, "vcf_qc", (
                f"The VCF holds {len(names)} samples ({', '.join(names[:5])}), and a score belongs to one person. "
                f"Extract one with 'bcftools view -s NAME' and run again."))
        if names and self.config.sample_id != "SAMPLE" and names[0] != self.config.sample_id:
            report.notes.append(f"**Sample name does not match.** The run was labelled {self.config.sample_id} but the "
                                f"VCF column is named {names[0]}. Check that this is the right person's file.")

        # ---- Stage 2: VCF QC -----------------------------------------
        stage2, qc_result = self._run_stage2(vcf_path)
        report.stages.append(stage2)
        report.qc_metrics = self._load_json(qc_result.metrics_json) if qc_result else None

        if stage2.status == "failed" and self.config.fail_fast:
            log.error("QC failed. Aborting. Set fail_fast=False to continue despite QC failure.")
            report.overall_status = "failed"
            self._write_report(report)
            return report

        canonical_vcf = qc_result.canonical_vcf if qc_result else vcf_path

        # ---- Stage 3: PRS scoring ------------------------------------
        stage3 = self._run_stage3(canonical_vcf)
        report.stages.append(stage3)
        if stage3.status == "success" and stage3.output:
            report.prs_summary = self._summarise_scores(stage3, report.input_vcf)

        # ---- Stage 4: Report generation ------------------------------
        stage4 = self._run_stage4(report)
        report.stages.append(stage4)
        report.report_md = stage4.output
        report.report_json = self._output_dir / "bridge_report.json"

        # Final status
        failed = [s for s in report.stages if s.status == "failed"]
        report.overall_status = "failed" if failed else "success"

        self._write_report(report)

        log.info("=" * 60)
        log.info("Bridge complete, status: %s", report.overall_status.upper())
        if report.report_md:
            log.info("Report: %s", report.report_md)
        log.info("=" * 60)

        return report

    def _abort(self, report: BridgeReport, stage: str, error: str) -> BridgeReport:
        """Record a failed stage, write both reports and stop."""
        log.error(error)
        report.stages.append(StageResult(name=stage, status="failed", error=error))
        report.overall_status = "failed"
        report.report_md = self._write_markdown_report(report)
        self._write_report(report)
        return report

    def _summarise_scores(self, stage: StageResult, vcf: dict | None) -> dict | None:
        """Read what gwas-prs wrote, and withhold percentiles that too many absent sites make unusable.

        A VCF of variants has no line where the person matches the reference on both copies. When the
        effect allele is the reference base, that person carries two copies and gwas-prs counts none.
        """
        records = self._load_json(stage.output / "prs_results.json")
        if not isinstance(records, list):
            # gwas-prs exits 0 without writing results when it skips the requested score.
            stage.status = "failed"
            stage.error = (
                f"No score was calculated: gwas-prs stopped without results. The usual reason is a score with more than "
                f"{self.config.max_variants} variants; allow it with --max-variants. Its own message is in the output above."
            )
            log.error("Stage 3 FAILED: %s", stage.error)
            return {"scores": [], "skipped_scores": []}
        envelope = self._load_json(stage.output / "result.json") or {}
        skipped = (envelope.get("data") or {}).get("skipped_scores") or []
        if not records:
            stage.status = "failed"
            if vcf and any(s.get("variants_used") == 0 and s.get("variants_total") for s in skipped):
                stage.error = VCF_RSID_HELP.format(n=vcf["records_with_rsid"], total=vcf["records"])
            else:
                stage.error = "No score was calculated: " + ("; ".join(
                    f"{s.get('score_id')} matched {s.get('variants_used')} of {s.get('variants_total')} variants, "
                    f"below the minimum share" for s in skipped) or "gwas-prs returned no score")
            log.error("Stage 3 FAILED: %s", stage.error)
            return {"scores": [], "skipped_scores": skipped}

        weights: dict[str, list[float]] = {}
        table = stage.output / "prs_variants.csv"
        if table.exists():
            with table.open(newline="") as fh:
                for row in csv.DictReader(fh):
                    size = abs(float(row["weight"]))
                    total = weights.setdefault(row.get("score_id") or row.get("pgs_id") or "", [0.0, 0.0])
                    total[0] += size
                    total[1] += size if row["status"] != "scored" else 0.0
        scores = []
        for rec in records:
            score_id = rec.get("curated_panel_id") or rec.get("score_id") or rec.get("pgs_id")
            total, missing = weights.get(score_id) or weights.get(rec.get("pgs_id")) or [0.0, 0.0]
            share = missing / total if total else 1 - (rec.get("overlap_fraction") or 0)
            item = {"score_id": score_id, **{k: rec.get(k) for k in (
                "trait", "raw_score", "variants_used", "variants_total", "percentile", "risk_category",
                "reference_population", "curated_demo_panel")}, "missing_weight_share": round(share, 4)}
            if share > MAX_MISSING_WEIGHT:
                item["percentile"] = item["risk_category"] = None
                item["withheld_reason"] = (
                    f"{share:.0%} of the score's weight is at sites with no usable record in the VCF. A VCF of variants "
                    f"omits sites where the person matches the reference genome, and those can carry two copies of the "
                    f"counted allele, so the sum is not this person's score. Call the score's sites with reference "
                    f"genotypes included, then run again. Do not use the percentile in prs_output/.")
            scores.append(item)
        return {"scores": scores, "skipped_scores": skipped}

    # ------------------------------------------------------------------
    # Stage 1: nf-core/sarek
    # ------------------------------------------------------------------

    def _run_stage1(
        self,
        fastq_r1,
        fastq_r2,
        samplesheet,
    ) -> StageResult:
        stage = StageResult(name="sarek")
        stage.status = "running"
        log.info("\n--- Stage 1: Variant calling (nf-core/sarek) ---")

        # Forward bridge config into sarek config
        cfg = self.config.sarek
        cfg.sample_id = self.config.sample_id
        cfg.sex = self.config.sex
        cfg.output_dir = str(self._output_dir / "sarek_output")
        cfg.dry_run = self.config.dry_run

        t0 = time.time()
        try:
            wrapper = SarekWrapper(cfg)
            if cfg.dry_run:
                wrapper._check_nextflow = lambda: None  # previewing commands needs no installation
            vcf = wrapper.run(
                fastq_r1=fastq_r1,
                fastq_r2=fastq_r2,
                samplesheet=samplesheet,
            )
            wrapper.write_run_manifest(self._output_dir / "sarek_manifest.json")
            stage.status = "success"
            stage.output = vcf
        except Exception as exc:
            stage.status = "failed"
            stage.error = str(exc)
            log.error("Stage 1 FAILED: %s", exc)

        stage.duration_s = time.time() - t0
        return stage

    # ------------------------------------------------------------------
    # Stage 2: VCF QC
    # ------------------------------------------------------------------

    def _run_stage2(self, vcf_path: Path | None) -> tuple[StageResult, Optional[QcResult]]:
        stage = StageResult(name="vcf_qc")
        if vcf_path is None:
            stage.status = "failed"
            stage.error = "No VCF available for QC (Stage 1 may have failed)"
            return stage, None

        stage.status = "running"
        log.info("\n--- Stage 2: VCF QC ---")

        qc_dir = self._output_dir / "vcf_qc"
        t0 = time.time()
        try:
            qc = UnsplitVcfQC(self.config.qc)
            if qc._bcftools:
                result = qc.run(input_vcf=vcf_path, output_dir=qc_dir)
            else:
                # The shared Python fallback only counts; the documented filters are applied here.
                qc_dir.mkdir(parents=True, exist_ok=True)
                passed = qc_dir / "canonical_pass.vcf"
                dropped = python_hard_filter(vcf_path, passed, self.config.qc.min_qual, self.config.qc.min_depth)
                result = qc.run(input_vcf=passed, output_dir=qc_dir)
                result.filtered_out = dropped
                result.missing_genotype_rate = qc._missing_genotype_rate(vcf_path)
                qc._evaluate_pass_fail(result)
                result.warnings.append("bcftools is not installed: QUAL, DP and FILTER were applied, but indels were "
                                       "not left-aligned")
                qc._write_metrics(result, result.metrics_json)
            stage.output = result.canonical_vcf
            stage.duration_s = time.time() - t0

            if result.passes_qc:
                stage.status = "success"
                log.info("VCF QC PASSED")
            else:
                stage.status = "failed"
                stage.error = "; ".join(result.fail_reasons)
                log.warning("VCF QC FAILED: %s", stage.error)

            return stage, result
        except Exception as exc:
            stage.status = "failed"
            stage.error = str(exc)
            stage.duration_s = time.time() - t0
            log.error("Stage 2 FAILED: %s", exc)
            return stage, None

    # ------------------------------------------------------------------
    # Stage 3: PRS scoring via ClawBio gwas-prs
    # ------------------------------------------------------------------

    def _run_stage3(self, vcf_path: Path | None) -> StageResult:
        stage = StageResult(name="prs_scoring")
        if vcf_path is None:
            stage.status = "failed"
            stage.error = "No canonical VCF available for PRS scoring"
            return stage

        stage.status = "running"
        log.info("\n--- Stage 3: PRS scoring ---")

        prs_output = self._output_dir / "prs_output"
        t0 = time.time()

        if self.config.dry_run:
            log.info("[DRY RUN] Skipping PRS scoring.")
            stage.status = "skipped"
            stage.output = prs_output
            return stage

        gwas_prs_script = self._find_gwas_prs_script()
        if gwas_prs_script is None:
            stage.status = "failed"
            stage.error = (
                "gwas_prs.py not found. Set clawbio_root in BridgeConfig "
                "or ensure ClawBio-0.5.0 is adjacent to this script."
            )
            log.error(stage.error)
            return stage

        cmd = [
            sys.executable, str(gwas_prs_script),
            "--input", str(vcf_path),
            "--output", str(prs_output),
            "--max-variants", str(self.config.max_variants),
        ]
        if self.config.pgs_ids:
            cmd += ["--pgs-id", self.config.pgs_ids[0]]
        elif self.config.prs_traits:
            cmd += ["--trait", self.config.prs_traits[0]]
        elif self.config.panel_id:
            cmd += ["--panel-id", self.config.panel_id]

        log.info("Running gwas-prs: %s", " ".join(cmd))
        try:
            subprocess.run(cmd, check=True, text=True)
            stage.status = "success"
            stage.output = prs_output
            log.info("PRS scoring complete → %s", prs_output)
        except subprocess.CalledProcessError as exc:
            stage.status = "failed"
            stage.error = f"gwas_prs.py exited with code {exc.returncode}"
            log.error("Stage 3 FAILED: %s", stage.error)

        stage.duration_s = time.time() - t0
        return stage

    # ------------------------------------------------------------------
    # Stage 4: Aggregated report
    # ------------------------------------------------------------------

    def _run_stage4(self, report: BridgeReport) -> StageResult:
        stage = StageResult(name="report")
        stage.status = "running"
        log.info("\n--- Stage 4: Report generation ---")

        t0 = time.time()
        try:
            md_path = self._write_markdown_report(report)
            stage.output = md_path
            stage.status = "success"
        except Exception as exc:
            stage.status = "failed"
            stage.error = str(exc)
            log.error("Stage 4 FAILED: %s", exc)

        stage.duration_s = time.time() - t0
        return stage

    def _write_markdown_report(self, report: BridgeReport) -> Path:
        """Compose the final Markdown report from stage outputs."""
        lines = [
            f"# ClawBio WGS-PRS Bridge Report",
            f"",
            f"**Sample:** {report.sample_id}  ",
            f"**Generated:** {report.timestamp}  ",
            f"**Output directory:** `{report.output_dir}`",
            *([f"**Genome build of the VCF:** {report.input_vcf['build'] or 'not stated in the header'}"]
              if report.input_vcf else []),
            f"",
            *[line for note in report.notes for line in (f"> {note}", "")],
            f"---",
            f"",
            f"## Pipeline Stages",
            f"",
            f"| Stage | Status | Duration |",
            f"|-------|--------|----------|",
        ]
        for s in report.stages:
            dur = f"{s.duration_s:.1f}s" if s.duration_s else "N/A"
            lines.append(f"| {s.name} | {s.status} | {dur} |")

        # QC metrics section
        lines += ["", "---", "", "## VCF QC Metrics", ""]
        if report.qc_metrics:
            m = report.qc_metrics.get("metrics", {})
            lines += [
                f"**QC Status:** {report.qc_metrics.get('qc_status', 'N/A')}",
                f"",
                f"| Metric | Value |",
                f"|--------|-------|",
                f"| Total variants | {m.get('total_variants', 'N/A'):,} |" if isinstance(m.get('total_variants'), int) else f"| Total variants | N/A |",
                f"| SNPs | {m.get('snp_count', 'N/A'):,} |" if isinstance(m.get('snp_count'), int) else "| SNPs | N/A |",
                f"| Indels | {m.get('indel_count', 'N/A'):,} |" if isinstance(m.get('indel_count'), int) else "| Indels | N/A |",
                f"| Ti/Tv ratio | {m.get('titv_ratio', 'N/A')} |",
                f"| Het/Hom ratio | {m.get('het_hom_ratio', 'N/A')} |",
                f"| Filtered variants | {m.get('filtered_out', 'N/A')} |",
            ]
            if report.qc_metrics.get("fail_reasons"):
                lines += ["", "**Fail reasons:**"]
                for r in report.qc_metrics["fail_reasons"]:
                    lines.append(f"- {r}")
            if report.qc_metrics.get("warnings"):
                lines += ["", "**Warnings:**"]
                for w in report.qc_metrics["warnings"]:
                    lines.append(f"- {w}")
        else:
            lines.append("_QC metrics not available._")

        # PRS section
        lines += ["", "---", "", "## Polygenic Risk Scores", ""]
        prs_output = self._output_dir / "prs_output"
        prs_report = prs_output / "prs_report.md"
        scores = (report.prs_summary or {}).get("scores") or []
        if scores:
            lines += ["| Score | Trait | Raw score | Variants found | Percentile | Category |", "|---|---|---|---|---|---|"]
            for s in scores:
                lines.append(
                    f"| {s['score_id']} | {s['trait']} | {s['raw_score']:.4f} | {s['variants_used']}/{s['variants_total']} | "
                    + (f"{s['percentile']} (vs {s['reference_population']})" if s["percentile"] is not None
                       else "**withheld**" if s.get("withheld_reason") else "not available")
                    + f" | {s['risk_category'] or '-'} |")
            lines.append("")
            for s in scores:
                if s.get("withheld_reason"):
                    lines += [f"**{s['score_id']}: percentile withheld.** {s['withheld_reason']}", ""]
                elif s["missing_weight_share"]:
                    lines += [f"**{s['score_id']}:** {s['missing_weight_share']:.0%} of the score's weight was not found, "
                              f"so the score is approximate.", ""]
                if s["curated_demo_panel"]:
                    lines += [f"**{s['score_id']} is an illustrative ClawBio panel**, not a PGS Catalog score. Its weights "
                              f"are approximate, so this is a demonstration of the pipeline, not a risk estimate.", ""]
        if any(s.get("withheld_reason") for s in scores):
            lines.append(f"The gwas-prs files are in `{prs_output}`. They still show the percentile withheld above.")
        elif prs_report.exists():
            lines.append(f"PRS report available at: `{prs_report}`")
            lines.append("")
            # Embed a short excerpt
            prs_lines = prs_report.read_text().splitlines()
            lines += prs_lines[:40]
            if len(prs_lines) > 40:
                lines.append(f"\n_... ({len(prs_lines) - 40} more lines, see full report)_")
        else:
            lines.append("_PRS scores not available (scoring stage did not complete)._")

        # Errors section
        failed_stages = [s for s in report.stages if s.status == "failed"]
        if failed_stages:
            lines += ["", "---", "", "## Errors", ""]
            for s in failed_stages:
                lines.append(f"**{s.name}:** {s.error}")

        lines += [
            "",
            "---",
            "",
            f"> {DISCLAIMER}",
        ]

        md_path = self._output_dir / "bridge_report.md"
        md_path.write_text("\n".join(lines))
        log.info("Markdown report written to %s", md_path)
        return md_path

    # ------------------------------------------------------------------
    # Internal utilities
    # ------------------------------------------------------------------

    def _write_report(self, report: BridgeReport) -> None:
        """Write the machine-readable JSON report."""
        data = {
            "sample_id": report.sample_id,
            "timestamp": report.timestamp,
            "output_dir": str(report.output_dir),
            "overall_status": report.overall_status,
            "stages": [
                {
                    "name": s.name,
                    "status": s.status,
                    "output": str(s.output) if s.output else None,
                    "error": s.error,
                    "duration_s": round(s.duration_s, 2),
                }
                for s in report.stages
            ],
            "input_vcf": report.input_vcf,
            "notes": report.notes,
            "qc_metrics": report.qc_metrics,
            "prs_summary": report.prs_summary,
        }
        json_path = self._output_dir / "bridge_report.json"
        json_path.write_text(json.dumps(data, indent=2))
        report.report_json = json_path
        self._write_repro_bundle(report)

    def _write_repro_bundle(self, report: BridgeReport) -> None:
        """Write output_dir/reproducibility/ via clawbio.common.reproducibility."""
        checksum_paths = [
            self._output_dir / "bridge_report.md",
            self._output_dir / "bridge_report.json",
            self._output_dir / "vcf_qc" / "qc_metrics.json",
            self._output_dir / "prs_output" / "result.json",
            self._output_dir / "prs_output" / "prs_report.md",
        ]
        create_reproducibility_bundle(
            output_dir=self._output_dir,
            config=self.config,
            fastq_r1=self._run_fastq_r1,
            fastq_r2=self._run_fastq_r2,
            input_vcf=self._run_input_vcf,
            samplesheet=self._run_samplesheet,
            output_paths=checksum_paths,
        )

    def _find_clawbio_root(self) -> Optional[Path]:
        """Return the ClawBio project root (this skill lives inside it)."""
        if self.config.clawbio_root:
            p = Path(self.config.clawbio_root)
            return p if p.exists() else None
        if (_PROJECT_ROOT / "clawbio.py").exists():
            return _PROJECT_ROOT
        return None

    def _find_gwas_prs_script(self) -> Optional[Path]:
        if self._clawbio_root:
            p = self._clawbio_root / "skills" / "gwas-prs" / "gwas_prs.py"
            if p.exists():
                return p
        return None

    def _setup_logging(self) -> None:
        level = getattr(logging, self.config.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format="%(asctime)s  %(levelname)-8s  %(message)s",
            datefmt="%H:%M:%S",
        )

    @staticmethod
    def _load_json(path: Optional[Path]) -> Optional[dict]:
        if path and path.exists():
            try:
                return json.loads(path.read_text())
            except Exception:
                return None
        return None


_DEMO_T2D_PANEL_VARIANTS = (
    ("10", 114758349, "rs7903146", "C", "T"),
    ("3", 12393125, "rs1801282", "G", "C"),
    ("11", 17409572, "rs5219", "C", "T"),
    ("8", 118184783, "rs13266634", "T", "C"),
    ("9", 22134094, "rs10811661", "C", "T"),
    ("3", 185511687, "rs4402960", "G", "T"),
    ("10", 114808902, "rs12255372", "G", "T"),
    ("10", 94462882, "rs1111875", "T", "C"),
)


def write_demo_vcf(path: Path, n_snps: int = 200) -> Path:
    """Write a synthetic VCF that covers the default offline demo panel."""
    path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for i, (chromosome, position, variant_id, ref, alt) in enumerate(
        _DEMO_T2D_PANEL_VARIANTS
    ):
        gt = "0/1" if i % 3 else "1/1"
        records.append((chromosome, position, variant_id, ref, alt, gt))

    # Two transitions per transversion, so Ti/Tv sits near the WGS value of ~2.
    # The genotype cycle length (5) shares no factor with the allele cycle (3),
    # so every allele pair appears as both het and hom.
    allele_pairs = [("A", "G"), ("C", "T"), ("A", "C")]
    genotypes = ["0/1", "0/1", "1/1", "0/1", "1/1"]
    for i in range(max(0, n_snps - len(_DEMO_T2D_PANEL_VARIANTS))):
        ref, alt = allele_pairs[i % len(allele_pairs)]
        gt = genotypes[i % len(genotypes)]
        records.append(("1", (i + 1) * 1000, f"rs_demo_{i}", ref, alt, gt))

    # bcftools >= 1.23 cannot write records whose contig is not declared in
    # the header, and indexing needs records sorted by contig and position.
    records.sort(key=lambda record: (int(record[0]), record[1]))
    contigs = dict.fromkeys(record[0] for record in records)
    lines = [
        "##fileformat=VCFv4.2",
        "##FILTER=<ID=PASS,Description=\"All filters passed\">",
        *(f"##contig=<ID={contig}>" for contig in contigs),
        "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
        "##FORMAT=<ID=DP,Number=1,Type=Integer,Description=\"Read depth\">",
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE",
    ]
    for chromosome, position, variant_id, ref, alt, gt in records:
        lines.append(
            f"{chromosome}\t{position}\t{variant_id}\t{ref}\t{alt}\t50\tPASS\t.\tGT:DP\t{gt}:30"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="ClawBio WGS-PRS Bridge: FASTQ/VCF to Polygenic Risk Scores",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog=(
            "Examples:\n"
            "  # Full pipeline from FASTQ:\n"
            "  %(prog)s --fastq-r1 sample_R1.fq.gz --fastq-r2 sample_R2.fq.gz\n\n"
            "  # Start from a VCF (skip sarek):\n"
            "  %(prog)s --input-vcf sample.vcf.gz\n\n"
            "  # Dry run (no subprocess calls):\n"
            "  %(prog)s --fastq-r1 sample_R1.fq.gz --dry-run\n"
        ),
    )

    # Input options
    inp = parser.add_argument_group("Input (choose one)")
    inp.add_argument("--fastq-r1", help="Forward reads FASTQ.gz")
    inp.add_argument("--fastq-r2", help="Reverse reads FASTQ.gz (omit for single-end)")
    inp.add_argument("--input-vcf", "--input", help="Pre-existing VCF (skips sarek)")
    inp.add_argument("--samplesheet", help="Pre-built nf-core/sarek samplesheet CSV")
    inp.add_argument(
        "--demo",
        action="store_true",
        help="Run with a synthetic VCF (skip sarek; no user data)",
    )

    # Sample metadata
    meta = parser.add_argument_group("Sample metadata")
    meta.add_argument("--sample-id", default="SAMPLE")
    meta.add_argument("--sex", default="XX", choices=["XX", "XY"])

    # sarek options
    sk = parser.add_argument_group("nf-core/sarek options")
    sk.add_argument("--genome", default="GATK.GRCh38")
    sk.add_argument("--profile", default="docker")
    sk.add_argument("--sarek-version", default="3.4.4")
    sk.add_argument("--skip-bqsr", action="store_true")

    # QC options
    qco = parser.add_argument_group("VCF QC options")
    qco.add_argument("--reference-fasta", default="", help="Reference FASTA for bcftools norm")
    qco.add_argument("--min-qual", type=float, default=30.0)
    qco.add_argument("--min-depth", type=int, default=10)
    qco.add_argument("--no-fail-fast", action="store_true",
                     help="Continue even if QC fails")

    # PRS options
    prs = parser.add_argument_group("PRS options")
    prs.add_argument("--trait", help="Trait to score (e.g. 'type 2 diabetes')")
    prs.add_argument("--pgs-id", help="Specific PGS Catalog ID (e.g. PGS000013)")
    prs.add_argument(
        "--panel-id",
        help="Bundled ClawBio curated panel ID for gwas-prs (e.g. CLAWBIO-T2D-8)",
    )
    prs.add_argument("--max-variants", type=int, default=50000,
                     help="Largest PGS Catalog score to download, in variants (default: 50000)")
    prs.add_argument("--clawbio-root", default="", help="Path to ClawBio-0.5.0 directory")

    # Output / behaviour
    out = parser.add_argument_group("Output")
    out.add_argument("--output-dir", "--output", default="wgs_prs_output")
    out.add_argument("--dry-run", action="store_true")
    out.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])

    args = parser.parse_args()

    if args.demo and (args.fastq_r1 or args.input_vcf):
        parser.error("--demo cannot be combined with --fastq-r1 or --input-vcf")
    if not args.demo and not args.fastq_r1 and not args.input_vcf:
        parser.error(
            "Provide --demo, --fastq-r1 (with optional --fastq-r2), or --input-vcf"
        )

    for flag, value in (("--input-vcf", args.input_vcf), ("--samplesheet", args.samplesheet),
                        ("--reference-fasta", args.reference_fasta),
                        *((() if args.dry_run else (("--fastq-r1", args.fastq_r1), ("--fastq-r2", args.fastq_r2))))):
        if value and not Path(value).is_file():
            parser.error(f"{flag}: file not found: {value}")
    if not args.demo and not args.dry_run and not (args.trait or args.pgs_id or args.panel_id):
        parser.error("name the score to calculate: --trait, --pgs-id or --panel-id. Without one, the run would fail "
                     "at the scoring step, after variant calling")

    if args.demo:
        demo_vcf = Path(args.output_dir) / "demo_input.vcf"
        write_demo_vcf(demo_vcf)
        args.input_vcf = str(demo_vcf)

    selectors = [args.trait, args.pgs_id, args.panel_id]
    if sum(bool(value) for value in selectors) > 1:
        parser.error("choose at most one of --trait, --pgs-id, or --panel-id")
    if args.demo and any(selectors):
        parser.error("--demo cannot be combined with --trait, --pgs-id, or --panel-id")

    panel_id = args.panel_id or ""
    if args.demo and not any(selectors):
        panel_id = "CLAWBIO-T2D-8"

    cfg = BridgeConfig(
        output_dir=args.output_dir,
        sample_id=args.sample_id,
        sex=args.sex,
        clawbio_root=args.clawbio_root,
        prs_traits=[args.trait] if args.trait else [],
        pgs_ids=[args.pgs_id] if args.pgs_id else [],
        panel_id=panel_id,
        max_variants=args.max_variants,
        dry_run=args.dry_run,
        fail_fast=False if args.demo else (not args.no_fail_fast),
        demo=args.demo,
        log_level=args.log_level,
        sarek=SarekConfig(
            genome=args.genome,
            profile=args.profile,
            sarek_version=args.sarek_version,
            skip_bqsr=args.skip_bqsr,
        ),
        qc=QcConfig(
            reference_fasta=args.reference_fasta,
            min_qual=args.min_qual,
            min_depth=args.min_depth,
        ),
    )

    bridge = WgsToPrsBridge(cfg)
    report = bridge.run(
        fastq_r1=args.fastq_r1,
        fastq_r2=args.fastq_r2,
        input_vcf=args.input_vcf,
        samplesheet=args.samplesheet,
    )

    sys.exit(0 if report.succeeded() else 1)


if __name__ == "__main__":
    _cli()
