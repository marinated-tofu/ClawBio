#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
try:
    import pyaging as pya
except ModuleNotFoundError as exc:
    if exc.name != "pyaging":
        raise
    pya = None

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_file as _sha256  # noqa: E402
from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)


DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

DEFAULT_CLOCKS = [
    "Horvath2013",
    "AltumAge",
    "PCGrimAge",
    "GrimAge2",
    "DunedinPACE",
]
FALLBACK_CLOCK_UNITS = {
    "horvath2013": "years",
    "altumage": "years",
    "pcgrimage": "years",
    "grimage2": "years",
    "dunedinpace": "biological years per chronological year",
}
SYNTHETIC_DEMO_SHA256 = "c6fe0fa1574ec9cd002128f53eaf0b67fce6374e1dc32821a3c24ecd3246ffca"
# --geo-id unpickles what PyAging fetches from the `main` branch of the Hugging Face
# repo lucascamillomd/pyaging-data, and unpickling runs code. Only these bytes load.
# LFS SHA-256s as published there at commit bc0b5e32 (read 2026-12-01).
GEO_PICKLE_SHA256 = {
    "GSE130735": "fb32a219a0ae8caa574b82f9533d81b515ec46dda33ca2aa704eafc635a6ef97",
    "GSE139307": "9f8487b5b3060439ba26132b71f5ab14efe5881fb1b4fe6bafac6a46edf58a00",
    "GSE193140": "72d23661efe46186bc62bafe8b75f58495d78a40809c89f1a831e5f65f5f8c79",
    "GSE223748": "b9e11acb7f518b1a2ca1a57441e2d5dbe5649d08e0940dac923199f97b825f78",
    "GSE65765": "5f73073014c5c30d2b3ed73f0c85f9b112f718f3a3ffb5f287e66cee24940bd0",
}
DEFAULT_METADATA_COLS = ["gender", "sex", "tissue_type", "dataset"]
MAX_AGE_YEARS = 122.5  # longest verified human lifespan: Jeanne Calment, 122 years 164 days
PROBE_NAME = re.compile(r"^(?:cg|ch|rs|nv)(?=[0-9.])[0-9A-Za-z.\-]*(?:_|$)", re.IGNORECASE)


def parse_clock_list(clocks: str | None) -> list[str]:
    if not clocks:
        return list(DEFAULT_CLOCKS)
    values = [item.strip() for item in clocks.split(",") if item.strip()]
    if not values:
        raise ValueError("Clock list is empty")
    return values


def parse_metadata_cols(metadata_cols: str | None) -> list[str]:
    """Known metadata columns plus any the user adds; adding one never drops the known ones."""
    extra = [item.strip() for item in (metadata_cols or "").split(",") if item.strip()]
    return list(dict.fromkeys([*DEFAULT_METADATA_COLS, *extra]))


def _match_metadata_cols(df: pd.DataFrame, metadata_cols: list[str]) -> list[str]:
    """The input's own spelling of each metadata column (`Sex` for `sex`)."""
    wanted = {str(col).casefold() for col in metadata_cols}
    return [col for col in df.columns if str(col).casefold() in wanted]


def _load_dataframe(path: Path) -> pd.DataFrame:
    suffixes = [s.lower() for s in path.suffixes]
    if suffixes and suffixes[-1] in {".pkl", ".pickle"}:
        import warnings
        warnings.warn(
            f"Loading pickle file {path.name}. Untrusted pickles can execute arbitrary code.",
            stacklevel=2,
        )
        df = pd.read_pickle(path)
    elif suffixes[-2:] == [".csv", ".gz"]:
        df = pd.read_csv(path, compression="gzip")
    elif suffixes[-2:] == [".tsv", ".gz"]:
        df = pd.read_csv(path, sep="\t", compression="gzip")
    elif suffixes and suffixes[-1] == ".csv":
        df = pd.read_csv(path)
    elif suffixes and suffixes[-1] == ".tsv":
        df = pd.read_csv(path, sep="\t")
    else:
        raise ValueError("Unsupported input format. Use .pkl, .pickle, .csv, .tsv, .csv.gz, or .tsv.gz")

    if "sample_id" in df.columns:
        sample_ids = df["sample_id"]
        if (sample_ids.isna().any()
                or sample_ids.astype(str).str.strip().eq("").any()
                or not sample_ids.is_unique):
            raise ValueError("sample_id values must be present and unique")
        df = df.set_index("sample_id")
    if (df.index.hasnans
            or (df.index.astype(str).str.strip() == "").any()
            or not df.index.is_unique):
        raise ValueError("Sample identifiers must be present and unique")
    return df


