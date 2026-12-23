#!/usr/bin/env python3
"""Compute organ-specific biological age from Olink proteomic data.

Implements the organ aging clocks from Goeminne et al. (2025) Cell Metabolism.
Coefficients are downloaded at runtime from the organAging GitHub repository.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)
from clawbio.common.textio import write_text_lf  # noqa: E402


DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

CITATION = (
    "Goeminne LJE, Vladimirova A, Eames A, Tyshkovskiy A, Argentieri MA, "
    "Ying K, Moqri M, Gladyshev VN (2025). Plasma protein-based organ-specific "
    "aging and mortality models unveil diseases as accelerated aging of organismal "
    "systems. Cell Metabolism 37(1):205-222.e6. "
    "DOI: 10.1016/j.cmet.2024.10.005"
)

# Pinned to organAging commit 5147b03 for reproducibility.
# To update: change this SHA and clear the local cache (~/.cache/clawbio/proteomics-clock/).
ORGANAGING_COMMIT = "5147b0301ec7f4abdb10ef650d04f47454ddc8fd"
GITHUB_RAW_BASE = (
    f"https://raw.githubusercontent.com/ludgergoeminne/organAging/{ORGANAGING_COMMIT}/data/output_Python"
)

ORGAN_PROTEINS_URL = f"{GITHUB_RAW_BASE}/GTEx_4x_FC_genes.json"

COEF_URL_TEMPLATES = {
    "gen1": f"{GITHUB_RAW_BASE}/instance_0/chronological_models/{{organ}}_coefs_GTEx_4x_FC.csv",
    "gen2": f"{GITHUB_RAW_BASE}/instance_0/mortality_based_models/{{organ}}_mortality_coefs_GTEx_4x_FC.csv",
}

# Gompertz conversion constants (from organAging README)
GOMPERTZ_INTERCEPT = -9.94613787413831
GOMPERTZ_SLOPE = 0.0897860500778604
GOMPERTZ_AVG_HAZARD = -4.801912

ALL_ORGANS = [
    "Adipose", "Adrenal", "Artery", "Brain", "Conventional", "Esophagus",
    "Female", "Heart", "Immune", "Intestine", "Kidney", "Liver", "Lung",
    "Male", "Multi-organ", "Muscle", "Organismal", "Pancreas", "Pituitary",
    "Salivary", "Skin", "Stomach", "Thyroid",
]

# Bladder has 0 proteins — always excluded
DEFAULT_ORGANS = list(ALL_ORGANS)


def _cache_dir() -> Path:
    base = os.environ.get("CLAWBIO_CACHE")
    if base:
        d = Path(base) / "proteomics-clock"
    else:
        d = Path.home() / ".cache" / "clawbio" / "proteomics-clock"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def _checksum_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".sha256")


def _get_skill_data_dir() -> Path:
    return Path(__file__).resolve().parent / "data"


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------


def is_synthetic_demo(path: Path) -> bool:
    """True for the bundled random table, under any name."""
    return _sha256(path) == _sha256(_get_skill_data_dir() / "demo_olink_npx.csv.gz")


def parse_organ_list(organs: str | None) -> list[str]:
    if organs is None:
        return list(DEFAULT_ORGANS)
    values = [item.strip() for item in organs.split(",") if item.strip()]
    if not values:
        raise ValueError("Organ list is empty")
    known = {organ.casefold(): organ for organ in ALL_ORGANS}
    unknown = [value for value in values if value.casefold() not in known]
    if unknown:
        raise ValueError(
            f"No clock for: {', '.join(unknown)}. Available: {', '.join(ALL_ORGANS)}. "
            "(Bladder exists in the source data but has no proteins.)"
        )
    return list(dict.fromkeys(known[value.casefold()] for value in values))


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_input(path: Path) -> pd.DataFrame:
    suffixes = [s.lower() for s in path.suffixes]
    if suffixes[-2:] == [".csv", ".gz"]:
        return pd.read_csv(path, compression="gzip")
    if suffixes[-2:] == [".tsv", ".gz"]:
        return pd.read_csv(path, sep="\t", compression="gzip")
    if suffixes and suffixes[-1] == ".csv":
        return pd.read_csv(path)
    if suffixes and suffixes[-1] == ".tsv":
        return pd.read_csv(path, sep="\t")
    raise ValueError(
        f"Unsupported format: {path.name}. Use .csv, .tsv, .csv.gz, or .tsv.gz"
    )


NOT_PROTEINS = {"sample_id", "sampleid", "age", "sex", "gender", "female", "bmi", "day", "batch", "plate"}


def assess_input_npx_scale(df: pd.DataFrame) -> list[str]:
    """Return warnings when the protein values are not on the scale the clocks were trained on.

    Olink Explore NPX is centred per plate at a median of 0 (olink.com/faq/data-normalization), and
    the gen1 intercepts (56.1 to 58.5) sit at the UK Biobank mean age of 57.29, which requires training
    NPX averaging about 0. So values near 0 are right, and an offset adds years to every sample.
    The cut-offs 1.5 and 100 are this skill's own, not published ones.
    """
    protein_cols = [
        col
        for col in df.columns
        if str(col).casefold() not in NOT_PROTEINS and pd.api.types.is_numeric_dtype(df[col])
    ]
    if not protein_cols:
        return ["No numeric protein columns were detected."]

    values = df[protein_cols].to_numpy(dtype=float)
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return ["No finite protein values could be parsed."]
    if float(np.quantile(np.abs(finite), 0.95)) > 100:
        return [
            "The protein values are unusually large for Olink NPX. "
            "Please confirm the input is not raw intensity data."
        ]

    warnings: list[str] = []
    centre = float(np.median(finite))
    if abs(centre) > 1.5:
        warnings.append(
            f"The values are not centred near 0 (median {centre:.2f}). Olink Explore NPX, which the clocks "
            "were trained on, is. The offset shifts every predicted age, so do not read these as ages; "
            "at most compare samples within this file."
        )
    if len(df) >= 5 and len(protein_cols) >= 3:
        complete = df[protein_cols].dropna(axis=1)
        sd = complete.std(ddof=1)
        if complete.shape[1] >= 3 and (complete.mean().abs() < 0.02).all() and any(
            ((sd * scale - 1).abs() < 0.01).all() for scale in (1.0, np.sqrt((len(df) - 1) / len(df)))
        ):
            warnings.append(
                "Every protein has mean 0 and SD 1, so these look like z-scores, not NPX. Multiply each "
                "protein by its NPX standard deviation (Table S3 of the paper) first."
            )
    return warnings


def validate_proteins(df: pd.DataFrame, coefficients: dict[str, dict[str, float]]) -> None:
    """Stop on tables that cannot give a real prediction."""
    lowered = {str(col).casefold() for col in df.columns}
    if "npx" in lowered and lowered & {"assay", "olinkid"}:
        raise ValueError(
            "This is a long format Olink export (one row per sample and assay). Pivot it to one row per "
            "sample first, for example df.pivot_table(index='SampleID', columns='Assay', values='NPX'), "
            "and name the first column sample_id"
        )
    model = {name for coefs in coefficients.values() for name in coefs if name != "Intercept"}
    present = [col for col in df.columns if col in model]
    if not present:
        raise ValueError(
            "None of the proteins in the requested clocks is a column of this file. Columns must be gene "
            "symbols such as NPPB, not OlinkIDs or UniProt accessions"
        )
    text = [col for col in present if not pd.api.types.is_numeric_dtype(df[col])]
    if text:
        raise ValueError(f"Protein columns must be numeric; these hold text: {', '.join(map(str, text[:5]))}")
    infinite = [col for col in present if np.isinf(df[col].to_numpy(dtype=float)).any()]
    if infinite:
        raise ValueError(f"Protein columns hold infinite values: {', '.join(map(str, infinite[:5]))}")
    repeated = [col for col in present if f"{col}.1" in df.columns]
    if repeated:
        raise ValueError(f"Protein columns appear more than once: {', '.join(map(str, repeated[:5]))}")


# ---------------------------------------------------------------------------
# Coefficient downloading and caching
# ---------------------------------------------------------------------------


def _download_text(url: str, cache_name: str) -> str:
    """Return the file at url as UTF-8 text, caching the exact bytes served.

    Bytes, not text mode: on Windows, text mode wrote the organAging files' CRLF
    line endings as CR CR LF, which read back as a blank line after every row.
    """
    cached = _cache_dir() / cache_name
    checksum_file = _checksum_path(cached)
    if cached.exists():
        if checksum_file.exists():
            expected = checksum_file.read_text(encoding="utf-8").strip()
            actual = _sha256(cached)
            if expected and expected != actual:
                raise RuntimeError(
                    f"Checksum mismatch for cached download {cached.name}: "
                    f"expected {expected}, got {actual}"
                )
        return cached.read_bytes().decode("utf-8")
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    cached.write_bytes(resp.content)
    write_text_lf(checksum_file, hashlib.sha256(resp.content).hexdigest() + "\n")
    return resp.content.decode("utf-8")


def download_organ_proteins() -> dict[str, list[str]]:
    text = _download_text(ORGAN_PROTEINS_URL, "GTEx_4x_FC_genes.json")
    return json.loads(text)


def download_coefficients(
    organs: list[str], generation: str, fold: int = 1
) -> dict[str, dict[str, float]]:
    """Download and parse coefficients for the given organs and generation.

    Returns {organ: {protein_or_Intercept: coefficient}}.
    """
    gens = ["gen1", "gen2"] if generation == "both" else [generation]
    result: dict[str, dict[str, float]] = {}

    for gen in gens:
        url_template = COEF_URL_TEMPLATES[gen]
        for organ in organs:
            key = f"{organ}_{gen}"
            cache_name = f"{organ}_{gen}_fold{fold}.csv"
            url = url_template.format(organ=organ)

            try:
                text = _download_text(url, cache_name)
            except requests.RequestException as exc:
                raise RuntimeError(
                    f"Could not download the {organ} {gen} coefficients ({type(exc).__name__}) and they are "
                    f"not in the cache {_cache_dir()}. No organ age was computed. Rerun with access to "
                    "raw.githubusercontent.com, or set CLAWBIO_CACHE to a folder that has them."
                ) from exc

            reader = csv.reader(io.StringIO(text))
            header = next(reader)
            # A blank line is not a fold row; counting one would shift every fold after it.
            rows = [row for row in reader if row]

            if fold < 1:
                raise ValueError("fold must be a positive 1-based index")
            if fold > len(rows):
                raise ValueError(
                    f"Requested fold {fold} for {organ} {gen}, but the coefficient "
                    f"file only has {len(rows)} fold rows."
                )

            fold_idx = fold - 1

            row = rows[fold_idx]
            coefs = {}
            for col_name, val in zip(header, row):
                try:
                    coefs[col_name] = float(val)
                except ValueError:
                    continue

            # Without a protein weight every prediction for this organ would be NaN, with no warning.
            if not any(name != "Intercept" for name in coefs):
                raise ValueError(
                    f"{organ} {gen} fold {fold} has no numeric protein coefficients in "
                    f"{cache_name}. Delete that file from the proteomics-clock cache to "
                    "download it again."
                )

            result[key] = coefs

    return result


# ---------------------------------------------------------------------------
# Prediction
# ---------------------------------------------------------------------------


def predict_organ_ages(
    df: pd.DataFrame,
    coefficients: dict[str, dict[str, float]],
    organs: list[str],
    generation: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Predict organ ages for given generation.

    Returns (predictions_df, missing_proteins_df).
    """
    predictions = pd.DataFrame({"sample_id": df["sample_id"] if "sample_id" in df.columns else range(len(df))})
    missing_rows: list[dict[str, str]] = []

    for organ in organs:
        key = f"{organ}_{generation}"
        if key in coefficients:
            coefs = coefficients[key]
        elif organ in coefficients:
            coefs = coefficients[organ]
        else:
            continue
        intercept = coefs.get("Intercept", 0.0) if generation == "gen1" else 0.0
        protein_coefs = {k: v for k, v in coefs.items() if k != "Intercept"}

        available = [p for p in protein_coefs if p in df.columns]
        missing = [p for p in protein_coefs if p not in df.columns]

        for protein in missing:
            missing_rows.append({"organ": organ, "protein": protein, "generation": generation})

        # Only proteins with a weight are evidence; without one the sum is just the cohort mean age.
        weighted = [p for p in available if protein_coefs[p] != 0]
        if not weighted:
            predictions[organ] = np.nan
            continue

        vals = df[weighted].to_numpy(dtype=float)
        weights = np.array([protein_coefs[p] for p in weighted])
        # A missing value is ignored, as the organAging README describes, not spread to the sample.
        totals = intercept + np.nan_to_num(vals, nan=0.0) @ weights
        predictions[organ] = np.where(np.isnan(vals).all(axis=1), np.nan, totals)

    missing_df = pd.DataFrame(missing_rows, columns=["organ", "protein", "generation"])
    return predictions, missing_df


