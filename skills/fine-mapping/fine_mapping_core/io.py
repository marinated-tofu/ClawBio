"""
io.py — Input parsing for fine-mapping.

Handles sumstats TSV/CSV/TXT and LD matrix loading (.npy or .tsv).
"""

from __future__ import annotations

import io

import numpy as np
import pandas as pd
from pathlib import Path
from scipy.stats import norm


# ---------------------------------------------------------------------------
# Sumstats
# ---------------------------------------------------------------------------

REQUIRED_COLS_Z = {"rsid", "z"}
REQUIRED_COLS_BETA = {"rsid", "beta", "se"}
OPTIONAL_COLS = {"chr", "pos", "p", "maf", "n", "a1", "a2"}


def load_sumstats(path: Path, chr_: str | None = None, start: int | None = None, end: int | None = None) -> pd.DataFrame:
    """Load GWAS summary statistics from a delimited file.

    Accepts TSV, CSV, or whitespace-delimited text. Detects whether the file
    provides z-scores directly (column ``z``) or beta + se (both required).
    Computes z = beta / se when only beta+se are present.

    After loading, optionally filters to a genomic window if chr/start/end
    are supplied.

    Returns a DataFrame with columns:
        rsid, chr, pos, z, beta (if available), se (if available),
        p (if available), maf (if available), n (if available)
    """
    raw = _read_delimited(path)
    raw.columns = [str(c).strip().lstrip("#").lower() for c in raw.columns]
    notes: list[str] = []

    # Rename common aliases
    _alias(raw, {"snp": "rsid", "variant_id": "rsid", "id": "rsid",
                 "effect_allele": "a1", "other_allele": "a2",
                 "effect_size": "beta", "standard_error": "se",
                 "zscore": "z", "z_score": "z",
                 "rs_id": "rsid", "marker": "rsid", "markername": "rsid",
                 "chromosome": "chr", "chrom": "chr", "position": "pos", "bp": "pos",
                 "base_pair_location": "pos", "obs_ct": "n", "a1_freq": "maf",
                 "pval": "p", "p_value": "p", "pvalue": "p", "p.value": "p"})

    has_z = "z" in raw.columns
    has_beta_se = ("beta" in raw.columns and "se" in raw.columns)

    if not has_z and not has_beta_se:
        raise ValueError(
            "Sumstats must contain either a 'z' column or both 'beta' and 'se' columns. "
            f"Found columns: {list(raw.columns)}"
        )

    # Before any arithmetic: "NA", "." or text in a numeric column becomes missing.
    for col in ["z", "beta", "se", "pos", "p", "maf", "n"]:
        if col in raw.columns:
            raw[col] = pd.to_numeric(raw[col], errors="coerce")

    if not has_z:
        # Validate SE before computing z = beta / se
        invalid_se = (raw["se"] <= 0) | raw["se"].isna()
        if invalid_se.any():
            n_bad = int(invalid_se.sum())
            print(f"  [io] WARNING: {n_bad} rows have zero, negative, or missing SE. "
                  "These will produce invalid z-scores and be dropped.")
        raw["z"] = (raw["beta"] / raw["se"]).where(~invalid_se)

    if "rsid" not in raw.columns:
        raise ValueError("Sumstats must contain an 'rsid' (or 'snp'/'variant_id') column.")

    # Drop rows with missing or non-finite z
    n_before = len(raw)
    raw = raw[raw["z"].notna() & np.isfinite(raw["z"])]
    if len(raw) < n_before:
        print(f"  [io] Dropped {n_before - len(raw)} rows with missing/infinite z-scores")
        notes.append(f"{n_before - len(raw)} of {n_before} rows were dropped because their z-score is missing or "
                     "infinite. A causal variant among them cannot be found.")

    # Locus window filter: every bound given is applied, alone or together
    if chr_ is not None or start is not None or end is not None:
        needed = {"chr"} if chr_ is not None else set()
        needed |= {"pos"} if start is not None or end is not None else set()
        if not needed <= set(raw.columns):
            raise ValueError("Locus window filter requires 'chr' and 'pos' columns in sumstats.")
        keep = pd.Series(True, index=raw.index)
        if chr_ is not None:
            keep &= raw["chr"].map(_clean_chr) == _clean_chr(chr_)
        if start is not None:
            keep &= raw["pos"] >= start
        if end is not None:
            keep &= raw["pos"] <= end
        raw = raw[keep]
        print(f"  [io] Locus filter chr={chr_} start={start} end={end} -> {len(raw)} variants")

    raw = raw.reset_index(drop=True)
    _check_scale(raw)
    _make_ids_unique(raw, notes)
    if "chr" in raw.columns and raw["chr"].map(_clean_chr).nunique() > 1:
        notes.append("The input spans more than one chromosome. Fine-mapping assumes a single locus: "
                     "restrict it with --chr, --start and --end.")
    raw.attrs["notes"] = notes
    return raw


