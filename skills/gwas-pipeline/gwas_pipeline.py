#!/usr/bin/env python3
"""GWAS Pipeline: PLINK2 QC + REGENIE two-step association testing.

Two ways in:
  1. Genotypes and a phenotype file: PLINK2 QC, REGENIE step 1 and step 2, then plots and a report.
  2. A finished REGENIE step 2 file (`--input x.regenie`): plots and report only, no binaries needed.

References:
    Mbatchou et al. (2021) Nature Genetics 53:1097-1103 (REGENIE)
    Chang et al. (2015) GigaScience 4:7 (PLINK2)
    Anderson et al. (2010) Nature Protocols 5:1564-1573 (case-control QC)

Usage:
    python gwas_pipeline.py --demo --output /tmp/gwas_demo
    python gwas_pipeline.py --bed data --pheno pheno.txt --covar covar.txt \
        --trait-type bt --trait Y1 --output results/
    python gwas_pipeline.py --input results.regenie --trait Y1 --output report/
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = SCRIPT_DIR.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

SKILL_VERSION = "0.2.0"

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare "
    "professional before making any medical decisions."
)

GWS_THRESHOLD = 5e-8
SUGGESTIVE_THRESHOLD = 1e-5
LOCUS_WINDOW = 500_000  # bp either side of a lead variant
CHI2_MEDIAN_1DF = 0.4549364
MISSING = {"NA", "NaN", "nan", "na", ""}


class PipelineError(RuntimeError):
    """The inputs are unusable or an external program failed."""


# ---------------------------------------------------------------------------
# Binary detection
# ---------------------------------------------------------------------------
def _find_binary(name: str) -> str | None:
    """Locate a binary on PATH or in a conda env called clawbio-gwas."""
    path = shutil.which(name)
    if path:
        return path
    roots = [Path(sys.prefix).parent, Path("/opt/anaconda3/envs")]
    roots += [Path.home() / d / "envs" for d in ("miniconda3", "anaconda3", "miniforge3", "micromamba")]
    for root in roots:
        candidate = root / "clawbio-gwas" / "bin" / name
        if candidate.exists():
            return str(candidate)
    return None


def _require_binaries() -> tuple[str, str]:
    """Return (plink2_path, regenie_path) or raise with installation instructions."""
    found = {name: _find_binary(name) for name in ("plink2", "regenie")}
    missing = [name for name, path in found.items() if not path]
    if missing:
        prefix = "CONDA_SUBDIR=osx-64 " if sys.platform == "darwin" else ""
        raise PipelineError(
            f"Required binaries not found: {', '.join(missing)}. No association test was run.\n"
            "Install via conda:\n"
            f"  {prefix}conda create -n clawbio-gwas -c conda-forge -c bioconda plink2 regenie -y\n"
            "  conda activate clawbio-gwas\n"
            "If you already have a REGENIE step 2 file, --input FILE.regenie needs neither program."
        )
    return found["plink2"], found["regenie"]


def _run_cmd(cmd: list[str], cwd: Path, log: list[str], label: str) -> subprocess.CompletedProcess:
    """Run a command and log it. A non-zero exit stops the pipeline."""
    cmd = [str(c) for c in cmd]
    log.append(shlex.join(cmd))
    print(f"  [{label}] {log[-1]}")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd))
    if result.returncode != 0:
        tail = "\n".join((result.stderr + "\n" + result.stdout).strip().splitlines()[-12:])
        raise PipelineError(f"{label} failed (exit code {result.returncode}). No results were written.\n{tail}")
    return result


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------
@dataclass
class Inputs:
    """What the input checks learned, for the QC steps and the report."""

    cc12: bool = False
    controls: list[tuple[str, str]] = field(default_factory=list)
    values: dict[tuple[str, str], str] = field(default_factory=dict)
    covar_complete: set[tuple[str, str]] | None = None
    covar_names: list[str] = field(default_factory=list)
    missing_ids: bool = False
    warnings: list[str] = field(default_factory=list)


def normalise_bed_prefix(path: Path) -> Path:
    """Accept `data`, `data.bed`, `data.bim` or `data.fam`."""
    return path.with_suffix("") if path.suffix in {".bed", ".bim", ".fam"} else path


def _with_ext(prefix: Path, ext: str) -> Path:
    """prefix + ext, keeping dots that belong to the prefix (chr1.qc -> chr1.qc.bim)."""
    return prefix.parent / (prefix.name + ext)


def _count_lines(path: Path) -> int:
    with open(path) as fh:
        return sum(1 for line in fh if line.strip())


def _read_ids(path: Path) -> list[tuple[str, str]]:
    with open(path) as fh:
        return [tuple(line.split()[:2]) for line in fh if line.strip()]


def _read_table(path: Path, what: str) -> tuple[list[str], dict[tuple[str, str], list[str]]]:
    """Read a REGENIE phenotype or covariate file (FID IID then columns)."""
    with open(path, encoding="utf-8-sig") as fh:
        lines = [line.split() for line in fh if line.strip()]
    if not lines:
        raise PipelineError(f"The {what} file {path.name} is empty.")
    header = lines[0]
    if header[:2] != ["FID", "IID"]:
        raise PipelineError(
            f"The {what} file {path.name} must start with a header line 'FID IID ...'; found '{' '.join(header[:3])}'."
        )
    rows: dict[tuple[str, str], list[str]] = {}
    for i, parts in enumerate(lines[1:], 2):
        if len(parts) != len(header):
            raise PipelineError(f"{path.name} line {i} has {len(parts)} fields but the header has {len(header)}.")
        if (parts[0], parts[1]) in rows:
            raise PipelineError(f"{path.name} lists sample {parts[0]} {parts[1]} twice.")
        rows[(parts[0], parts[1])] = parts[2:]
    return header[2:], rows


def _as_float(value: str) -> float | None:
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def check_inputs(
    bed_prefix: Path, bgen_file: Path | None, pheno_file: Path, covar_file: Path | None,
    trait_type: str, trait_name: str, minus9_is_value: bool = False,
) -> Inputs:
    """Refuse inputs that would give a wrong answer; collect what the report must say."""
    needed = [_with_ext(bed_prefix, ext) for ext in (".bed", ".bim", ".fam")] + [pheno_file]
    needed += [f for f in (bgen_file, covar_file) if f]
    absent = [str(f) for f in needed if not f.exists()]
    if absent:
        raise PipelineError("Input file(s) not found: " + ", ".join(absent))

    info = Inputs()
    seen: set[str] = set()
    with open(_with_ext(bed_prefix, ".bim")) as fh:
        for line in fh:
            parts = line.split()
            if len(parts) < 2:
                continue
            if parts[1] == ".":
                info.missing_ids = True
            elif parts[1] in seen:
                raise PipelineError(
                    f"Variant ID {parts[1]} appears more than once in {bed_prefix.name}.bim. LD pruning and --extract "
                    "work by ID, so make the IDs unique first (plink2 --set-all-var-ids '@:#:$r:$a')."
                )
            seen.add(parts[1])
    fam_ids = _read_ids(_with_ext(bed_prefix, ".fam"))
    if not fam_ids or not (seen or info.missing_ids):
        raise PipelineError(f"{bed_prefix.name} has no samples or no variants.")

    columns, rows = _read_table(pheno_file, "phenotype")
    if trait_name not in columns:
        raise PipelineError(f"Trait '{trait_name}' is not a column of {pheno_file.name}. Columns: {', '.join(columns)}")
    col = columns.index(trait_name)
    in_fam = set(fam_ids)
    raw = {sid: vals[col] for sid, vals in rows.items() if sid in in_fam}
    if not raw:
        raise PipelineError(
            f"No sample in {pheno_file.name} matches {bed_prefix.name}.fam. Both FID and IID must be the same in the two files."
        )
    if len(raw) < len(fam_ids):
        info.warnings.append(f"{len(fam_ids) - len(raw)} of {len(fam_ids)} genotyped samples have no row in the phenotype file.")
    values = {sid: v for sid, v in raw.items() if v not in MISSING}
    numbers = {sid: _as_float(v) for sid, v in values.items()}
    bad = next((values[sid] for sid, x in numbers.items() if x is None), None)
    if bad is not None:
        raise PipelineError(f"Trait '{trait_name}' has a value that is not a number: '{bad}'. Write missing values as NA.")
    levels = set(numbers.values())
    if -9.0 in levels and not minus9_is_value:
        n9 = sum(1 for x in numbers.values() if x == -9.0)
        raise PipelineError(
            f"Trait '{trait_name}' has the value -9 for {n9} sample(s). PLINK uses -9 for missing, but REGENIE reads only NA "
            "as missing and would analyse -9 as a measurement. Replace it with NA, or pass --minus9-is-value if it is real."
        )
    if len(levels) < 2:
        raise PipelineError(f"Trait '{trait_name}' has the same value for every genotyped sample, so nothing can be tested.")
    if trait_type == "bt":
        if levels == {1.0, 2.0}:
            info.cc12 = True
            info.warnings.append("The trait is coded 1/2; it was read as control=1, case=2 (the PLINK convention).")
        elif levels != {0.0, 1.0}:
            shown = ", ".join(f"{x:g}" for x in sorted(levels)[:5])
            raise PipelineError(
                f"Trait '{trait_name}' is not a 0/1 (or 1/2) case-control column (values: {shown}{' ...' if len(levels) > 5 else ''}). "
                "Use --trait-type qt for a quantitative trait."
            )
        control = 1.0 if info.cc12 else 0.0
        info.controls = [sid for sid, x in numbers.items() if x == control]
    elif len(levels) == 2:
        info.warnings.append("The trait has only two values but was analysed as quantitative; --trait-type bt is usual for case-control data.")
    info.values = values

    if covar_file:
        info.covar_names, crows = _read_table(covar_file, "covariate")
        complete = set()
        for sid, vals in crows.items():
            if sid not in in_fam or any(v in MISSING for v in vals):
                continue
            for name, v in zip(info.covar_names, vals):
                if _as_float(v) is None:
                    raise PipelineError(
                        f"Covariate '{name}' has the value '{v}', which is not a number. Recode categories as 0/1 columns."
                    )
                if float(v) == -9.0 and not minus9_is_value:
                    raise PipelineError(
                        f"Covariate '{name}' has the value -9, which REGENIE would use as a number. Replace it with NA, "
                        "or pass --minus9-is-value if it is real."
                    )
            complete.add(sid)
        info.covar_complete = complete
        lost = len(set(values) - complete)
        if lost == len(values):
            raise PipelineError(f"No phenotyped sample has complete covariates in {covar_file.name}; check that FID and IID match.")
        if lost:
            info.warnings.append(f"{lost} phenotyped sample(s) were dropped because a covariate is missing.")
    else:
        info.warnings.append("No covariates were used: the results are not adjusted for age, sex, batch or ancestry.")
    if covar_file and not any(re.search(r"(^|[^a-z])(pc|pca|ev|eigenvec)_?\d+", n, re.I) for n in info.covar_names):
        info.warnings.append(
            f"No covariate is named like an ancestry principal component (covariates: {', '.join(info.covar_names)}). "
            "Without them, population structure can produce false associations."
        )
    return info


def count_analysed(info: Inputs, kept: list[tuple[str, str]], trait_type: str) -> dict:
    """Samples that enter the regression: pass QC, have the trait, have all covariates."""
    ids = [s for s in kept if s in info.values and (info.covar_complete is None or s in info.covar_complete)]
    out = {"samples_analysed": len(ids)}
    if trait_type == "bt":
        controls = set(info.controls)
        out["controls"] = sum(1 for s in ids if s in controls)
        out["cases"] = len(ids) - out["controls"]
    return out


# ---------------------------------------------------------------------------
# Phase 1: QC via PLINK2
# ---------------------------------------------------------------------------
@dataclass
class QCParams:
    geno: float = 0.02
    mind: float = 0.02
    maf: float = 0.01
    hwe: float = 1e-6
    ld_window: int = 1000
    ld_step: int = 100
    ld_r2: float = 0.9


def run_qc(
    plink2: str,
    bed_prefix: Path,
    work_dir: Path,
    params: QCParams,
    cmd_log: list[str],
    controls: list[tuple[str, str]] | None = None,
    set_missing_ids: bool = False,
) -> tuple[Path, Path]:
    """Run PLINK2 QC and LD pruning. Returns (QCed bed prefix, prune.in path).

    For a case-control trait pass `controls`: Hardy-Weinberg is then tested in controls only, because a
    real association can put cases out of equilibrium (Anderson et al. 2010).
    """
    qc_dir = work_dir / "qc"
    qc_dir.mkdir(parents=True, exist_ok=True)
    qc_prefix = qc_dir / "qc_filtered"
    ids = ["--set-missing-var-ids", "@:#:$r:$a", "--new-id-max-allele-len", "100", "truncate"] if set_missing_ids else []
    base = [plink2, "--bfile", str(bed_prefix), *ids]

    hwe: list[str] = ["--hwe", str(params.hwe)]
    if controls:
        keep = qc_dir / "controls.txt"
        keep.write_text("".join(f"{f}\t{i}\n" for f, i in controls))
        hwe_prefix = qc_dir / "hwe_controls"
        _run_cmd([*base, "--keep", str(keep), "--hwe", str(params.hwe), "--write-snplist", "--out", str(hwe_prefix)],
                 cwd=work_dir, log=cmd_log, label="HWE-in-controls")
        hwe = ["--extract", str(_with_ext(hwe_prefix, ".snplist"))]

    _run_cmd([
        *base,
        "--geno", str(params.geno), "--mind", str(params.mind), "--maf", str(params.maf), *hwe,
        "--make-bed", "--out", str(qc_prefix),
    ], cwd=work_dir, log=cmd_log, label="QC")

    prune_prefix = qc_dir / "ld_prune"
    _run_cmd([
        plink2, "--bfile", str(qc_prefix),
        "--indep-pairwise", str(params.ld_window), str(params.ld_step), str(params.ld_r2),
        "--out", str(prune_prefix),
    ], cwd=work_dir, log=cmd_log, label="LD-prune")
    return qc_prefix, _with_ext(prune_prefix, ".prune.in")


def count_qc(bed_prefix: Path, qc_prefix: Path, prune_in: Path) -> dict:
    """Count variants and samples in the files themselves, before and after QC."""
    return {
        "variants_before": _count_lines(_with_ext(bed_prefix, ".bim")),
        "variants_after": _count_lines(_with_ext(qc_prefix, ".bim")),
        "samples_before": _count_lines(_with_ext(bed_prefix, ".fam")),
        "samples_after": _count_lines(_with_ext(qc_prefix, ".fam")),
        "variants_in_step1": _count_lines(prune_in),
    }


# ---------------------------------------------------------------------------
# Phase 2: REGENIE Step 1
# ---------------------------------------------------------------------------
def run_step1(
    regenie: str,
    bed_prefix: Path,
    pheno_file: Path,
    covar_file: Path | None,
    trait_type: str,
    trait_name: str,
    prune_in: Path | None,
    work_dir: Path,
    bsize: int,
    cmd_log: list[str],
    cc12: bool = False,
) -> Path:
    """Run REGENIE Step 1. Returns path to pred.list file."""
    step1_dir = work_dir / "step1"
    step1_dir.mkdir(parents=True, exist_ok=True)
    out_prefix = step1_dir / "fit_out"

    cmd = [
        regenie, "--step", "1",
        "--bed", str(bed_prefix),
        "--phenoFile", str(pheno_file),
        "--phenoCol", trait_name,
        "--bsize", str(bsize),
        # REGENIE splits its prediction list at spaces, so keep the output folder out of it.
        "--use-relative-path", "--out", str(out_prefix.relative_to(work_dir)),
    ]
    if trait_type == "bt":
        cmd.append("--bt")
        if cc12:
            cmd.append("--cc12")
    if covar_file:
        cmd.extend(["--covarFile", str(covar_file)])
    if prune_in and prune_in.exists():
        cmd.extend(["--extract", str(prune_in)])

    pred_list = out_prefix.parent / f"{out_prefix.name}_pred.list"
    pred_list.unlink(missing_ok=True)
    _run_cmd(cmd, cwd=work_dir, log=cmd_log, label="REGENIE-Step1")
    if not pred_list.exists():
        raise PipelineError(f"REGENIE Step 1 did not produce {pred_list.name}")
    return pred_list


# ---------------------------------------------------------------------------
# Phase 3: REGENIE Step 2
# ---------------------------------------------------------------------------
def run_step2(
    regenie: str,
    bed_prefix: Path,
    bgen_file: Path | None,
    pheno_file: Path,
    covar_file: Path | None,
    trait_type: str,
    trait_name: str,
    pred_list: Path,
    work_dir: Path,
    bsize: int,
    cmd_log: list[str],
    cc12: bool = False,
    sample_file: Path | None = None,
) -> Path:
    """Run REGENIE Step 2 on the QCed genotypes, or on a BGEN file for the samples that passed QC.

    `bed_prefix` is the QCed PLINK prefix. Returns the path to the results .regenie file.
    """
    step2_dir = work_dir / "step2"
    step2_dir.mkdir(parents=True, exist_ok=True)
    out_prefix = step2_dir / "assoc_out"

    cmd = [
        regenie, "--step", "2",
        "--phenoFile", str(pheno_file),
        "--phenoCol", trait_name,
        "--pred", str(pred_list),
        "--bsize", str(bsize),
        "--out", str(out_prefix),
    ]

    if bgen_file:
        cmd.extend(["--bgen", str(bgen_file), "--keep", str(_with_ext(bed_prefix, ".fam"))])
        if sample_file:
            cmd.extend(["--sample", str(sample_file)])
    else:
        cmd.extend(["--bed", str(bed_prefix)])

    if trait_type == "bt":
        cmd.extend(["--bt", "--firth", "--approx", "--pThresh", "0.01"])
        if cc12:
            cmd.append("--cc12")
    if covar_file:
        cmd.extend(["--covarFile", str(covar_file)])

    result_file = step2_dir / f"assoc_out_{trait_name}.regenie"
    result_file.unlink(missing_ok=True)
    _run_cmd(cmd, cwd=work_dir, log=cmd_log, label="REGENIE-Step2")
    if not result_file.exists():
        raise PipelineError(f"REGENIE Step 2 did not produce {result_file.name}")
    return result_file


# ---------------------------------------------------------------------------
# Phase 4: Post-GWAS processing
# ---------------------------------------------------------------------------
@dataclass
class GWASResult:
    chrom: str
    pos: int
    snp_id: str
    allele0: str
    allele1: str
    a1freq: float
    n: int
    beta: float
    se: float
    chisq: float
    log10p: float

    info: float | None = None

    @property
    def pvalue(self) -> float:
        if self.log10p <= 0:
            return 1.0
        return 10 ** (-self.log10p)

    @property
    def p_text(self) -> str:
        """P as text, right even below the smallest float (LOG10P 400 -> 1.00e-400)."""
        if self.log10p <= 0:
            return "1.00e+00"
        exponent = math.floor(-self.log10p)
        mantissa = 10 ** (-self.log10p - exponent)
        if round(mantissa, 2) >= 10:
            mantissa, exponent = 1.0, exponent + 1
        return f"{mantissa:.2f}e{exponent:+03d}"


REQUIRED_COLUMNS = ("CHROM", "GENPOS", "ID", "ALLELE0", "ALLELE1", "A1FREQ", "N", "BETA", "SE", "CHISQ", "LOG10P")


def read_regenie(result_file: Path) -> tuple[list[GWASResult], dict]:
    """Read a REGENIE step 2 file by column name. Returns (additive tests, counts of what was left out)."""
    results: list[GWASResult] = []
    skipped = {"other_tests": 0, "failed_or_missing": 0}
    opener = gzip.open if result_file.suffix == ".gz" else open
    with opener(result_file, "rt") as fh:
        header: list[str] = []
        for line in fh:
            if line.startswith("##") or not line.strip():
                continue
            header = line.lstrip("#").split()
            break
        absent = [c for c in REQUIRED_COLUMNS if c not in header]
        if absent:
            raise PipelineError(
                f"{result_file.name} is not a REGENIE step 2 file: no column {', '.join(absent)}. "
                "For PLINK, SAIGE, BOLT or GCTA output use gwas-sumstats-harmonize."
            )
        at = {name: i for i, name in enumerate(header)}
        for line in fh:
            parts = line.split()
            if not parts:
                continue
            if len(parts) != len(header):
                raise PipelineError(f"{result_file.name}: a row has {len(parts)} fields, the header {len(header)} ('{line[:60].strip()}').")
            if "TEST" in at and parts[at["TEST"]] != "ADD":
                skipped["other_tests"] += 1
                continue
            numbers = {c: _as_float(parts[at[c]]) for c in ("BETA", "SE", "CHISQ", "LOG10P")}
            if any(v is None for v in numbers.values()) or "TEST_FAIL" in parts:
                skipped["failed_or_missing"] += 1
                continue
            try:
                results.append(GWASResult(
                    chrom=parts[at["CHROM"]], pos=int(parts[at["GENPOS"]]), snp_id=parts[at["ID"]],
                    allele0=parts[at["ALLELE0"]], allele1=parts[at["ALLELE1"]],
                    a1freq=float(parts[at["A1FREQ"]]), n=int(float(parts[at["N"]])),
                    beta=numbers["BETA"], se=numbers["SE"], chisq=numbers["CHISQ"], log10p=numbers["LOG10P"],
                    info=_as_float(parts[at["INFO"]]) if "INFO" in at else None,
                ))
            except ValueError as exc:
                raise PipelineError(f"{result_file.name}: cannot read the row for {parts[at['ID']]}: {exc}") from exc
    return results, skipped


def parse_regenie_output(result_file: Path) -> list[GWASResult]:
    """Parse a .regenie results file into a list of GWASResult (additive tests with a result)."""
    return read_regenie(result_file)[0]


def compute_lambda_gc(results: list[GWASResult]) -> float:
    """Genomic inflation factor: median chi-square over the 1-df median. 1.0 when there are no results."""
    if not results:
        return 1.0
    return statistics.median(r.chisq for r in results) / CHI2_MEDIAN_1DF


def extract_lead_variants(results: list[GWASResult], threshold: float = GWS_THRESHOLD) -> list[GWASResult]:
    """All variants below the threshold, strongest first (not one per locus; see `distance_leads`)."""
    cut = -math.log10(threshold) if threshold < 1 else 0.0
    return sorted((r for r in results if r.log10p > cut), key=lambda r: r.log10p, reverse=True)


def distance_leads(hits: list[GWASResult], window: int = LOCUS_WINDOW) -> list[GWASResult]:
    """Keep the strongest hit, drop others within `window` bp of it, repeat. By distance, not LD."""
    leads: list[GWASResult] = []
    for r in sorted(hits, key=lambda r: r.log10p, reverse=True):
        if all(r.chrom != lead.chrom or abs(r.pos - lead.pos) > window for lead in leads):
            leads.append(r)
    return leads


_CHROM_ALIASES = {"X": 23, "Y": 24, "XY": 25, "PAR1": 25, "PAR2": 25, "MT": 26, "M": 26}
_CHROM_NAMES = {23: "X", 24: "Y", 25: "XY", 26: "MT"}


def chrom_rank(chrom: str) -> int:
    """Sort key: 1..22, X=23, Y=24, XY=25, MT=26, with or without 'chr'."""
    c = chrom.upper().removeprefix("CHR")
    return int(c) if c.isdigit() else _CHROM_ALIASES.get(c, 99)


def manhattan_layout(results: list[GWASResult]) -> tuple[list[GWASResult], list[float], dict[str, float]]:
    """Sorted results, one x per result with chromosomes side by side, and the tick position per chromosome."""
    ordered = sorted(results, key=lambda r: (chrom_rank(r.chrom), r.pos))
    spans: dict[int, list[int]] = {}
    for r in ordered:
        span = spans.setdefault(chrom_rank(r.chrom), [r.pos, r.pos])
        span[1] = r.pos
    gap = max(1.0, 0.01 * sum(hi - lo for lo, hi in spans.values()))
    offsets, ticks, at = {}, {}, 0.0
    for rank, (lo, hi) in spans.items():
        offsets[rank] = at - lo
        ticks[_CHROM_NAMES.get(rank, str(rank))] = at + (hi - lo) / 2
        at += hi - lo + gap
    return ordered, [r.pos + offsets[chrom_rank(r.chrom)] for r in ordered], ticks


def _pyplot():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("  WARNING: matplotlib is not installed, so no figures were drawn", file=sys.stderr)
        return None
    return plt


def manhattan_plot(results: list[GWASResult], output_path: Path) -> None:
    """Generate a Manhattan plot."""
    plt = _pyplot()
    if plt is None or not results:
        return
    ordered, xs, ticks = manhattan_layout(results)
    colours = ["#2166ac" if chrom_rank(r.chrom) % 2 else "#8a9bb0" for r in ordered]
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.scatter(xs, [r.log10p for r in ordered], c=colours, s=8, alpha=0.8, edgecolors="none")
    ax.axhline(y=-math.log10(GWS_THRESHOLD), color="#d32f2f", linestyle="--", linewidth=0.8, label="Genome-wide (P=5e-8)")
    ax.axhline(y=-math.log10(SUGGESTIVE_THRESHOLD), color="#ff9800", linestyle="--", linewidth=0.8, label="Suggestive (P=1e-5)")
    ax.set_xticks(list(ticks.values()))
    ax.set_xticklabels(list(ticks), fontsize=8)
    ax.set_xlabel("Chromosome")
    ax.set_ylabel("-log10(P)")
    ax.set_title("Manhattan Plot")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def qq_plot(results: list[GWASResult], output_path: Path, lambda_gc: float) -> None:
    """Generate a QQ plot with lambda GC annotation."""
    plt = _pyplot()
    observed = sorted((max(r.log10p, 0.0) for r in results), reverse=True)
    n = len(observed)
    if plt is None or n == 0:
        return
    expected = [-math.log10((i + 0.5) / n) for i in range(n)]
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.scatter(expected, observed, s=8, alpha=0.6, color="#2166ac", edgecolors="none")
    ax.plot([0, max(expected)], [0, max(expected)], "k--", linewidth=0.8)
    ax.set_xlabel("Expected -log10(P)")
    ax.set_ylabel("Observed -log10(P)")
    ax.set_title(f"QQ Plot (λGC = {lambda_gc:.3f})")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def result_warnings(results: list[GWASResult], lambda_gc: float, skipped: dict) -> list[str]:
    """Statements about the results that a reader needs next to the numbers."""
    out = []
    if lambda_gc > 1.1:
        out.append(
            f"Lambda GC is {lambda_gc:.3f}, above 1.1. Population structure or relatedness may be inflating the results; "
            "polygenicity can do the same in a large sample, and LD score regression (ldsc) can tell them apart."
        )
    if skipped["failed_or_missing"]:
        out.append(f"{skipped['failed_or_missing']} variant(s) have no result (the test failed or was NA) and are not counted as tested.")
    if skipped["other_tests"]:
        out.append(f"{skipped['other_tests']} row(s) of a non-additive test were left out.")
    if len(results) < 100_000:
        out.append(
            f"Only {len(results)} variants were tested. The 5e-8 threshold assumes about a million independent tests, "
            "and lambda GC is noisy with so few."
        )
    return out


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------
def generate_report(
    results: list[GWASResult],
    lead_variants: list[GWASResult],
    lambda_gc: float,
    qc_stats: dict,
    output_dir: Path,
    cmd_log: list[str],
    trait_name: str,
    trait_type: str,
    demo: bool,
    input_label: str,
    warnings: list[str] | None = None,
    repro_args: list | None = None,
    qc_params: QCParams | None = None,
    bgen_label: str | None = None,
) -> None:
    """Write report.md, result.json, tables/ and reproducibility/.

    `lead_variants` holds every genome-wide significant variant; the one-per-locus list is derived here.
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    warnings = list(warnings or [])
    loci = distance_leads(lead_variants)
    tables = output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)

    written = [tables / "gwas_results.tsv", tables / "genome_wide_significant.tsv", tables / "lead_variants.tsv"]
    for path, rows in zip(written, (results, lead_variants, loci)):
        _write_variants(rows, path)

    suggestive = sum(1 for r in results if r.log10p > -math.log10(SUGGESTIVE_THRESHOLD))
    top = sorted(results, key=lambda r: r.log10p, reverse=True)[:10]
    result = {
        "tool": "ClawBio GWAS Pipeline",
        "version": SKILL_VERSION,
        "method": "PLINK2 QC + REGENIE two-step regression" if qc_stats else "Summary of an existing REGENIE step 2 file",
        "references": ["Mbatchou et al. (2021) PMID 34017140", "Chang et al. (2015) PMID 25722852"],
        "timestamp": timestamp,
        "mode": "demo" if demo else "live" if qc_stats else "results-only",
        "input": input_label,
        "bgen": bgen_label,
        "trait": trait_name,
        "trait_type": trait_type,
        "effect_allele": "ALLELE1 (column A1 in the tables)",
        "effect_scale": "log odds ratio per effect allele" if trait_type == "bt" else "trait units per effect allele",
        "qc_summary": qc_stats,
        "qc_thresholds": vars(qc_params) if qc_params else None,
        "total_variants_tested": len(results),
        "lambda_gc": round(lambda_gc, 4),
        "gws_hits": len(lead_variants),
        "loci_by_distance": len(loci),
        "locus_window_bp": LOCUS_WINDOW,
        "suggestive_hits": suggestive,
        "top_10": [
            {"chrom": r.chrom, "pos": r.pos, "id": r.snp_id, "effect_allele": r.allele1, "other_allele": r.allele0,
             "a1freq": r.a1freq, "n": r.n, "beta": round(r.beta, 6), "se": round(r.se, 6),
             "log10p": round(r.log10p, 4), "p": r.p_text}
            for r in top
        ],
        "warnings": warnings,
        "disclaimer": DISCLAIMER,
    }
    result_path = output_dir / "result.json"
    result_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report_path = output_dir / "report.md"
    report_path.write_text(_report_text(result, loci, top, timestamp), encoding="utf-8")
    _write_reproducibility(output_dir, cmd_log, timestamp, repro_args, [report_path, result_path, *written], bool(qc_stats))