def model_coverage(
    df: pd.DataFrame, coefficients: dict[str, dict[str, float]], organs: list[str], generations: list[str]
) -> pd.DataFrame:
    """How much of each clock was measured, counting only proteins with a nonzero weight."""
    rows = []
    for generation in generations:
        for organ in organs:
            coefs = coefficients.get(f"{organ}_{generation}")
            if coefs is None:
                continue
            weighted = [p for p, v in coefs.items() if p != "Intercept" and v != 0]
            present = [p for p in weighted if p in df.columns]
            rows.append({
                "organ": organ,
                "generation": generation,
                "n_weighted_proteins": len(weighted),
                "n_measured": len(present),
                "coverage_percent": round(100 * len(present) / len(weighted), 1) if weighted else 0.0,
                "n_missing_values": int(df[present].isna().to_numpy().sum()) if present else 0,
            })
    return pd.DataFrame(rows)


def coverage_warnings(coverage: pd.DataFrame) -> list[str]:
    out = []
    none = coverage[coverage["n_measured"] == 0]
    if not none.empty:
        names = [f"{row.organ} {row.generation}" for row in none.itertuples()]
        out.append(f"No prediction, because none of the clock's weighted proteins is in the file: {', '.join(names)}.")
    for row in coverage.itertuples():
        if 0 < row.n_measured and row.coverage_percent < 50:
            out.append(
                f"{row.organ} {row.generation} used {row.n_measured} of {row.n_weighted_proteins} weighted proteins "
                f"({row.coverage_percent:.0f}%). The result is pulled towards the training mean of about 57 years; "
                "do not report it as this organ's age."
            )
    gaps = coverage.groupby("organ")["n_missing_values"].max()
    gaps = gaps[gaps > 0]
    if not gaps.empty:
        out.append(
            "Some samples have missing values for clock proteins, which were ignored: "
            + ", ".join(f"{organ} {n} missing value(s)" for organ, n in gaps.items()) + "."
        )
    return out