def _validate_methylation_frame(df: pd.DataFrame, metadata_cols: list[str]) -> dict:
    """Require numeric beta values for at least one recognized methylation probe."""
    probe_cols = [col for col in df.columns if PROBE_NAME.match(str(col))]
    if not probe_cols:
        labels = [str(v) for v in df.index[:50]]
        for col in df.columns[:3]:
            labels += [str(v) for v in df[col].head(50)]
        if any(PROBE_NAME.match(label) for label in labels):
            raise ValueError(
                "Probe IDs are in the rows, but this skill needs one row per sample and one column "
                "per probe. Transpose the table (pandas: df.set_index(<probe column>).T) first."
            )
        raise ValueError("No methylation probe columns found (expected cg/ch/rs/nv IDs)")
    probe_set = set(probe_cols)
    metadata_set = set(_match_metadata_cols(df, metadata_cols))
    metadata_probes = probe_set & metadata_set
    if metadata_probes:
        raise ValueError(
            f"--metadata-cols cannot include methylation probe columns: {sorted(metadata_probes)[:3]}"
        )
    nonnumeric = [
        col for col, dtype in df.dtypes.items()
        if col in probe_set and not pd.api.types.is_numeric_dtype(dtype)
    ]
    if nonnumeric:
        raise ValueError(f"Methylation probe columns must be numeric: {nonnumeric[:3]}")
    unknown_metadata = [
        col for col, dtype in df.dtypes.items()
        if col not in probe_set and col not in metadata_set
        and not pd.api.types.is_numeric_dtype(dtype)
    ]
    if unknown_metadata:
        raise ValueError(
            f"Nonnumeric columns must be listed in --metadata-cols: {unknown_metadata[:3]}"
        )
    values = df.loc[:, probe_cols].to_numpy(dtype=float, copy=False)
    if np.isinf(values).any() or ((values < 0) | (values > 1)).any():
        raise ValueError(
            "Input must contain methylation beta values in [0, 1] (missing values are allowed). "
            "If values are percentages on [0, 100], divide by 100. M-values are not beta values; "
            "convert them to beta values before input."
        )
    observed = values[~np.isnan(values)]
    if observed.size == 0:
        raise ValueError("All methylation probe beta values are missing")
    missing_per_sample = np.isnan(values).sum(axis=1)
    empty = [str(name) for name, n in zip(df.index, missing_per_sample) if n == len(probe_cols)]
    if empty:
        # Imputation would build these samples entirely out of the other samples.
        raise ValueError(f"No beta values at all for sample(s) {empty[:5]}; remove them and rerun")
    return {
        "n_samples": int(len(df)),
        "n_probe_columns": int(len(probe_cols)),
        "n_observed_values": int(observed.size),
        "n_missing_values": int(values.size - observed.size),
        "n_probes_without_data": int(np.isnan(values).all(axis=0).sum()),
        "max_missing_fraction_per_sample": round(float(missing_per_sample.max() / len(probe_cols)), 4),
        "beta_min": float(observed.min()),
        "beta_max": float(observed.max()),
    }


def _validate_clock_covariates(
    df: pd.DataFrame, clocks: list[str], metadata_cols: list[str] | None = None
) -> None:
    """Require PyAging's additional model inputs for GrimAge-family defaults."""
    if not {clock.lower() for clock in clocks} & {"pcgrimage", "grimage2"}:
        return
    df = _normalize_required_covariate_names(df)
    hidden_covariates = {"age", "female"} & {
        str(col).casefold() for col in (metadata_cols or [])
    }
    if hidden_covariates:
        raise ValueError(
            f"--metadata-cols cannot include required model input columns: {sorted(hidden_covariates)}"
        )
    if "age" not in df.columns:
        raise ValueError("PCGrimAge and GrimAge2 require an age column in years")
    if not pd.api.types.is_numeric_dtype(df["age"]):
        raise ValueError("age must contain finite numeric years for PCGrimAge and GrimAge2")
    age = df["age"].to_numpy(dtype=float)
    if not np.isfinite(age).all() or (age < 0).any():
        raise ValueError("age must contain finite nonnegative years for PCGrimAge and GrimAge2")
    if (age > MAX_AGE_YEARS).any():
        raise ValueError(
            f"age contains {age.max():g}, more than any verified human age. PCGrimAge and GrimAge2 "
            "need age in years, not months or days"
        )
    if "female" not in df.columns:
        raise ValueError("PCGrimAge and GrimAge2 require female (1 or 0), or known gender/sex")
    if not pd.api.types.is_numeric_dtype(df["female"]):
        raise ValueError("female must contain 1 or 0 for PCGrimAge and GrimAge2")
    female = df["female"].to_numpy(dtype=float)
    if not np.isin(female, [0, 1]).all():
        raise ValueError("female must contain 1 or 0 for every sample in PCGrimAge and GrimAge2")


def _get_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _get_skill_data_dir() -> Path:
    return Path(__file__).resolve().parent / "data"