def _write_variants(results: list[GWASResult], path: Path) -> None:
    with open(path, "w", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        writer.writerow(["CHROM", "POS", "ID", "A0", "A1", "A1FREQ", "INFO", "N", "BETA", "SE", "CHISQ", "LOG10P", "P"])
        for r in results:
            writer.writerow([
                r.chrom, r.pos, r.snp_id, r.allele0, r.allele1, f"{r.a1freq:.6g}",
                "NA" if r.info is None else f"{r.info:g}", r.n,
                f"{r.beta:.6g}", f"{r.se:.6g}", f"{r.chisq:.6g}", f"{r.log10p:.6g}", r.p_text,
            ])


def _variant_table(rows: list[GWASResult], binary: bool) -> list[str]:
    head = "| CHR | POS | ID | Effect allele | Other | EAF | BETA | SE | P |" + (" OR (95% CI) |" if binary else "")
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        line = f"| {r.chrom} | {r.pos} | {r.snp_id} | {r.allele1} | {r.allele0} | {r.a1freq:.3f} | {r.beta:.4f} | {r.se:.4f} | {r.p_text} |"
        if binary:
            try:
                o, lo, hi = (math.exp(r.beta + z * r.se) for z in (0, -1.959964, 1.959964))
                line += f" {o:.2f} ({lo:.2f}-{hi:.2f}) |"
            except OverflowError:
                line += " not estimable |"
        lines.append(line)
    return lines + [""]


def _report_text(res: dict, loci: list[GWASResult], top: list[GWASResult], timestamp: str) -> str:
    binary = res["trait_type"] == "bt"
    qc = res["qc_summary"]
    modes = {
        "demo": "Demo (REGENIE's own simulated example data, not real people)",
        "live": "Live",
        "results-only": "Existing REGENIE results; no QC or association test was run here",
    }
    lines = [
        "# GWAS Report: PLINK2 QC + REGENIE association" if qc else "# GWAS Report: existing REGENIE results", "",
        f"**Generated**: {timestamp}",
        f"**Input**: {res['input']}" + (f" (step 2 variants from {res['bgen']})" if res["bgen"] else ""),
        f"**Trait**: {res['trait']} ({'binary' if binary else 'quantitative'})",
        f"**Mode**: {modes[res['mode']]}", "",
    ]
    if res["warnings"]:
        lines += ["## Read this first", ""] + [f"- {w}" for w in res["warnings"]] + [""]
    if qc:
        lines += ["## QC Summary", "",
                  f"- Variants before QC: {qc.get('variants_before', 'N/A')}",
                  f"- Variants after QC: {qc.get('variants_after', 'N/A')}",
                  f"- Samples before QC: {qc.get('samples_before', 'N/A')}",
                  f"- Samples after QC: {qc.get('samples_after', 'N/A')}"]
        if "samples_analysed" in qc:
            split = f" ({qc['cases']} cases, {qc['controls']} controls)" if "cases" in qc else ""
            lines.append(f"- Samples analysed (passed QC, with trait and covariates): {qc['samples_analysed']}{split}")
        lines.append("")
    lines += ["## Association Results Summary", "",
              f"- Total variants tested: {res['total_variants_tested']}",
              f"- Lambda GC: {res['lambda_gc']:.4f}",
              f"- Genome-wide significant variants (P < 5e-8): {res['gws_hits']}",
              f"- Loci among them (one lead per {LOCUS_WINDOW // 1000} kb either side): {res['loci_by_distance']}",
              f"- Suggestive (P < 1e-5): {res['suggestive_hits']}", "",
              f"BETA is the {res['effect_scale']}; the effect allele is REGENIE's ALLELE1.", ""]
    if loci:
        lines += ["## Lead Variants (P < 5e-8, one per locus by distance)", "", *_variant_table(loci, binary),
                  "Loci are separated by distance, not LD. Two signals closer than the window count as one, and long-range LD "
                  "(such as the MHC) can count as several.", ""]
    else:
        lines += ["## Top Variants (none reaches P < 5e-8)", "", *_variant_table(top, binary),
                  "None of these is an established association.", ""]
    lines += ["## Methodology", ""]
    if qc:
        t = res["qc_thresholds"]
        if t:
            where = "tested in controls only" if binary else "tested in all samples"
            lines.append(f"PLINK2 removed variants with missingness above {t['geno']}, minor allele frequency below {t['maf']} or "
                         f"Hardy-Weinberg P below {t['hwe']} ({where}), and samples with missingness above {t['mind']}. ")
        if res["bgen"]:
            lines.append("The variant filters were applied to the PLINK genotypes used in step 1. The BGEN variants tested in step 2 were "
                         "restricted to the samples that passed QC, but not filtered for missingness, frequency, "
                         "Hardy-Weinberg or imputation quality; use the A1FREQ and INFO columns. ")
        lines.append("REGENIE step 1 fits a whole-genome ridge regression on the LD-pruned variants with leave-one-chromosome-out "
                     "predictions; step 2 tests each variant given those predictions (Mbatchou et al. 2021).")
        if binary:
            lines.append("Firth logistic regression with the fast approximation was used for binary-trait tests with P < 0.01.")
        lines += ["", "Not done: sex check, heterozygosity outliers, relatedness filtering, ancestry principal components. "
                  "Anderson et al. (2010) describe each; do them before relying on the result."]
    else:
        lines.append("The REGENIE file was read as given. Its QC, covariates and sample are unknown to this report.")
    lines += ["", "---", "", f"*{DISCLAIMER}*", ""]
    return "\n".join(lines)


def _tool_version(name: str) -> str | None:
    path = _find_binary(name)
    if not path:
        return None
    try:
        return subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None


def _write_reproducibility(output_dir: Path, cmd_log: list[str], timestamp: str, repro_args: list | None,
                           outputs: list[Path], used_binaries: bool) -> None:
    repro_dir = output_dir / "reproducibility"
    repro_dir.mkdir(exist_ok=True)
    if repro_args is None:
        commands = repro_dir / "commands.sh"
        commands.write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    else:
        commands = write_portable_commands_sh(
            output_dir,
            ReproCommand(script_path=Path("skills/gwas-pipeline/gwas_pipeline.py"),
                         args=[*repro_args, "--output", ReproPath(output_dir, "output_dir")]),
            repo_root=_PROJECT_ROOT,
        )
    if cmd_log:
        with open(commands, "a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n# The PLINK2 and REGENIE commands, as run on the original machine:\n"
                     + "".join(f"# {c}\n" for c in cmd_log))
    versions = {"python": sys.version, "generated": timestamp}
    if used_binaries:
        versions |= {name: _tool_version(name) for name in ("plink2", "regenie")}
    (repro_dir / "software_versions.json").write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")
    write_environment_yml(output_dir, env_name="clawbio-gwas", pip_deps=["matplotlib>=3.7"],
                          conda_deps=["plink2", "regenie"] if used_binaries else None,
                          channels=["conda-forge", "bioconda"])
    write_checksums(outputs, output_dir, anchor=output_dir)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def _finish(results, skipped, output_dir: Path, warnings: list[str], qc_stats: dict, **report) -> dict:
    """Plots, tables and report for a parsed REGENIE result."""
    if not results:
        raise PipelineError("REGENIE gave no usable association result, so there is nothing to report.")
    lambda_gc = compute_lambda_gc(results)
    hits = extract_lead_variants(results)
    warnings = warnings + result_warnings(results, lambda_gc, skipped)
    figures = output_dir / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    manhattan_plot(results, figures / "manhattan.png")
    qq_plot(results, figures / "qq_plot.png", lambda_gc)
    generate_report(results, hits, lambda_gc, qc_stats, output_dir, warnings=warnings, **report)
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    print(f"[GWAS] Report written to: {output_dir / 'report.md'}")
    return {
        "total_variants": len(results), "lambda_gc": lambda_gc, "gws_hits": len(hits),
        "loci": len(distance_leads(hits)), "output_dir": str(output_dir),
    }


def run_pipeline(
    bed_prefix: Path,
    bgen_file: Path | None,
    pheno_file: Path,
    covar_file: Path | None,
    trait_type: str,
    trait_name: str,
    output_dir: Path,
    qc_params: QCParams,
    step1_bsize: int = 100,
    step2_bsize: int = 200,
    demo: bool = False,
    sample_file: Path | None = None,
    minus9_is_value: bool = False,
) -> dict:
    """Run the full GWAS pipeline: QC -> Step 1 -> Step 2 -> Post-GWAS."""
    bed_prefix = normalise_bed_prefix(Path(bed_prefix)).resolve()
    pheno_file, output_dir = Path(pheno_file).resolve(), Path(output_dir).resolve()
    bgen_file, covar_file, sample_file = (Path(f).resolve() if f else None for f in (bgen_file, covar_file, sample_file))
    if bgen_file and not sample_file and bgen_file.with_suffix(".sample").exists():
        sample_file = bgen_file.with_suffix(".sample")
    if sample_file and not sample_file.exists():
        raise PipelineError(f"Input file(s) not found: {sample_file}")

    info = check_inputs(bed_prefix, bgen_file, pheno_file, covar_file, trait_type, trait_name, minus9_is_value)
    plink2, regenie = _require_binaries()
    cmd_log: list[str] = []
    output_dir.mkdir(parents=True, exist_ok=True)

    print("[GWAS] Phase 1: Genotype QC (PLINK2)")
    qc_prefix, prune_in = run_qc(plink2, bed_prefix, output_dir, qc_params, cmd_log,
                                 controls=info.controls, set_missing_ids=info.missing_ids)
    qc_stats = count_qc(bed_prefix, qc_prefix, prune_in)
    qc_stats |= count_analysed(info, _read_ids(_with_ext(qc_prefix, ".fam")), trait_type)

    print("[GWAS] Phase 2: REGENIE Step 1 (whole-genome regression)")
    pred_list = run_step1(
        regenie, qc_prefix, pheno_file, covar_file,
        trait_type, trait_name, prune_in, output_dir, step1_bsize, cmd_log, cc12=info.cc12,
    )

    print("[GWAS] Phase 3: REGENIE Step 2 (association testing)")
    result_file = run_step2(
        regenie, qc_prefix, bgen_file, pheno_file, covar_file, trait_type, trait_name, pred_list,
        output_dir, step2_bsize, cmd_log, cc12=info.cc12, sample_file=sample_file,
    )

    print("[GWAS] Phase 4: Post-GWAS processing")
    results, skipped = read_regenie(result_file)
    repro: list = ["--demo"]
    if not demo:
        repro = ["--bed", ReproPath(bed_prefix), "--pheno", ReproPath(pheno_file)]
        for flag, value in (("--covar", covar_file), ("--bgen", bgen_file), ("--sample", sample_file)):
            if value:
                repro += [flag, ReproPath(value)]
        repro += ["--trait-type", trait_type, "--trait", trait_name]
        repro += ["--minus9-is-value"] if minus9_is_value else []
    for flag in ("geno", "mind", "maf", "hwe"):
        repro += [f"--{flag}", str(getattr(qc_params, flag))]
    return _finish(
        results, skipped, output_dir, info.warnings, qc_stats, cmd_log=cmd_log, trait_name=trait_name,
        trait_type=trait_type, demo=demo, input_label=bed_prefix.name, repro_args=repro, qc_params=qc_params,
        bgen_label=bgen_file.name if bgen_file else None,
    )


def summarise_results(result_file: Path, trait_type: str, trait_name: str, output_dir: Path) -> dict:
    """Report on a finished REGENIE step 2 file."""
    result_file, output_dir = Path(result_file).resolve(), Path(output_dir).resolve()
    if not result_file.exists():
        raise PipelineError(f"Input file(s) not found: {result_file}")
    results, skipped = read_regenie(result_file)
    return _finish(
        results, skipped, output_dir, [], {}, cmd_log=[], trait_name=trait_name, trait_type=trait_type, demo=False,
        input_label=result_file.name,
        repro_args=["--input", ReproPath(result_file), "--trait-type", trait_type, "--trait", trait_name],
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="GWAS Pipeline: PLINK2 QC + REGENIE association")
    parser.add_argument("--input", type=str, help="A REGENIE step 2 file (.regenie or .regenie.gz) to report on, or a PLINK BED prefix")
    parser.add_argument("--bed", type=str, help="PLINK BED prefix (with or without .bed)")
    parser.add_argument("--bgen", type=str, help="BGEN file for Step 2 (optional)")
    parser.add_argument("--sample", type=str, help="Sample file for --bgen (default: same name with .sample, if there)")
    parser.add_argument("--pheno", type=str, help="Phenotype file (FID IID trait columns, missing = NA)")
    parser.add_argument("--covar", type=str, help="Covariate file (FID IID numeric covariate columns)")
    parser.add_argument("--trait-type", choices=["bt", "qt"], default="bt", help="bt=binary (default), qt=quantitative")
    parser.add_argument("--trait", type=str, default="Y1", help="Phenotype column name (default Y1)")
    parser.add_argument("--output", type=str, required=True, help="Output directory")
    parser.add_argument("--demo", action="store_true", help="Run with REGENIE example data")
    parser.add_argument("--geno", type=float, default=0.02, help="Variant missingness threshold")
    parser.add_argument("--mind", type=float, default=0.02, help="Sample missingness threshold")
    parser.add_argument("--maf", type=float, default=0.01, help="Minor allele frequency threshold")
    parser.add_argument("--hwe", type=float, default=1e-6, help="HWE p-value threshold (controls only for a binary trait)")
    parser.add_argument("--minus9-is-value", action="store_true", help="-9 is a real measurement, not a missing value")
    args = parser.parse_args(argv)
    for name, top in (("geno", 1.0), ("mind", 1.0), ("maf", 0.5), ("hwe", 1.0)):
        if not 0 <= getattr(args, name) <= top:
            parser.error(f"--{name} must be between 0 and {top:g}, got {getattr(args, name)}")
    return args


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    output_dir = Path(args.output)
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"WARNING: Output directory '{output_dir}' is not empty.", file=sys.stderr)
    try:
        if args.input and ".regenie" in Path(args.input).suffixes and not args.demo:
            summary = summarise_results(Path(args.input), args.trait_type, args.trait, output_dir)
        else:
            data = SCRIPT_DIR / "example_data"
            if args.demo:
                bed, bgen, pheno, covar, trait_type, trait = (
                    data / "example", data / "example.bgen", data / "phenotype_bin.txt", data / "covariates.txt", "bt", "Y1")
            else:
                bed, bgen, pheno, covar, trait_type, trait = (
                    args.bed or args.input, args.bgen, args.pheno, args.covar, args.trait_type, args.trait)
                if not bed or not pheno:
                    raise PipelineError("Give --bed and --pheno, or --input FILE.regenie, or --demo.")
            print(f"[GWAS] Starting pipeline ({'demo' if args.demo else 'live'} mode), trait {trait} ({trait_type})")
            summary = run_pipeline(
                bed_prefix=Path(bed), bgen_file=bgen, pheno_file=pheno, covar_file=covar,
                trait_type=trait_type, trait_name=trait, output_dir=output_dir,
                qc_params=QCParams(geno=args.geno, mind=args.mind, maf=args.maf, hwe=args.hwe),
                demo=args.demo, sample_file=None if args.demo else args.sample, minus9_is_value=args.minus9_is_value,
            )
    except (PipelineError, OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"[GWAS] Complete: {summary['total_variants']} variants tested, λGC={summary['lambda_gc']:.4f}, "
          f"{summary['gws_hits']} variants with P < 5e-8 in {summary['loci']} loci")
    return 0


if __name__ == "__main__":
    sys.exit(main())