def _clean_chr(value) -> str:
    """'chr1', '1', 1 and 1.0 are the same chromosome."""
    text = str(value).strip()
    if text.lower().startswith("chr"):
        text = text[3:]
    return text[:-2].upper() if text.endswith(".0") else text.upper()


def _check_scale(df: pd.DataFrame) -> None:
    """Refuse z-scores that contradict the p-values, as odds ratios passed as `beta` do."""
    if "p" not in df.columns or len(df) == 0:
        return
    p = df["p"].where((df["p"] > 1e-300) & (df["p"] <= 1))
    ok = p.notna()
    if not ok.any():
        return
    z_from_p = norm.isf(p[ok] / 2)
    off = df.loc[ok, "z"].abs() > 2 * z_from_p + 2
    if off.mean() > 0.5:
        raise ValueError(
            f"{int(off.sum())} of {int(ok.sum())} z-scores are far more significant than their own p-values. "
            "Check that 'beta' is an effect or a log odds ratio (not an odds ratio) and 'se' its standard error."
        )


def _make_ids_unique(df: pd.DataFrame, notes: list[str]) -> None:
    """Give repeated rsids (multi-allelic sites, '.') an id of their own.

    Credible-set membership is reported by id, so two rows sharing one would both be
    reported as members when only one is.
    """
    df["rsid"] = df["rsid"].fillna(".").astype(str)
    repeated = df["rsid"].duplicated(keep=False)
    if not repeated.any():
        return
    cols = [c for c in ("chr", "pos", "a1", "a2") if c in df.columns]
    names = df.loc[repeated, ["rsid", *cols]].apply(
        lambda r: "_".join([r["rsid"], ":".join(
            str(int(r[c])) if c == "pos" and pd.notna(r[c]) else str(r[c]) for c in cols)]).rstrip("_"), axis=1)
    if names.duplicated().any():
        example = names[names.duplicated()].iloc[0]
        raise ValueError(f"The same variant appears more than once ({example}). Repeated rows split its probability "
                         "between them: keep one row per variant, or add a1/a2 columns if these are different alleles.")
    df.loc[repeated, "rsid"] = names
    notes.append(f"{int(repeated.sum())} rows share an rsid with another row. Position and alleles were added to "
                 "their names to tell them apart.")