def _synthetic_demo_reason(path: Path) -> str | None:
    """Return why an input is identified as the bundled synthetic fixture."""
    bundled_fixture = _get_skill_data_dir() / "synthetic_beta_demo.csv.gz"
    try:
        if path.resolve() == bundled_fixture.resolve():
            return "bundled_fixture_path"
        if (
            path.stat().st_size == bundled_fixture.stat().st_size
            and _sha256(path) == SYNTHETIC_DEMO_SHA256
        ):
            return "fixture_sha256"
        return None
    except OSError:
        # If inspection fails, preserve the safer label. The subsequent input
        # load will report any file-access error without producing an unlabeled
        # report for data that may be the bundled synthetic fixture.
        return "inspection_error"


def _is_synthetic_demo_input(path: Path) -> bool:
    """Identify the bundled synthetic fixture, including renamed copies."""
    return _synthetic_demo_reason(path) is not None


def _resolve_geo_pickle(geo_id: str, verbose: bool, output_dir: Path) -> Path:
    if geo_id not in GEO_PICKLE_SHA256:
        raise ValueError(
            f"{geo_id} is not one of the example datasets PyAging publishes "
            f"({', '.join(sorted(GEO_PICKLE_SHA256))}). For any other GEO series, download its beta "
            "matrix yourself, put one sample per row, and pass it with --input"
        )
    input_dir = output_dir / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    downloaded = pya.data.download_example_data(geo_id, dir=str(input_dir), verbose=verbose)
    if downloaded is not None:
        try:
            downloaded_path = Path(downloaded)
        except TypeError:
            downloaded_path = None
        if downloaded_path is not None and downloaded_path.is_file():
            input_root = input_dir.resolve()
            if downloaded_path.resolve().is_relative_to(input_root):
                return downloaded_path
            local_copy = input_dir / f"{geo_id}.pkl"
            shutil.copy2(downloaded_path, local_copy)
            return local_copy

    # PyAging 0.5.7's documented helper may only write the file and return None.
    # Search only this run's input directory so a stale file elsewhere cannot be
    # mistaken for the requested GEO download.
    candidates = sorted(input_dir.rglob(f"{geo_id}.pkl"))
    if candidates:
        return candidates[0]
    raise FileNotFoundError(
        f"PyAging did not create {geo_id}.pkl under the output input directory: {input_dir}"
    )


def _ensure_female_column(df: pd.DataFrame) -> pd.DataFrame:
    out = _normalize_required_covariate_names(df)
    cols_lower = {col.lower(): col for col in out.columns}
    if "female" in cols_lower:
        return out

    if "gender" in cols_lower:
        source_col = cols_lower["gender"]
        values = out[source_col].astype(str).str.upper().str.strip()
    elif "sex" in cols_lower:
        source_col = cols_lower["sex"]
        values = out[source_col].astype(str).str.upper().str.strip()
    else:
        return out

    if values.isin({"0", "1", "0.0", "1.0"}).any():
        raise ValueError(
            f"Numeric codes in {source_col!r} are ambiguous; "
            "use F/M or Female/Male, or provide an explicit female column coded 1/0"
        )

    female_mask = values.isin({"F", "FEMALE", "XX"})
    male_mask = values.isin({"M", "MALE", "XY"})
    out["female"] = np.where(female_mask, 1.0, np.where(male_mask, 0.0, np.nan))
    if "gender" in cols_lower and "sex" in cols_lower:
        other = out[cols_lower["sex"]].astype(str).str.upper().str.strip()
        other = np.where(other.isin({"F", "FEMALE", "XX"}), 1.0,
                         np.where(other.isin({"M", "MALE", "XY"}), 0.0, np.nan))
        clash = [str(name) for name, a, b in zip(out.index, out["female"], other)
                 if a != b and not np.isnan(a) and not np.isnan(b)]
        if clash:
            raise ValueError(f"The gender and sex columns disagree for sample(s) {clash[:5]}")
        out["female"] = out["female"].fillna(pd.Series(other, index=out.index))

    return out


def _normalize_required_covariate_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize age/female names case-insensitively for PyAging's model inputs."""
    out = df.copy()
    for canonical in ("age", "female"):
        matches = [col for col in out.columns if str(col).casefold() == canonical]
        if len(matches) > 1:
            raise ValueError(
                f"Multiple columns match required covariate {canonical!r} case-insensitively"
            )
        if matches and matches[0] != canonical:
            out = out.rename(columns={matches[0]: canonical})
    return out


def _aggregate_epicv2_probes(df: pd.DataFrame, verbose: bool) -> pd.DataFrame:
    if not (hasattr(pya, "pp") and hasattr(pya.pp, "epicv2_probe_aggregation")):
        return df
    # Newer PyAging (>=0.5) strips every column name at the first "_", which
    # mangles metadata columns such as "tissue_type". Aggregate probe columns only.
    is_probe = df.columns.map(lambda col: bool(PROBE_NAME.match(str(col))))
    if is_probe.all():
        return pya.pp.epicv2_probe_aggregation(df, verbose=verbose)
    probes = pya.pp.epicv2_probe_aggregation(df.loc[:, is_probe], verbose=verbose)
    return pd.concat([df.loc[:, ~is_probe], probes], axis=1)