def age_gaps(df: pd.DataFrame, predictions: pd.DataFrame, generation: str, age_column: str) -> pd.DataFrame:
    """Predicted minus calendar age, and the residual after regressing predicted age on calendar age.

    The residual is what organAging's Example_Script.R calls the age deviation. A regression needs a
    cohort, so it is left blank below 10 samples (this skill's own minimum).
    """
    age = pd.to_numeric(df[age_column], errors="coerce").to_numpy(dtype=float)
    parts = []
    for organ in predictions.columns.drop("sample_id"):
        predicted = predictions[organ].to_numpy(dtype=float)
        ok = np.isfinite(age) & np.isfinite(predicted)
        if not ok.any():
            continue
        residual = np.full(len(age), np.nan)
        if ok.sum() >= 10 and np.unique(age[ok]).size > 1:
            slope, intercept = np.polyfit(age[ok], predicted[ok], 1)
            residual = predicted - (slope * age + intercept)
        parts.append(pd.DataFrame({
            "sample_id": predictions["sample_id"], "organ": organ, "generation": generation, "age": age,
            "predicted_years": predicted, "gap_years": predicted - age, "residual_years": residual,
        }))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def mortality_to_years(hazard_values: np.ndarray) -> np.ndarray:
    """Invert the Gompertz fit so a relative log hazard of 0 maps to the cohort mean age (57.29 y).

    Not the organAging README formula, (-avg + x)/slope - intercept: that is not the inverse and adds 6.13 y.
    """
    return (GOMPERTZ_AVG_HAZARD + hazard_values - GOMPERTZ_INTERCEPT) / GOMPERTZ_SLOPE


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------