def _read_delimited(path: Path) -> pd.DataFrame:
    """Try TSV then CSV then whitespace-delimited."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    for sep in ["\t", ",", r"\s+"]:
        try:
            # Skip '##' metadata only: a header such as '#CHROM' is the header.
            with open(path, encoding="utf-8-sig") as handle:
                lines = [line for line in handle if line.strip() and not line.startswith("##")]
            # Older files put a plain '# comment' first; a header has the separator in it.
            while len(lines) > 1 and lines[0].startswith("# "):
                lines.pop(0)
            df = pd.read_csv(io.StringIO("".join(lines)), sep=sep, engine="python")
            if df.shape[1] > 1:
                return df
        except Exception:
            continue
    raise ValueError(f"Could not parse {path} as TSV, CSV, or whitespace-delimited text.")


def _alias(df: pd.DataFrame, mapping: dict[str, str]) -> None:
    """Rename columns in-place using alias mapping (only if target not already present)."""
    for old, new in mapping.items():
        if old in df.columns and new not in df.columns:
            df.rename(columns={old: new}, inplace=True)


# ---------------------------------------------------------------------------
# LD matrix
# ---------------------------------------------------------------------------


def load_ld(path: Path, n_variants: int, rsids: list[str] | None = None,
            notes: list[str] | None = None) -> np.ndarray:
    """Load a pre-computed LD (correlation) matrix.

    Accepts:
      - ``.npy`` files: loaded directly via ``np.load``
      - ``.tsv`` / ``.csv`` / ``.txt`` files: loaded via pandas, with or without
        variant names in the first row, the first column, or both

    The matrix must be square with dimension == n_variants. When the file names its
    variants and ``rsids`` is given, the matrix is put in the order of ``rsids``.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"LD matrix not found: {path}")
    names: list[str] | None = None
    if path.suffix == ".npy":
        R = np.load(path)
    else:
        table = pd.read_csv(path, sep="," if path.suffix == ".csv" else None, header=None, engine="python", dtype=str)
        row_names = pd.to_numeric(table.iloc[1:, 0], errors="coerce").isna().any() if len(table) > 1 else False
        col_names = pd.to_numeric(table.iloc[0, 1:], errors="coerce").isna().any() if table.shape[1] > 1 else False
        if col_names:
            names = [str(v).strip() for v in table.iloc[0, 1 if row_names else 0:]]
        elif row_names:
            names = [str(v).strip() for v in table.iloc[:, 0]]
        body = table.iloc[1 if col_names else 0:, 1 if row_names else 0:]
        try:
            R = body.astype(float).values
        except ValueError as exc:
            raise ValueError(f"LD matrix contains a value that is not a number: {exc}") from exc

    R = np.asarray(R, dtype=float)

    if R.ndim != 2 or R.shape[0] != R.shape[1]:
        raise ValueError(f"LD matrix must be square; got shape {R.shape}")

    if names and rsids and set(rsids) <= set(names) and len(set(names)) == len(names):
        order = [names.index(r) for r in rsids]
        if order != list(range(len(names))) and notes is not None:
            notes.append("The LD matrix was put in the order of the summary statistics using its variant names"
                         + (f", leaving out {len(names) - len(order)} variants that have no summary statistics."
                            if len(names) > len(order) else "."))
        R = R[np.ix_(order, order)]
    elif names and rsids and len(names) == n_variants and set(names) & set(rsids):
        missing = [r for r in rsids if r not in set(names)]
        raise ValueError(f"The LD matrix has no row for {len(missing)} variants of the summary statistics "
                         f"(first: {missing[0]}).")

    if R.shape[0] != n_variants:
        raise ValueError(
            f"LD matrix dimension ({R.shape[0]}) != number of variants in sumstats ({n_variants}). "
            "Ensure the LD matrix rows/columns correspond to the variants in the same order."
        )
    if not np.isfinite(R).all():
        raise ValueError(f"LD matrix has {int((~np.isfinite(R)).sum())} missing or infinite values. They come from "
                         "variants with no variation in the reference panel: remove those variants from both files.")
    if np.abs(R).max() > 1.01 or np.abs(np.diag(R) - 1.0).max() > 0.05:
        raise ValueError("The LD file is not a correlation matrix: the diagonal must be 1 and no value may exceed 1. "
                         "It may be a covariance matrix or D'.")
    asymmetry = np.abs(R - R.T).max()
    if notes is not None and 0.01 < asymmetry <= 0.25:
        notes.append(f"The LD matrix is not quite symmetric (largest difference {asymmetry:.2f}); the two halves were averaged.")
    if asymmetry > 0.25:
        raise ValueError("LD matrix is not symmetric, so its rows and columns are in different orders "
                         "or half of it is missing.")
    off = R[~np.eye(len(R), dtype=bool)]
    if notes is not None and len(R) >= 10 and off.size and off.min() >= 0 and np.linalg.eigvalsh((R + R.T) / 2)[0] >= -1e-8:
        notes.append("The LD matrix has no negative value. If it holds r² instead of signed r, the results are wrong: "
                     "check how it was made.")

    # Clip to [-1, 1] to guard against floating-point drift
    R = np.clip(R, -1.0, 1.0)
    # Ensure exact symmetry
    R = (R + R.T) / 2.0
    np.fill_diagonal(R, 1.0)
    return R


def ld_mismatch_warning(z: np.ndarray, R: np.ndarray) -> str | None:
    """Compare each variant in strong LD (|r| >= 0.8) with the lead variant.

    With matching LD, z_j is about r * z_lead with variance 1 - r^2. Another sign means
    that an effect allele, or the LD matrix, is coded the other way round.
    """
    lead = int(np.argmax(np.abs(z)))
    r = R[lead]
    linked = (np.abs(r) >= 0.8) & (np.arange(len(z)) != lead)
    residual = np.abs(z - r * z[lead]) / np.sqrt(np.maximum(1 - r ** 2, 1e-3) + 0.05)
    flipped = linked & (np.sign(z) != np.sign(r * z[lead])) & (residual > 5)
    if not flipped.any():
        return None
    return (f"{int(flipped.sum())} of {int(linked.sum())} variants in strong LD with the lead variant have an effect in "
            "the opposite direction to what the LD matrix predicts. The effect alleles of the summary statistics and "
            "the LD matrix do not match, or the matrix comes from a different population. Extra credible sets here "
            "are likely to be artefacts.")