def _drop_columns_without_data(df: pd.DataFrame) -> pd.DataFrame:
    """Leave out numeric columns with no value in any sample, so PyAging sees them as missing.

    PyAging's imputers use keep_empty_features=True, which turns such a column into 0. A probe
    that failed in every sample (any failed probe, in a one-sample file) was then scored as
    measured and fully unmethylated, and an unknown sex as male. Left out, PyAging uses the
    clock's reference value and lists the feature as missing.
    """
    empty = df.isna().all(axis=0)
    is_input = [bool(PROBE_NAME.match(str(col))) or col == "female" for col in df.columns]
    return df.loc[:, ~(empty.to_numpy() & np.array(is_input))]


def _df_to_adata(df: pd.DataFrame, metadata_cols: list[str], imputer_strategy: str, verbose: bool):
    available_metadata_cols = _match_metadata_cols(df, metadata_cols)

    if hasattr(pya, "pp") and hasattr(pya.pp, "df_to_adata"):
        return pya.pp.df_to_adata(
            df,
            metadata_cols=available_metadata_cols,
            imputer_strategy=imputer_strategy,
            verbose=verbose,
        )

    if hasattr(pya, "preprocess") and hasattr(pya.preprocess, "df_to_adata"):
        return pya.preprocess.df_to_adata(
            df,
            metadata_cols=available_metadata_cols,
            imputer_strategy=imputer_strategy,
            verbose=verbose,
        )

    raise RuntimeError("PyAging does not expose df_to_adata in pp or preprocess namespace")


def _predict_age(adata, clocks: list[str], verbose: bool) -> None:
    pya.pred.predict_age(adata, clocks, verbose=verbose)


def _find_clock_columns(obs: pd.DataFrame, clocks: list[str]) -> list[str]:
    by_lower = {col.lower(): col for col in obs.columns}
    found = []
    for clock in clocks:
        col = by_lower.get(clock.lower())
        if col:
            found.append(col)
    return found


def _collect_missing_features(adata, clocks: list[str]) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    uns = getattr(adata, "uns", {})
    for clock in clocks:
        key = f"{clock.lower()}_missing_features"
        value = uns.get(key, [])
        if isinstance(value, (list, tuple, np.ndarray)):
            for feature in value:
                rows.append({"clock": clock, "feature": str(feature)})
        elif value:
            rows.append({"clock": clock, "feature": str(value)})

    return pd.DataFrame(rows, columns=["clock", "feature"])