def plot_organ_distributions(
    predictions: pd.DataFrame, outpath: Path, ylabel: str = "Predicted biological age (years)"
) -> None:
    numeric = predictions.select_dtypes(include=["number"])
    numeric = numeric.dropna(axis=1, how="all")
    if numeric.empty:
        return
    fig, ax = plt.subplots(figsize=(max(8, 0.8 * len(numeric.columns)), 6))
    ax.boxplot(
        [numeric[col].dropna().values for col in numeric.columns],
        tick_labels=numeric.columns,
    )
    ax.set_xticklabels(numeric.columns, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel(ylabel)
    ax.set_title("Organ-Specific Proteomic Age Predictions")
    plt.tight_layout()
    plt.savefig(outpath, dpi=180)
    plt.close()


def plot_organ_correlation(predictions: pd.DataFrame, outpath: Path) -> None:
    import seaborn as sns
    numeric = predictions.select_dtypes(include=["number"]).dropna(axis=1, how="all")
    if numeric.shape[1] < 2:
        return
    corr = numeric.corr("pearson")
    fig, ax = plt.subplots(figsize=(max(6, 0.5 * len(corr.columns)), max(5, 0.4 * len(corr.columns))))
    sns.heatmap(corr, vmin=-1, vmax=1, cmap="RdBu_r", annot=corr.shape[0] <= 12, fmt=".2f", ax=ax)
    ax.set_title("Organ Clock Correlation (Pearson)")
    plt.tight_layout()
    plt.savefig(outpath, dpi=180)
    plt.close()


def plot_organ_heatmap(predictions: pd.DataFrame, sample_ids: pd.Series, outpath: Path) -> None:
    import seaborn as sns
    numeric = predictions.select_dtypes(include=["number"]).dropna(axis=1, how="all")
    if numeric.empty:
        return
    fig, ax = plt.subplots(figsize=(max(8, 0.6 * len(numeric.columns)), max(4, 0.3 * len(numeric))))
    sns.heatmap(numeric.values, xticklabels=numeric.columns, yticklabels=sample_ids.values,
                cmap="YlOrRd", ax=ax)
    ax.set_title("Biological Age by Organ and Sample")
    ax.set_xlabel("Organ Clock")
    ax.set_ylabel("Sample")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.yticks(fontsize=7)
    plt.tight_layout()
    plt.savefig(outpath, dpi=180)
    plt.close()


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------


def write_reproducibility(output_dir: Path, command_args: list) -> None:
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/proteomics-clock/proteomics_clock.py"),
            args=command_args,
            comment="Replay this ClawBio proteomics-clock run",
        ),
        repo_root=_PROJECT_ROOT,
    )
    write_environment_yml(
        output_dir,
        "clawbio-proteomics-clock",
        pip_deps=["pandas>=2.0", "numpy>=1.24", "matplotlib>=3.7", "seaborn>=0.12", "requests>=2.28"],
    )
    artifacts = [output_dir / "report.md", output_dir / "result.json"]
    for subdir in ("tables", "figures"):
        artifacts.extend(sorted((output_dir / subdir).glob("*")))
    write_checksums(artifacts, output_dir, anchor=output_dir)