def _collect_clock_metadata(adata, clocks: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    uns = getattr(adata, "uns", {})
    for clock in clocks:
        key = f"{clock.lower()}_metadata"
        value = uns.get(key)
        if isinstance(value, dict):
            out[clock] = value
    return out


def _missing_feature_percent(adata, clocks: list[str]) -> dict[str, float]:
    """Percent of each clock's inputs that PyAging filled in because the file lacks them."""
    uns = getattr(adata, "uns", {})
    return {
        clock.lower(): round(float(uns[f"{clock.lower()}_percent_na"]), 2)
        for clock in clocks
        if f"{clock.lower()}_percent_na" in uns
    }


def _warnings(
    clocks: list[str], clock_cols: list[str], missing_df: pd.DataFrame,
    percent_missing: dict[str, float], input_qc: dict,
) -> list[str]:
    """Plain statements of what makes a number in this run unsafe to read."""
    out = []
    found = {col.lower() for col in clock_cols}
    absent = [clock for clock in clocks if clock.lower() not in found]
    if absent:
        out.append(f"No prediction was produced for: {', '.join(absent)}.")
    for clock, percent in percent_missing.items():
        if percent > 50:
            out.append(
                f"{clock}: {percent:.1f}% of the clock's inputs are not in this file and were filled in. "
                "The value mostly reflects those fill-ins, not this sample; do not report it as an age."
            )
    covariates = missing_df[missing_df["feature"].isin(["age", "female"])]
    for clock, group in covariates.groupby("clock"):
        out.append(f"{clock}: model input {', '.join(sorted(group['feature']))} was missing and filled in.")
    if input_qc.get("n_probes_without_data"):
        out.append(
            f"{input_qc['n_probes_without_data']} probe column(s) hold no value in any sample and were "
            "treated as missing."
        )
    return out


def _clock_unit(clock: str, metadata: dict[str, dict]) -> str:
    """Use PyAging's unit when present, else a documented default-clock unit."""
    unit = metadata.get(clock.lower(), {}).get("unit")
    if isinstance(unit, (list, tuple)):
        unit = ", ".join(str(item) for item in unit if item)
    if unit:
        return str(unit)
    return FALLBACK_CLOCK_UNITS.get(clock.lower(), "unspecified")


def plot_clock_distributions(
    predictions: pd.DataFrame,
    outpath: Path,
    clock_metadata: dict[str, dict] | None = None,
) -> None:
    numeric = predictions.select_dtypes(include=["number"])
    if numeric.empty:
        return
    metadata = {name.lower(): value for name, value in (clock_metadata or {}).items()}
    ncols = min(2, len(numeric.columns))
    nrows = (len(numeric.columns) + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(5 * ncols, 3.5 * nrows), squeeze=False)
    for ax, clock in zip(axes.flat, numeric.columns):
        values = numeric[clock].dropna().to_numpy()
        if len(values) >= 5:
            ax.boxplot(values, positions=[1], widths=0.35)
        ax.scatter(np.ones(len(values)), values, alpha=0.65, s=28, zorder=3)
        unit = _clock_unit(clock, metadata)
        if unit == "unspecified":
            unit = "predicted value (unit unspecified)"
        ax.set_title(clock)
        ax.set_ylabel(str(unit))
        ax.set_xlim(0.5, 1.5)
        ax.set_xticks([])
        ax.grid(axis="y", alpha=0.2)
    for ax in list(axes.flat)[len(numeric.columns):]:
        ax.set_visible(False)
    fig.suptitle("Methylation clock predictions by clock")
    fig.tight_layout()
    fig.savefig(outpath, dpi=180)
    plt.close(fig)


def plot_clock_correlation(predictions: pd.DataFrame, outpath: Path) -> None:
    numeric = predictions.select_dtypes(include=["number"])
    if numeric.shape[1] < 2:
        return
    complete = numeric.dropna()
    if len(complete) < 10:
        return
    corr = complete.corr("pearson")
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(corr.values, vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=35, ha="right")
    ax.set_yticks(range(len(corr.index)))
    ax.set_yticklabels(corr.index)
    ax.set_title(f"Exploratory clock correlation (Pearson, n={len(complete)})")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.savefig(outpath, dpi=180)
    plt.close()


def repro_command_for_bundle(
    output_dir: Path,
    *,
    input_path: "Path | None",
    geo_id: "str | None",
    demo: bool,
    clocks: list[str],
    metadata_cols: list[str],
    imputer_strategy: str,
    skip_epicv2_aggregation: bool,
    verbose: bool = False,
    check_input: bool = False,
) -> ReproCommand:
    args: list = []
    if demo:
        args.append("--demo")
    elif input_path is not None:
        args += ["--input", ReproPath(input_path, anchor="auto")]
    else:
        args += ["--geo-id", shlex.quote(geo_id)]
    args += [
        "--output", ReproPath(output_dir / "replay", anchor="output_dir"),
        "--clocks", shlex.quote(",".join(clocks)),
        "--metadata-cols", shlex.quote(",".join(metadata_cols)),
        "--imputer-strategy", imputer_strategy,
    ]
    if skip_epicv2_aggregation:
        args.append("--skip-epicv2-aggregation")
    if check_input:
        args.append("--check-input")
    if verbose:
        args.append("--verbose")
    return ReproCommand(
        script_path=Path("skills/methylation-clock/methylation_clock.py"),
        args=args,
        comment="Replay this ClawBio methylation-clock run",
    )


def write_reproducibility(
    output_dir: Path,
    *,
    input_path: "Path | None",
    geo_id: "str | None",
    demo: bool,
    clocks: list[str],
    metadata_cols: list[str],
    imputer_strategy: str,
    skip_epicv2_aggregation: bool,
    verbose: bool = False,
    check_input: bool = False,
) -> None:
    repro_dir = output_dir / "reproducibility"
    repro_dir.mkdir(parents=True, exist_ok=True)

    pip_deps = []
    for name in ("pandas", "numpy", "matplotlib", "pyaging"):
        try:
            pip_deps.append(f"{name}=={package_version(name)}")
        except PackageNotFoundError:
            pip_deps.append(name)
    write_environment_yml(
        output_dir,
        env_name="clawbio-methylation-clock",
        pip_deps=pip_deps,
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
    )

    write_portable_commands_sh(
        output_dir,
        repro_command_for_bundle(
            output_dir,
            input_path=input_path,
            geo_id=geo_id,
            demo=demo,
            clocks=clocks,
            metadata_cols=metadata_cols,
            imputer_strategy=imputer_strategy,
            skip_epicv2_aggregation=skip_epicv2_aggregation,
            verbose=verbose,
            check_input=check_input,
        ),
        repo_root=_PROJECT_ROOT,
    )

    artifacts = [output_dir / "report.md", output_dir / "result.json"]
    artifacts.extend(sorted((output_dir / "tables").glob("*")))
    artifacts.extend(sorted((output_dir / "figures").glob("*")))
    write_checksums(artifacts, output_dir, anchor=output_dir)


def write_report(
    output_dir: Path,
    input_desc: str,
    clocks: list[str],
    predictions: pd.DataFrame,
    missing_df: pd.DataFrame,
    metadata_json: dict[str, dict],
    input_qc: dict | None = None,
    synthetic_demo: bool = False,
    percent_missing: dict[str, float] | None = None,
    warnings_list: list[str] | None = None,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    clock_cols = [col for col in predictions.columns if col != "sample_id"]
    summary_rows = []
    metadata_by_lower = {name.lower(): value for name, value in metadata_json.items()}
    for clock in clock_cols:
        series = pd.to_numeric(predictions[clock], errors="coerce")
        unit = _clock_unit(clock, metadata_by_lower)
        summary_rows.append(
            f"| {clock} | {unit} | {series.notna().sum()} | "
            + (f"{series.mean():.3f}" if series.notna().any() else "n/a") + " | "
            + (f"{series.std(ddof=1):.3f}" if series.notna().sum() > 1 else "n/a") + " |"
        )

    missing_counts = (
        missing_df.groupby("clock").size().to_dict() if not missing_df.empty else {}
    )

    summary_block = "\n".join(summary_rows) if summary_rows else "| (none) | n/a | 0 | n/a | n/a |"
    missing_block = (
        "No missing clock features were reported by PyAging."
        if not missing_counts
        else "\n".join([
            f"- {clock}: {count}"
            + (f" ({percent_missing[clock.lower()]:.1f}% of the clock's inputs)"
               if percent_missing and clock.lower() in percent_missing else "")
            for clock, count in sorted(missing_counts.items())
        ])
    )
    figure_lines = [
        f"- {label}: `figures/{filename}`"
        for label, filename in (
            ("Distribution figure", "clock_distributions.png"),
            ("Correlation figure", "clock_correlation.png"),
        )
        if (output_dir / "figures" / filename).exists()
    ]
    figures_block = "\n".join(figure_lines) if figure_lines else "- No figures generated"
    qc_block = ""
    qc_output_line = ""
    if input_qc is not None:
        qc_output_line = "- Input QC: `tables/input_qc.json`"
        qc_block = f"""## Input QC

- Methylation probe columns before aggregation: {input_qc['n_probe_columns']}
- Methylation probe columns after aggregation: {input_qc['n_probe_columns_after_aggregation']}
- Observed beta values: {input_qc['n_observed_values']}
- Missing beta values: {input_qc['n_missing_values']}
- Probes with no value in any sample: {input_qc.get('n_probes_without_data', 0)}
- Observed beta range: {input_qc['beta_min']:.3f} to {input_qc['beta_max']:.3f}

"""

    demo_block = (
        "## Synthetic demo\n\nThis input contains simulated beta values with no biological "
        "age or sex signal. Predictions demonstrate software operation only.\n\n"
        if synthetic_demo else ""
    )

    warning_block = (
        "## Warnings\n\n" + "\n".join(f"- {item}" for item in warnings_list) + "\n\n"
        if warnings_list else ""
    )

    report = f"""# ClawBio Methylation Clock Report

**Date**: {now}
**Input**: `{input_desc}`
**Samples**: {predictions.shape[0]}
**Clocks requested**: {", ".join(clocks)}

{demo_block}{warning_block}## Outputs

- Predictions table: `tables/predictions.csv`
- Summary table: `tables/prediction_summary.csv`
- Missing-features table: `tables/missing_features.csv`
- Clock metadata: `tables/clock_metadata.json`
{qc_output_line}
{figures_block}

{qc_block}## Prediction Summary

| Clock | Unit | Non-missing | Mean | Std |
|---|---|---:|---:|---:|
{summary_block}

Clock outputs can have different units and targets; compare them using each clock's metadata.

## Missing Features

{missing_block}

## Reproducibility

- Commands: `reproducibility/commands.sh`
- Environment: `reproducibility/environment.yml`
- Checksums: `reproducibility/checksums.sha256`

## Disclaimer

{DISCLAIMER}
"""
    (output_dir / "report.md").write_text(report)


def _require_pyaging() -> None:
    if pya is None:
        raise RuntimeError(
            "PyAging is required for methylation-clock predictions, and it is not installed here. "
            "Install it with: python -m pip install 'pyaging>=0.5.7,<0.6'. No epigenetic age was "
            "computed. --check-input checks the file without it."
        )


def _write_input_check(
    output_dir: Path, source: Path, df: pd.DataFrame, clocks: list[str],
    metadata_cols: list[str], input_qc: dict, synthetic_demo_reason: str | None,
) -> dict:
    """Report whether the file is ready for each clock. Needs no PyAging and predicts nothing."""
    readiness = {}
    for clock in clocks:
        try:
            _validate_clock_covariates(df, [clock], metadata_cols)
            readiness[clock] = "inputs present"
        except ValueError as exc:
            readiness[clock] = f"cannot run: {exc}"
    result = {
        "mode": "check_input",
        "predictions_made": False,
        "input": source.name,
        "n_samples": int(len(df)),
        "input_qc": input_qc,
        "clock_covariates": readiness,
        "synthetic_demo": synthetic_demo_reason is not None,
        "synthetic_demo_reason": synthetic_demo_reason,
    }
    (output_dir / "tables").mkdir(parents=True, exist_ok=True)
    (output_dir / "tables" / "input_qc.json").write_text(json.dumps(input_qc, indent=2))
    (output_dir / "result.json").write_text(json.dumps(result, indent=2))
    rows = "\n".join(f"| {clock} | {state} |" for clock, state in readiness.items())
    (output_dir / "report.md").write_text(f"""# ClawBio Methylation Clock Input Check

**Input**: `{source.name}`
**Samples**: {len(df)}

This run checked the file only. **No epigenetic age was computed.**

| Check | Value |
|---|---:|
| Methylation probe columns | {input_qc['n_probe_columns']} |
| Observed beta values | {input_qc['n_observed_values']} |
| Missing beta values | {input_qc['n_missing_values']} |
| Probes with no value in any sample | {input_qc['n_probes_without_data']} |
| Largest missing fraction in one sample | {input_qc['max_missing_fraction_per_sample']:.1%} |
| Observed beta range | {input_qc['beta_min']:.3f} to {input_qc['beta_max']:.3f} |

## Age and sex inputs per clock

| Clock | State |
|---|---|
{rows}

How many of a clock's CpGs this file covers is only known after PyAging loads that clock.

## Disclaimer

{DISCLAIMER}
""")
    return result


def run_analysis(
    output_dir: Path,
    clocks: list[str],
    metadata_cols: list[str],
    imputer_strategy: str,
    verbose: bool,
    input_path: Path | None = None,
    geo_id: str | None = None,
    skip_epicv2_aggregation: bool = False,
    demo: bool = False,
    check_input: bool = False,
) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory '{output_dir}' is not empty. "
            "Choose a new --output path to avoid overwriting existing reports."
        )

    if (input_path is None) == (geo_id is None):
        raise ValueError("Provide exactly one of input_path or geo_id")

    if geo_id:
        _require_pyaging()
        resolved_input = _resolve_geo_pickle(geo_id, verbose=verbose, output_dir=output_dir)
        expected = GEO_PICKLE_SHA256.get(geo_id)
        if expected is None or _sha256(resolved_input) != expected:
            raise ValueError(
                f"Refusing to unpickle {resolved_input.name}: its SHA-256 is not the one pinned for "
                f"{geo_id} in GEO_PICKLE_SHA256. PyAging may have republished the file; check it "
                "before updating the pin."
            )
    else:
        resolved_input = input_path
        if resolved_input is None or not resolved_input.exists():
            raise FileNotFoundError(f"Input file not found: {resolved_input}")

    synthetic_demo_reason = (
        "demo_flag" if demo else _synthetic_demo_reason(resolved_input)
    )
    synthetic_demo = synthetic_demo_reason is not None

    df = _load_dataframe(resolved_input)
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Loaded methylation data is empty or invalid")

    df = _ensure_female_column(df)
    input_qc = _validate_methylation_frame(df, metadata_cols)
    if check_input:
        return _write_input_check(
            output_dir, resolved_input, df, clocks, metadata_cols, input_qc, synthetic_demo_reason
        )
    _validate_clock_covariates(df, clocks, metadata_cols)
    # The input is checked first, so a bad file is reported as one with or without PyAging.
    _require_pyaging()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)

    if not skip_epicv2_aggregation:
        df = _aggregate_epicv2_probes(df, verbose=verbose)
    input_qc["n_probe_columns_after_aggregation"] = sum(
        bool(PROBE_NAME.match(str(col))) for col in df.columns
    )

    df = _drop_columns_without_data(df)
    adata = _df_to_adata(
        df=df,
        metadata_cols=metadata_cols,
        imputer_strategy=imputer_strategy,
        verbose=verbose,
    )
    _predict_age(adata=adata, clocks=clocks, verbose=verbose)

    obs = adata.obs.copy()
    # A pickle's index can have any name, so set it rather than expect "index".
    obs = obs.drop(columns=["sample_id"], errors="ignore").rename_axis("sample_id").reset_index()
    clock_cols = _find_clock_columns(obs, clocks)
    if not clock_cols:
        raise RuntimeError("No requested clock outputs were found in adata.obs")

    prediction_cols = ["sample_id"] + clock_cols
    predictions = obs[prediction_cols].copy()
    summary = predictions[clock_cols].apply(pd.to_numeric, errors="coerce").describe().T
    summary = summary.reset_index().rename(columns={"index": "clock"})

    missing_df = _collect_missing_features(adata, clocks)
    metadata_json = _collect_clock_metadata(adata, clocks)
    percent_missing = _missing_feature_percent(adata, clocks)
    warnings_list = _warnings(clocks, clock_cols, missing_df, percent_missing, input_qc)

    predictions.to_csv(output_dir / "tables" / "predictions.csv", index=False)
    summary.to_csv(output_dir / "tables" / "prediction_summary.csv", index=False)
    missing_df.to_csv(output_dir / "tables" / "missing_features.csv", index=False)
    (output_dir / "tables" / "clock_metadata.json").write_text(json.dumps(metadata_json, indent=2))
    (output_dir / "tables" / "input_qc.json").write_text(json.dumps(input_qc, indent=2))

    plot_clock_distributions(
        predictions[clock_cols], output_dir / "figures" / "clock_distributions.png", metadata_json
    )
    plot_clock_correlation(predictions[clock_cols], output_dir / "figures" / "clock_correlation.png")

    write_report(
        output_dir=output_dir,
        input_desc=resolved_input.name,
        clocks=clocks,
        predictions=predictions,
        missing_df=missing_df,
        metadata_json=metadata_json,
        input_qc=input_qc,
        synthetic_demo=synthetic_demo,
        percent_missing=percent_missing,
        warnings_list=warnings_list,
    )

    result = {
        "input": resolved_input.name,
        "n_samples": int(predictions.shape[0]),
        "clocks_requested": clocks,
        "clocks_found": clock_cols,
        "percent_missing_features": percent_missing,
        "warnings": warnings_list,
        "input_qc": input_qc,
        "synthetic_demo": synthetic_demo,
        "synthetic_demo_reason": synthetic_demo_reason,
    }
    (output_dir / "result.json").write_text(json.dumps(result, indent=2))
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute epigenetic age with PyAging methylation clocks")
    parser.add_argument("--input", help="Local methylation file (.pkl/.pickle/.csv/.tsv/.csv.gz/.tsv.gz)")
    parser.add_argument("--geo-id", help="GEO accession to download via PyAging (for example: GSE139307)")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--clocks", help="Comma-separated clocks; defaults to core 5 clocks")
    parser.add_argument(
        "--metadata-cols",
        help="Extra nonnumeric columns to keep as metadata, comma-separated, in addition to "
        "gender, sex, tissue_type and dataset",
    )
    parser.add_argument(
        "--imputer-strategy",
        default="knn",
        choices=["knn", "mean", "median"],
        help="Imputer strategy for pya.pp.df_to_adata",
    )
    parser.add_argument("--skip-epicv2-aggregation", action="store_true", help="Skip EPICv2 duplicate-probe aggregation")
    parser.add_argument("--demo", action="store_true", help="Use bundled two-sample synthetic beta-value demo")
    parser.add_argument(
        "--check-input", action="store_true",
        help="Check the file and stop: no prediction, no PyAging, no download",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable verbose PyAging logging")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.demo and (args.input or args.geo_id):
        parser.error("--demo uses the bundled synthetic data; do not combine it with --input or --geo-id")
    if args.demo:
        demo_path = _get_skill_data_dir() / "synthetic_beta_demo.csv.gz"
        input_path = demo_path
        geo_id = None
    else:
        input_path = Path(args.input) if args.input else None
        geo_id = args.geo_id

    if (input_path is None and geo_id is None) or (input_path is not None and geo_id is not None):
        parser.error("Provide exactly one input source: --input or --geo-id (or use --demo)")

    clocks = parse_clock_list(args.clocks)
    metadata_cols = parse_metadata_cols(args.metadata_cols)

    try:
        result = _run(args, clocks, metadata_cols, input_path, geo_id)
    except (ValueError, RuntimeError, OSError, NameError) as exc:
        # NameError is how PyAging reports an unknown clock or a file with none of its features.
        sys.exit(f"ERROR: {exc}")
    print(json.dumps(result, indent=2))


def _run(args, clocks: list[str], metadata_cols: list[str], input_path: Path | None, geo_id: str | None) -> dict:
    result = run_analysis(
        output_dir=Path(args.output),
        clocks=clocks,
        metadata_cols=metadata_cols,
        imputer_strategy=args.imputer_strategy,
        verbose=args.verbose,
        input_path=input_path,
        geo_id=geo_id,
        skip_epicv2_aggregation=args.skip_epicv2_aggregation,
        demo=args.demo,
        check_input=args.check_input,
    )

    write_reproducibility(
        output_dir=Path(args.output),
        input_path=input_path,
        geo_id=geo_id,
        demo=args.demo,
        clocks=clocks,
        metadata_cols=metadata_cols,
        imputer_strategy=args.imputer_strategy,
        skip_epicv2_aggregation=args.skip_epicv2_aggregation,
        verbose=args.verbose,
        check_input=args.check_input,
    )
    return result


if __name__ == "__main__":
    main()