def write_report(
    output_dir: Path,
    input_desc: str,
    organs: list[str],
    generation: str,
    fold: int,
    input_warnings: list[str],
    gen1_preds: pd.DataFrame | None,
    gen2_preds: pd.DataFrame | None,
    missing_df: pd.DataFrame,
    metadata_json: dict,
    coverage: pd.DataFrame,
    run_warnings: list[str],
    synthetic: bool = False,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    n_samples = gen1_preds.shape[0] if gen1_preds is not None else (gen2_preds.shape[0] if gen2_preds is not None else 0)

    summary_rows = []
    for preds, gen_label in [(gen1_preds, "gen1"), (gen2_preds, "gen2")]:
        if preds is None:
            continue
        for col in preds.columns:
            if col == "sample_id":
                continue
            series = pd.to_numeric(preds[col], errors="coerce")
            valid = series.dropna()
            if valid.empty:
                continue
            unit = "years" if gen_label == "gen1" or metadata_json["convert_mortality_to_years"] else "log hazard"
            row = coverage[(coverage["organ"] == col) & (coverage["generation"] == gen_label)].iloc[0]
            spread = f"{valid.std(ddof=1):.2f}" if len(valid) > 1 else "n/a"
            summary_rows.append(
                f"| {col} | {gen_label} | {unit} | {row['n_measured']}/{row['n_weighted_proteins']} | "
                f"{valid.count()} | {valid.mean():.2f} | {spread} |"
            )

    summary_block = "\n".join(summary_rows) if summary_rows else "| (none) | - | - | - | 0 | n/a | n/a |"

    missing_counts = {}
    if not missing_df.empty:
        for (organ, gen), group in missing_df.groupby(["organ", "generation"]):
            missing_counts[f"{organ} ({gen})"] = len(group)
    missing_block = (
        "No missing proteins were detected."
        if not missing_counts
        else "\n".join([f"- {k}: {v} missing" for k, v in sorted(missing_counts.items())])
    )
    sanity_block = (
        "- No obvious unit issues detected."
        if not input_warnings
        else "\n".join([f"- {warning}" for warning in input_warnings])
    )

    gen2_note = (
        ", converted to years via the Gompertz fit (hazard 0 = 57.29 years)"
        if metadata_json["convert_mortality_to_years"] else ", left as a relative log hazard"
    )
    notes = ""
    if synthetic:
        notes += (
            "## Synthetic demo\n\nThis input is random numbers with real protein names. The ages below show "
            "that the software runs and mean nothing biologically.\n\n"
        )
    if run_warnings:
        notes += "## Warnings\n\n" + "\n".join(f"- {item}" for item in run_warnings) + "\n\n"
    prediction_files = "\n".join(
        f"- {label} predictions: `tables/predictions_{label.lower()}.csv`"
        for label, preds in (("Gen1", gen1_preds), ("Gen2", gen2_preds)) if preds is not None
    )
    if (output_dir / "tables" / "age_gap.csv").exists():
        prediction_files += "\n- Predicted minus calendar age, and age-adjusted residual: `tables/age_gap.csv`"

    report = f"""# ClawBio Proteomics Clock Report

**Date**: {now}
**Input**: `{input_desc}`
**Samples**: {n_samples}
**Organs requested**: {", ".join(organs)}
**Generation**: {generation}
**Fold**: {fold}

## Method

Organ-specific proteomic aging clocks from Goeminne et al. (2025).
Predictions are computed as weighted sums of Olink NPX protein values
using elastic net coefficients trained on UK Biobank data.

- **Gen1 (chronological)**: predicted age = intercept + sum(NPX_i * coef_i)
- **Gen2 (mortality-based)**: predicted log-hazard = sum(NPX_i * coef_i){gen2_note}

"Proteins used" counts proteins with a nonzero weight that are in the input.

{notes}## Outputs

{prediction_files}
- Coverage: `tables/coverage.csv`
- Summary: `tables/prediction_summary.csv`
- Missing proteins: `tables/missing_proteins.csv`
- Metadata: `tables/clock_metadata.json`

## Prediction Summary

| Organ | Generation | Unit | Proteins used | N | Mean | Std |
|---|---|---|---:|---:|---:|---:|
{summary_block}

## Missing Proteins

{missing_block}

## Input Sanity

{sanity_block}

## Reproducibility

- Commands: `reproducibility/commands.sh`
- Environment: `reproducibility/environment.yml`
- Checksums: `reproducibility/checksums.sha256`

## Citation

{CITATION}

## Disclaimer

{DISCLAIMER}
"""
    write_text_lf(output_dir / "report.md", report)


# ---------------------------------------------------------------------------
# Main analysis pipeline
# ---------------------------------------------------------------------------


def run_analysis(
    output_dir: Path,
    organs: list[str],
    generation: str,
    fold: int,
    convert_mortality_to_years: bool,
    age_column: str | None,
    verbose: bool,
    input_path: Path | None = None,
) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory '{output_dir}' is not empty. "
            "Choose a new --output path to avoid overwriting."
        )

    if input_path is None or not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if verbose:
        print(f"Loading input: {input_path}")
    df = load_input(input_path)
    if df.empty:
        raise ValueError("Input data is empty")
    if "sample_id" not in df.columns:
        for col in df.columns:
            if str(col).casefold().replace("_", "").replace(" ", "") == "sampleid":
                df = df.rename(columns={col: "sample_id"})
                break
    input_warnings = assess_input_npx_scale(df)

    if verbose:
        print(f"Downloading coefficients for {len(organs)} organs, generation={generation}, fold={fold}")
    coefficients = download_coefficients(organs, generation, fold)
    if not coefficients:
        raise RuntimeError("No coefficients could be downloaded. Check network and organ names.")

    validate_proteins(df, coefficients)
    generations = ["gen1", "gen2"] if generation == "both" else [generation]
    coverage = model_coverage(df, coefficients, organs, generations)
    run_warnings = [*input_warnings, *coverage_warnings(coverage)]
    synthetic = is_synthetic_demo(input_path)

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)

    gen1_preds = None
    gen2_preds = None
    all_missing = pd.DataFrame(columns=["organ", "protein", "generation"])

    if generation in ("gen1", "both"):
        if verbose:
            print("Predicting gen1 (chronological) ages...")
        gen1_preds, gen1_missing = predict_organ_ages(df, coefficients, organs, "gen1")
        all_missing = pd.concat([all_missing, gen1_missing], ignore_index=True)

    if generation in ("gen2", "both"):
        if verbose:
            print("Predicting gen2 (mortality-based) ages...")
        gen2_preds, gen2_missing = predict_organ_ages(df, coefficients, organs, "gen2")
        all_missing = pd.concat([all_missing, gen2_missing], ignore_index=True)

        if convert_mortality_to_years and gen2_preds is not None:
            for col in gen2_preds.columns:
                if col == "sample_id":
                    continue
                vals = gen2_preds[col].values.astype(float)
                gen2_preds[col] = mortality_to_years(vals)

    # Save tables
    if gen1_preds is not None:
        gen1_preds.to_csv(output_dir / "tables" / "predictions_gen1.csv", index=False)

    if gen2_preds is not None:
        gen2_preds.to_csv(output_dir / "tables" / "predictions_gen2.csv", index=False)
    coverage.to_csv(output_dir / "tables" / "coverage.csv", index=False)
    if age_column and age_column in df.columns:
        in_years = [(gen1_preds, "gen1"), (gen2_preds if convert_mortality_to_years else None, "gen2")]
        gaps = [age_gaps(df, preds, label, age_column) for preds, label in in_years if preds is not None]
        gaps = [part for part in gaps if not part.empty]
        if gaps:
            pd.concat(gaps, ignore_index=True).to_csv(output_dir / "tables" / "age_gap.csv", index=False)

    # Build summary
    summary_parts = []
    for preds, gen_label in [(gen1_preds, "gen1"), (gen2_preds, "gen2")]:
        if preds is None:
            continue
        numeric = preds.drop(columns=["sample_id"]).select_dtypes(include=["number"])
        if numeric.empty:
            continue
        desc = numeric.describe().T.reset_index().rename(columns={"index": "organ"})
        desc["generation"] = gen_label
        summary_parts.append(desc)
    if summary_parts:
        summary = pd.concat(summary_parts, ignore_index=True)
    else:
        summary = pd.DataFrame()
    summary.to_csv(output_dir / "tables" / "prediction_summary.csv", index=False)
    all_missing.to_csv(output_dir / "tables" / "missing_proteins.csv", index=False)

    # Clock metadata
    metadata = {
        "organs_requested": organs,
        "generation": generation,
        "fold": fold,
        "n_coefficients_loaded": len(coefficients),
        "convert_mortality_to_years": convert_mortality_to_years,
        "input_sanity_warnings": input_warnings,
    }
    write_text_lf(output_dir / "tables" / "clock_metadata.json", json.dumps(metadata, indent=2))

    # Figures — use gen1 preferentially, fall back to gen2
    plot_preds = gen1_preds if gen1_preds is not None else gen2_preds
    if plot_preds is not None:
        sample_ids = plot_preds["sample_id"] if "sample_id" in plot_preds.columns else pd.Series(range(len(plot_preds)))
        numeric_preds = plot_preds.drop(columns=["sample_id"], errors="ignore")
        in_years = gen1_preds is not None or convert_mortality_to_years
        plot_organ_distributions(
            numeric_preds, output_dir / "figures" / "organ_distributions.png",
            "Predicted biological age (years)" if in_years else "Relative log mortality hazard",
        )
        plot_organ_correlation(numeric_preds, output_dir / "figures" / "organ_correlation.png")
        plot_organ_heatmap(numeric_preds, sample_ids, output_dir / "figures" / "organ_heatmap.png")

    # Report
    write_report(
        output_dir=output_dir,
        input_desc=input_path.name,
        organs=organs,
        generation=generation,
        fold=fold,
        input_warnings=input_warnings,
        gen1_preds=gen1_preds,
        gen2_preds=gen2_preds,
        missing_df=all_missing,
        metadata_json=metadata,
        coverage=coverage,
        run_warnings=run_warnings,
        synthetic=synthetic,
    )

    result = {
        "input": input_path.name,
        "synthetic_demo": synthetic,
        "n_samples": int(df.shape[0]),
        "clocks_found": {
            label: [c for c in preds.columns if c != "sample_id" and preds[c].notna().any()]
            for label, preds in (("gen1", gen1_preds), ("gen2", gen2_preds)) if preds is not None
        },
        "gen2_unit": "years" if convert_mortality_to_years else "relative log hazard",
        "coverage": coverage.to_dict("records"),
        "warnings": run_warnings,
        "coefficients": f"organAging {ORGANAGING_COMMIT[:7]}, fold {fold}",
    }
    write_text_lf(output_dir / "result.json", json.dumps(result, indent=2) + "\n")
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute organ-specific biological age from Olink proteomic data "
        "(Goeminne et al. 2025)"
    )
    parser.add_argument("--input", help="Olink NPX file (.csv/.tsv/.csv.gz/.tsv.gz)")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument(
        "--organs",
        help="Comma-separated organ list; defaults to all 23 organs (excluding Bladder)",
    )
    parser.add_argument(
        "--generation",
        default="both",
        choices=["gen1", "gen2", "both"],
        help="Model generation: gen1 (chronological), gen2 (mortality), or both (default: both)",
    )
    parser.add_argument(
        "--fold",
        type=int,
        default=1,
        help="Cross-validation fold to use (1-5, default: 1)",
    )
    parser.add_argument(
        "--no-convert-mortality",
        action="store_true",
        help="Keep gen2 output as log-hazard ratios instead of converting to years",
    )
    parser.add_argument(
        "--age-column",
        default="age",
        help="Column with calendar age in years, for tables/age_gap.csv (default: age)",
    )
    parser.add_argument("--demo", action="store_true", help="Use bundled synthetic demo data")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.demo:
        input_path = _get_skill_data_dir() / "demo_olink_npx.csv.gz"
    else:
        if not args.input:
            parser.error("Provide --input or use --demo")
        input_path = Path(args.input)

    if args.demo and args.input:
        parser.error("--demo uses the bundled synthetic data; do not combine it with --input")
    try:
        result = _run(args, input_path)
    except (ValueError, RuntimeError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")
    print(json.dumps(result, indent=2))


def _run(args: argparse.Namespace, input_path: Path) -> dict:
    organs = parse_organ_list(args.organs)
    result = run_analysis(
        output_dir=Path(args.output),
        organs=organs,
        generation=args.generation,
        fold=args.fold,
        convert_mortality_to_years=not args.no_convert_mortality,
        age_column=args.age_column,
        verbose=args.verbose,
        input_path=input_path,
    )

    command_args: list = ["--demo"] if args.demo else ["--input", ReproPath(input_path, anchor="auto")]
    command_args += [
        "--output", ReproPath(Path(args.output) / "replay", anchor="output_dir"),
        "--organs", ",".join(organs),
        "--generation", args.generation,
        "--fold", str(args.fold),
        "--age-column", shlex.quote(args.age_column),
    ]
    if args.no_convert_mortality:
        command_args.append("--no-convert-mortality")
    if args.verbose:
        command_args.append("--verbose")
    write_reproducibility(Path(args.output), command_args)
    return result


if __name__ == "__main__":
    main()
