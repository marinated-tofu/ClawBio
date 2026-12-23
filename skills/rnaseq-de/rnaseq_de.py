#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import math
import shlex
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

from scipy.stats import t as _t_dist

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from clawbio.common.report import write_result_json
from clawbio.common.reproducibility import (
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


PADJ_CUTOFF = 0.05
LFC_CUTOFF = 1.0


def _sep_for(path: Path) -> str:
    return "\t" if path.suffix.lower() == ".tsv" else ","


def parse_formula_terms(formula: str) -> list[str]:
    f = formula.strip()
    if not f.startswith("~"):
        raise ValueError("Formula must start with '~', for example: '~ condition'")
    rhs = f[1:].strip()
    if not rhs:
        raise ValueError("Formula must include at least one design factor")
    terms = [term.strip() for term in rhs.split("+") if term.strip()]
    if not terms:
        raise ValueError("Could not parse formula terms")
    unsupported = [t for t in terms if t.isdigit() or any(ch in t for ch in ":*^|()-")]
    if unsupported:
        raise ValueError(
            f"Unsupported formula term(s) {unsupported}: only additive designs of metadata "
            "columns are supported, e.g. '~ batch + condition' (no interactions, no '0 +'). "
            "For an interaction question, combine the factors into one column (e.g. "
            "'group' = genotype_treatment) and contrast its levels, or use DESeq2 directly."
        )
    return list(dict.fromkeys(terms))


def parse_contrast(contrast: str) -> tuple[str, str, str]:
    parts = [part.strip() for part in contrast.split(",")]
    if len(parts) != 3 or any(not part for part in parts):
        raise ValueError("Contrast must be: factor,numerator,denominator")
    if parts[1] == parts[2]:
        raise ValueError("Contrast numerator and denominator are the same level")
    return parts[0], parts[1], parts[2]


_GENE_ID_COLUMNS = ("gene_id", "Geneid", "gene", "GENEID", "GeneID")
_GENE_NAME_COLUMNS = ("gene_name", "gene_symbol", "GeneName", "symbol")


def _select_gene_id_column(columns: pd.Index) -> str:
    for name in _GENE_ID_COLUMNS:
        if name in columns:
            return name
    if len(columns) == 0:
        raise ValueError("Count matrix is missing a gene identifier column")
    return str(columns[0])


# Two tolerances for recognising a matrix that has already been normalised. TPM and CPM
# sum to one million per sample by definition; raw library sizes never agree this closely.
_PER_MILLION = 1_000_000.0
_EQUAL_LIBRARY_RTOL = 0.005
# log2(CPM + 1) and log2(TPM + 1) cannot exceed log2(1e6 + 1) = 19.93.
_LOG2_PER_MILLION_MAX = 20.0


def reject_normalised_values(counts: pd.DataFrame) -> None:
    """Refuse TPM, CPM and log-scale matrices: the count model needs raw counts.

    Fractional values alone are accepted, because salmon and RSEM report estimated
    counts with decimals. They are rounded, as DESeq2's tximport route does.
    """
    values = counts.to_numpy(dtype=float)
    fractional = bool((values != np.round(values)).any())
    totals = values.sum(axis=0)
    advice = " Supply the raw (or salmon/RSEM estimated) count matrix from the quantification step."
    if fractional and values.max() < _LOG2_PER_MILLION_MAX:
        raise ValueError(
            f"Values look log-transformed or normalised (fractional, maximum {values.max():.2f}), "
            "not raw counts." + advice
        )
    if np.allclose(totals, _PER_MILLION, rtol=_EQUAL_LIBRARY_RTOL):
        raise ValueError(
            "Every sample sums to about 1,000,000, so these are TPM or CPM values, "
            "not raw counts." + advice
        )
    if fractional and np.allclose(totals, totals.mean(), rtol=1e-6):
        raise ValueError(
            "Every sample has the same total with fractional values, so the matrix has "
            "already been normalised for library size." + advice
        )


def _first(items: list, n: int = 5) -> str:
    shown = ", ".join(map(str, items[:n]))
    return shown + (f" and {len(items) - n} more" if len(items) > n else "")


def load_counts(path: Path) -> pd.DataFrame:
    sep = _sep_for(path)
    df = pd.read_csv(path, sep=sep)
    if df.shape[1] < 3:
        raise ValueError("Count matrix must have one gene column and at least two samples")
    gene_col = _select_gene_id_column(df.columns)
    drop = [col for col in _GENE_NAME_COLUMNS if col in df.columns and col != gene_col]
    counts = df.drop(columns=drop).set_index(gene_col)
    counts.index.name = gene_col
    counts = counts.apply(pd.to_numeric, errors="coerce")
    if counts.isna().any().any():
        bad = [str(c) for c in counts.columns[counts.isna().any()]]
        raise ValueError(
            f"Count matrix contains non-numeric entries (blank or text) in column(s): {_first(bad)}. "
            "Remove annotation columns (Chr, Start, Length, ...) and fill or drop blank cells; "
            "a blank is not a zero."
        )
    if np.isinf(counts.to_numpy(dtype=float)).any():
        raise ValueError("Count matrix contains infinite values")
    if (counts < 0).any().any():
        raise ValueError("Count matrix contains negative counts")
    counts.index = counts.index.astype(str)
    counts.columns = counts.columns.astype(str)
    duplicated = list(dict.fromkeys(counts.index[counts.index.duplicated()]))
    if duplicated:
        raise ValueError(
            f"Duplicate gene identifiers: {_first(duplicated)}. Use unique IDs (e.g. Ensembl), "
            "or sum the duplicate rows if they are the same gene."
        )
    empty = [c for c in counts.columns if counts[c].sum() == 0]
    if empty:
        raise ValueError(f"Sample(s) with zero total counts: {_first(empty)}. Remove them and rerun.")
    reject_normalised_values(counts)
    return counts


def load_metadata(path: Path) -> pd.DataFrame:
    sep = _sep_for(path)
    metadata = pd.read_csv(path, sep=sep)
    if "sample_id" not in metadata.columns:
        raise ValueError("Metadata must include a 'sample_id' column")
    metadata = metadata.copy()
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    duplicated = list(metadata.loc[metadata["sample_id"].duplicated(), "sample_id"].unique())
    if duplicated:
        raise ValueError(f"Metadata lists sample_id more than once: {_first(duplicated)}")
    metadata = metadata.set_index("sample_id")
    metadata.index.name = "sample_id"
    return metadata


def align_and_validate(
    counts: pd.DataFrame,
    metadata: pd.DataFrame,
    formula_terms: list[str],
    factor: str,
    numerator: str,
    denominator: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    missing_samples = [sample for sample in counts.columns if sample not in metadata.index]
    if missing_samples:
        raise ValueError(f"Metadata missing samples: {missing_samples[:5]}")
    metadata = metadata.loc[counts.columns].copy()
    metadata.index = metadata.index.astype(str)
    metadata.index.name = "sample_id"

    for term in formula_terms:
        if term not in metadata.columns:
            raise ValueError(f"Formula term '{term}' not found in metadata")
    if factor not in metadata.columns:
        raise ValueError(f"Contrast factor '{factor}' not found in metadata")
    if factor not in formula_terms:
        raise ValueError(
            f"Contrast factor '{factor}' is not in the formula; add it, "
            f"e.g. '~ {' + '.join([*formula_terms, factor])}'"
        )
    for term in formula_terms:
        blank = list(metadata.index[metadata[term].isna()])
        if blank:
            raise ValueError(
                f"Metadata column '{term}' is blank for sample(s): {_first(blank)}. "
                "Fill the value in or remove the sample from both files."
            )

    groups = metadata[factor].astype(str)
    if numerator not in set(groups):
        raise ValueError(f"Contrast numerator '{numerator}' not present in {factor}")
    if denominator not in set(groups):
        raise ValueError(f"Contrast denominator '{denominator}' not present in {factor}")

    n_num = int((groups == numerator).sum())
    n_den = int((groups == denominator).sum())
    if n_num < 2 or n_den < 2:
        raise ValueError("Contrast groups need at least 2 samples each")

    check_design(metadata, formula_terms, factor)
    return counts, metadata


def is_continuous(column: pd.Series) -> bool:
    """Treat a numeric column as a covariate (age, RIN) rather than as labels (batch 1/2/3).

    Fractional values, or more distinct values than half the samples, mean a measurement.
    One factor level per sample would leave nothing to estimate the contrast from.
    """
    if not pd.api.types.is_numeric_dtype(column) or pd.api.types.is_bool_dtype(column):
        return False
    values = column.astype(float)
    return bool((values != values.round()).any() or values.nunique() > len(values) / 2)


def continuous_terms(metadata: pd.DataFrame, formula_terms: list[str], factor: str) -> list[str]:
    return [t for t in formula_terms if t != factor and is_continuous(metadata[t])]


def _standardise(column: pd.Series) -> pd.Series:
    values = column.astype(float)
    spread = values.std(ddof=0)
    return (values - values.mean()) / (spread if spread > 0 else 1.0)


def check_design(metadata: pd.DataFrame, formula_terms: list[str], factor: str) -> None:
    """Refuse a design in which the contrast cannot be separated from another term."""
    numeric = continuous_terms(metadata, formula_terms, factor)
    blocks = {
        term: (
            _standardise(metadata[term]).to_frame()
            if term in numeric
            else pd.get_dummies(metadata[term].astype(str), drop_first=True)
        ).to_numpy(dtype=float)
        for term in formula_terms
    }

    def rank(terms: list[str]) -> tuple[int, int]:
        matrix = np.column_stack([np.ones(len(metadata)), *(blocks[t] for t in terms)])
        return int(np.linalg.matrix_rank(matrix)), matrix.shape[1]

    constant = [t for t in formula_terms if metadata[t].nunique() < 2]
    if constant:
        raise ValueError(f"Formula term(s) with a single value cannot be modelled: {_first(constant)}")
    others = [t for t in formula_terms if t != factor]
    full_rank, columns = rank(formula_terms)
    if full_rank < columns:
        raise ValueError(
            f"The design is confounded (not full rank): '{factor}' cannot be separated from "
            f"{', '.join(repr(t) for t in others)}, because the groups do not overlap. "
            "No statistical method can recover the contrast from these samples, and dropping "
            "the covariate would report its effect as the contrast. Balance the design with "
            "new samples, or present the result as uninterpretable."
        )
    if full_rank >= len(metadata):
        raise ValueError(
            f"The design uses all {len(metadata)} samples to fit {columns} coefficients, "
            "leaving no residual degrees of freedom to estimate variability"
        )


_DONOR_COLUMNS = {
    "donor", "donor_id", "patient", "patient_id", "subject", "subject_id",
    "individual", "individual_id", "participant", "participant_id", "mouse", "mouse_id",
    "animal", "animal_id",
}


def design_warnings(
    metadata: pd.DataFrame,
    dropped_samples: list[str],
    formula_terms: list[str],
    factor: str,
    numerator: str,
    denominator: str,
    counts: pd.DataFrame,
) -> list[str]:
    """Facts about this input that change how far the result can be trusted."""
    notes: list[str] = []
    groups = metadata[factor].astype(str)
    sizes = {level: int((groups == level).sum()) for level in (numerator, denominator)}
    small = [f"{level} (n={n})" for level, n in sizes.items() if n < 3]
    if small:
        notes.append(
            f"Fewer than 3 replicates in {', '.join(small)}: dispersion is poorly estimated "
            "and most true changes will be missed."
        )
    if dropped_samples:
        notes.append(f"Metadata sample(s) with no column in the count matrix, not analysed: {_first(dropped_samples)}.")
    in_contrast = metadata[groups.isin([numerator, denominator])]
    for column in metadata.columns:
        if column.lower() not in _DONOR_COLUMNS or column in formula_terms:
            continue
        repeated = in_contrast[column].dropna()
        if not repeated.duplicated().any():
            continue
        within = in_contrast.groupby([column, factor], observed=True).size().max() > 1
        notes.append(
            f"'{column}' repeats across samples but is not in the formula, so samples from one "
            f"{column} are counted as independent replicates. "
            + (
                "Some repeats are in the same group (technical replicates or several cell "
                "types): sum them, or analyse one cell type at a time, or p-values are too small."
                if within
                else f"The design is paired: use '~ {column} + {' + '.join(formula_terms)}'."
            )
        )
    values = counts.to_numpy(dtype=float)
    if (values != np.round(values)).any():
        notes.append(
            "Counts are fractional and were rounded to integers. This is right for salmon/RSEM "
            "estimated counts and wrong for FPKM/RPKM, which this check cannot tell apart."
        )
    totals = values.sum(axis=0)
    if totals.max() > 10 * totals.min():
        notes.append(
            f"Library sizes differ more than 10-fold ({totals.min():,.0f} to {totals.max():,.0f}): "
            f"check sample '{counts.columns[int(totals.argmin())]}' for a failed library."
        )
    for term in continuous_terms(metadata, formula_terms, factor):
        notes.append(
            f"'{term}' is numeric and was modelled as a continuous covariate. "
            "If its numbers are labels, rewrite them as text (e.g. B1, B2)."
        )
    return notes


def compute_qc(counts: pd.DataFrame) -> pd.DataFrame:
    lib_sizes = counts.sum(axis=0)
    detected_genes = (counts > 0).sum(axis=0)
    qc = pd.DataFrame(
        {
            "sample_id": counts.columns,
            "library_size": lib_sizes.values,
            "detected_genes": detected_genes.values,
        }
    )
    return qc


def filter_low_counts(counts: pd.DataFrame, min_count: int, min_samples: int) -> pd.DataFrame:
    mask = (counts >= min_count).sum(axis=1) >= min_samples
    filtered = counts.loc[mask].copy()
    if filtered.shape[0] < 2:
        raise ValueError("Too few genes after low-count filtering; relax thresholds")
    return filtered


def cpm_log1p(counts: pd.DataFrame) -> pd.DataFrame:
    lib_sizes = counts.sum(axis=0)
    cpm = counts.div(lib_sizes, axis=1) * 1_000_000.0
    return np.log1p(cpm)


def run_pca(norm_log_counts: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    model = PCA(n_components=2)
    matrix = norm_log_counts.T.values
    coords = model.fit_transform(matrix)
    pca_df = pd.DataFrame(
        {
            "sample_id": norm_log_counts.columns,
            "PC1": coords[:, 0],
            "PC2": coords[:, 1],
        }
    )
    return pca_df, model.explained_variance_ratio_


def _bh_fdr(pvalues: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg adjusted p-values. Missing p-values stay missing and do not count as tests."""
    pvalues = np.asarray(pvalues, dtype=float)
    missing = np.isnan(pvalues)
    if missing.any():
        out = np.full(len(pvalues), np.nan)
        out[~missing] = _bh_fdr(pvalues[~missing])
        return out
    n = len(pvalues)
    order = np.argsort(pvalues)
    ranked = pvalues[order]
    adj = np.empty(n, dtype=float)
    prev = 1.0
    for i in range(n - 1, -1, -1):
        rank = i + 1
        value = ranked[i] * n / rank
        prev = min(prev, value)
        adj[i] = prev
    out = np.empty(n, dtype=float)
    out[order] = np.clip(adj, 0, 1)
    return out


def de_simple(
    counts: pd.DataFrame,
    metadata: pd.DataFrame,
    factor: str,
    numerator: str,
    denominator: str,
) -> pd.DataFrame:
    groups = metadata[factor].astype(str)
    num_samples = groups[groups == numerator].index
    den_samples = groups[groups == denominator].index

    cpm = counts.div(counts.sum(axis=0), axis=1) * 1_000_000.0
    log_cpm = np.log2(cpm + 1.0)

    x_num = log_cpm[num_samples]
    x_den = log_cpm[den_samples]

    mean_num = x_num.mean(axis=1)
    mean_den = x_den.mean(axis=1)
    var_num = x_num.var(axis=1, ddof=1)
    var_den = x_den.var(axis=1, ddof=1)

    n_num = float(len(num_samples))
    n_den = float(len(den_samples))
    v_num = var_num / n_num
    v_den = var_den / n_den
    se = np.sqrt(v_num + v_den + 1e-12)
    t_stat = (mean_num - mean_den) / se

    # Welch-Satterthwaite degrees of freedom; clipped to ≥1 to stay on t-distribution
    dof_num = (v_num + v_den) ** 2
    dof_den = (v_num ** 2) / max(n_num - 1, 1) + (v_den ** 2) / max(n_den - 1, 1)
    dof = np.where(dof_den > 0, dof_num / dof_den, 1.0).clip(1.0)
    pvals = 2 * _t_dist.sf(np.abs(t_stat), df=dof)
    # No spread in either group: the t statistic is undefined, not infinitely significant.
    pvals = np.where((var_num + var_den) < 1e-18, np.nan, pvals)
    padj = _bh_fdr(pvals)

    base_mean = cpm.mean(axis=1)
    log2fc = mean_num - mean_den

    result = pd.DataFrame(
        {
            "gene": counts.index,
            "baseMean": base_mean.values,
            "log2FoldChange": log2fc.values,
            "log2FoldChange_unshrunk": log2fc.values,
            "pvalue": pvals,
            "padj": padj,
        }
    ).sort_values("padj", ascending=True)
    return result


_LN2 = math.log(2)


# On well-behaved data the shrunken estimate exceeds the unshrunk one by at most a few
# thousandths of a log2 unit (seen with 600 simulated genes), so this only catches failures.
SHRINKAGE_GROWTH_TOLERANCE = 0.05
MAX_FAILED_SHRINKAGE = 0.05


def failed_shrinkage(shrunk: pd.Series, unshrunk: pd.Series) -> pd.Series:
    """Genes whose shrunken log2 fold change is larger than, or opposite to, the estimate.

    Shrinkage pulls towards zero. PyDESeq2's optimiser can stop at a wrong optimum: on the
    bundled demo it turned counts of 90 vs 92 into a log2 fold change of 1.47.
    """
    grew = shrunk.abs() > unshrunk.abs() + SHRINKAGE_GROWTH_TOLERANCE
    flipped = (np.sign(shrunk) != np.sign(unshrunk)) & (shrunk.abs() > SHRINKAGE_GROWTH_TOLERANCE)
    return (grew | flipped | (shrunk.isna() & unshrunk.notna())).astype(bool)


def _try_de_pydeseq2(
    counts: pd.DataFrame,
    metadata: pd.DataFrame,
    formula_terms: list[str],
    factor: str,
    numerator: str,
    denominator: str,
) -> tuple[pd.DataFrame, dict[str, str | bool]] | None:
    try:
        import pydeseq2
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats
    except Exception:
        return None

    md = metadata.copy()
    numeric = continuous_terms(md, formula_terms, factor)
    for term in formula_terms:
        if term in numeric:
            # Centred and scaled for the optimiser; the contrast's coefficient is unchanged.
            md[term] = _standardise(md[term])
        elif term == factor:
            observed = pd.Series(md[term].astype(str)).dropna().tolist()
            ordered_levels = [denominator] + [level for level in dict.fromkeys(observed) if level != denominator]
            md[term] = pd.Categorical(md[term].astype(str), categories=ordered_levels, ordered=True)
        else:
            md[term] = md[term].astype(str).astype("category")

    cts = counts.T.round().astype(int)

    design = "~ " + " + ".join(formula_terms)
    try:
        dds = DeseqDataSet(
            counts=cts,
            metadata=md,
            design=design,
            refit_cooks=True,
            quiet=True,
        )
    except TypeError:
        dds = DeseqDataSet(
            counts=cts,
            metadata=md,
            design_factors=formula_terms,
            refit_cooks=True,
            quiet=True,
        )

    try:
        dds.deseq2()
        stats = DeseqStats(dds, contrast=[factor, numerator, denominator], quiet=True)
        stats.summary()
    except Exception as exc:
        # Some pydeseq2 releases crash inside their own machinery on valid
        # input (e.g. 0.5.0/0.5.1 with recent anndata raise a bare IndexError
        # in fit_genewise_dispersions). Surface why the backend died instead
        # of letting an opaque internal traceback escape (issue #365).
        raise RuntimeError(
            f"The pydeseq2 backend failed (pydeseq2 "
            f"{getattr(pydeseq2, '__version__', 'unknown')}): "
            f"{type(exc).__name__}: {exc}. "
            "If this persists, rerun with --backend simple for Welch-t "
            "statistics instead of DESeq2; that test ignores every formula term "
            "except the contrast factor."
        ) from exc

    shrinkage = {
        "lfc_shrinkage_applied": False,
        "lfc_shrinkage_coeff": "",
        "lfc_shrinkage_note": "",
    }
    unshrunk = stats.results_df["log2FoldChange"].copy()
    # DeseqStats.lfc_shrink(coeff) REPLACES results_df["log2FoldChange"]
    # with that single coefficient's column. That is only the requested
    # contrast when the design's reference level is the contrast denominator
    # and the coefficient is exactly factor[T.numerator]. Shrink only when
    # both hold; otherwise publish the unshrunk Wald MLE for the requested
    # contrast and say so loudly (issue #365, defect 4).
    coeff = _resolve_shrinkage_coeff(dds, factor, numerator)
    if not coeff:
        shrinkage["lfc_shrinkage_note"] = (
            "No pydeseq2 coefficient exactly matches the requested contrast "
            f"(expected '{factor}[T.{numerator}]' with '{denominator}' as the "
            "reference level); publishing the unshrunk Wald MLE for the "
            "requested contrast."
        )
        warnings.warn(shrinkage["lfc_shrinkage_note"], stacklevel=2)
    elif not _coefficient_matches_contrast(stats, dds, coeff):
        shrinkage["lfc_shrinkage_note"] = (
            f"Resolved coefficient '{coeff}' does not reproduce the requested "
            "contrast's MLE log2FoldChange; refusing LFC shrinkage and "
            "publishing the unshrunk Wald MLE for the requested contrast."
        )
        warnings.warn(shrinkage["lfc_shrinkage_note"], stacklevel=2)
    else:
        try:
            stats.lfc_shrink(coeff=coeff)
            failed = failed_shrinkage(stats.results_df["log2FoldChange"], unshrunk)
            if failed.mean() > MAX_FAILED_SHRINKAGE:
                stats.results_df["log2FoldChange"] = unshrunk
                shrinkage["lfc_shrinkage_note"] = (
                    f"Shrinkage moved {int(failed.sum())} of {len(failed)} genes away from zero, "
                    "which it must never do (the optimiser failed). Publishing the unshrunk "
                    "estimates for every gene."
                )
            else:
                stats.results_df.loc[failed, "log2FoldChange"] = unshrunk[failed]
                shrinkage["lfc_shrinkage_applied"] = True
                shrinkage["lfc_shrinkage_coeff"] = coeff
                if failed.any():
                    shrinkage["lfc_shrinkage_note"] = (
                        "Shrinkage failed for these genes, which keep the unshrunk estimate: "
                        + _first(list(failed.index[failed]))
                    )
        except Exception as exc:
            shrinkage["lfc_shrinkage_note"] = f"Attempted LFC shrinkage with '{coeff}' but failed: {exc}"
    stats.results_df["log2FoldChange_unshrunk"] = unshrunk
    res = _require_gene_column(
        stats.results_df.reset_index(), identifier_name=counts.index.name
    )
    if "baseMean" not in res.columns:
        base_mean = (counts.div(counts.sum(axis=0), axis=1) * 1_000_000.0).mean(axis=1)
        res = res.merge(base_mean.rename("baseMean"), left_on="gene", right_index=True, how="left")
    cols = ["gene", "baseMean", "log2FoldChange", "log2FoldChange_unshrunk", "pvalue", "padj"]
    keep = [col for col in cols if col in res.columns]
    return res[keep].sort_values("padj", ascending=True), shrinkage


def _require_gene_column(
    results: pd.DataFrame, identifier_name: str | None = None
) -> pd.DataFrame:
    """Return DE results with a non-empty `gene` column, or fail closed."""
    res = results.copy()
    if "gene" not in res.columns:
        hints = (*_GENE_ID_COLUMNS, str(identifier_name) if identifier_name else None, "index")
        for name in hints:
            if name and name in res.columns:
                res = res.rename(columns={name: "gene"})
                break
    if "gene" not in res.columns:
        raise ValueError("Differential expression results are missing gene identifiers")
    if res["gene"].isna().any():
        raise ValueError("Differential expression results are missing gene identifiers")
    genes = res["gene"].astype(str).str.strip()
    if (genes == "").any() or (genes.str.lower() == "nan").any():
        raise ValueError("Differential expression results are missing gene identifiers")
    return res


def _resolve_shrinkage_coeff(dds: object, factor: str, numerator: str) -> str:
    """Return the LFC coefficient that is exactly ``factor[T.numerator]``.

    Exact match only. Fuzzy suffix/substring matching can silently resolve a
    *different level's* coefficient (e.g. levels 'A' and 'AB'), which
    ``DeseqStats.lfc_shrink`` would then publish in place of the requested
    contrast (issue #365). When the exact column is absent — meaning the
    numerator is not a fitted non-reference level — return "" so the caller
    keeps the unshrunk MLE for the requested contrast.
    """
    lfc_table = getattr(getattr(dds, "varm", {}), "get", lambda *_args, **_kwargs: None)("LFC")
    columns = [str(col) for col in getattr(lfc_table, "columns", [])]
    preferred = f"{factor}[T.{numerator}]"
    return preferred if preferred in columns else ""


def _coefficient_matches_contrast(stats: object, dds: object, coeff: str) -> bool:
    """True only if ``coeff``'s MLE column equals the requested contrast's MLE.

    ``DeseqStats.lfc_shrink(coeff)`` replaces ``results_df["log2FoldChange"]``
    with that single coefficient's column, so shrinking is safe only when the
    column *is* the requested contrast. Comparing the two MLE vectors verifies
    this against the fitted model itself, without depending on pydeseq2's
    column-naming or reference-level conventions (issue #365, defect 4).
    """
    try:
        lfc_table = dds.varm["LFC"]
        coeff_mle = np.asarray(lfc_table[coeff], dtype=float) / _LN2
        contrast_mle = np.asarray(stats.results_df["log2FoldChange"], dtype=float)
        if coeff_mle.shape != contrast_mle.shape:
            return False
        return bool(
            np.allclose(coeff_mle, contrast_mle, rtol=1e-6, atol=1e-8, equal_nan=True)
        )
    except Exception:
        return False


def run_de(
    counts: pd.DataFrame,
    metadata: pd.DataFrame,
    formula_terms: list[str],
    factor: str,
    numerator: str,
    denominator: str,
    backend: str,
) -> tuple[pd.DataFrame, str, dict[str, str | bool]]:
    if backend in {"auto", "pydeseq2"}:
        pydeseq_res = _try_de_pydeseq2(counts, metadata, formula_terms, factor, numerator, denominator)
        if pydeseq_res is not None:
            return pydeseq_res[0], "pydeseq2", pydeseq_res[1]
        if backend == "pydeseq2":
            raise RuntimeError("PyDESeq2 backend requested but unavailable in this environment")

    return de_simple(counts, metadata, factor, numerator, denominator), "simple", {
        "lfc_shrinkage_applied": False,
        "lfc_shrinkage_coeff": "",
        "lfc_shrinkage_note": "LFC shrinkage is only available with the PyDESeq2 backend.",
    }


def plot_pca(pca_df: pd.DataFrame, metadata: pd.DataFrame, factor: str, var_ratio: np.ndarray, outpath: Path) -> None:
    plot_df = pca_df.merge(metadata.reset_index(), on="sample_id", how="left")
    plt.figure(figsize=(7, 5))
    for group, group_df in plot_df.groupby(factor):
        plt.scatter(group_df["PC1"], group_df["PC2"], label=str(group), s=50)
    plt.xlabel(f"PC1 ({var_ratio[0] * 100:.1f}%)")
    plt.ylabel(f"PC2 ({var_ratio[1] * 100:.1f}%)")
    plt.title("RNA-seq PCA (pre-DE)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def plot_volcano(de_results: pd.DataFrame, outpath: Path) -> None:
    df = de_results.copy()
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["log2FoldChange", "padj"])
    y = -np.log10(df["padj"].clip(lower=1e-300))
    sig = (df["padj"] < PADJ_CUTOFF) & (df["log2FoldChange"].abs() >= LFC_CUTOFF)
    plt.figure(figsize=(7, 5))
    plt.scatter(df.loc[~sig, "log2FoldChange"], y.loc[~sig], s=10, alpha=0.6)
    plt.scatter(df.loc[sig, "log2FoldChange"], y.loc[sig], s=12, alpha=0.8)
    plt.axvline(1.0, linestyle="--", linewidth=1)
    plt.axvline(-1.0, linestyle="--", linewidth=1)
    plt.axhline(-np.log10(0.05), linestyle="--", linewidth=1)
    plt.xlabel("log2 Fold Change")
    plt.ylabel("-log10 adjusted p-value")
    plt.title("Volcano Plot")
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def plot_ma(de_results: pd.DataFrame, outpath: Path) -> None:
    df = de_results.copy()
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["baseMean", "log2FoldChange", "padj"])
    x = np.log10(df["baseMean"].clip(lower=1e-6))
    y = df["log2FoldChange"]
    sig = df["padj"] < 0.05
    plt.figure(figsize=(7, 5))
    plt.scatter(x.loc[~sig], y.loc[~sig], s=10, alpha=0.6)
    plt.scatter(x.loc[sig], y.loc[sig], s=12, alpha=0.8)
    plt.axhline(0.0, linestyle="--", linewidth=1)
    plt.xlabel("log10 baseMean")
    plt.ylabel("log2 Fold Change")
    plt.title("MA Plot")
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def write_repro_files(
    output_dir: Path,
    counts_path: Path,
    metadata_path: Path,
    formula: str,
    contrast: str,
    backend: str,
    min_count: int,
    min_samples: int,
) -> None:
    # The skill refuses a non-empty --output, so the replay goes to a new subfolder.
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/rnaseq-de/rnaseq_de.py"),
            args=[
                "--counts", ReproPath(counts_path.resolve()),
                "--metadata", ReproPath(metadata_path.resolve()),
                "--formula", shlex.quote(formula),
                "--contrast", shlex.quote(contrast),
                "--backend", backend,
                "--min-count", str(min_count),
                "--min-samples", str(min_samples),
                "--output", ReproPath(output_dir / "replay", anchor="output_dir"),
            ],
            comment="Writes the replayed run to replay/ inside this report folder",
        ),
        repo_root=PROJECT_ROOT,
    )
    write_environment_yml(
        output_dir,
        env_name="clawbio-rnaseq-de",
        pip_deps=["pydeseq2"],
        conda_deps=["pandas", "numpy", "scipy", "matplotlib", "scikit-learn"],
    )


def write_output_checksums(output_dir: Path) -> None:
    """Checksum only files inside output_dir; input labels could not resolve under sha256sum -c."""
    write_checksums(
        [
            output_dir / "report.md",
            output_dir / "result.json",
            output_dir / "reproducibility" / "environment.yml",
        ]
        + sorted((output_dir / "tables").glob("*.csv"))
        + sorted((output_dir / "figures").glob("*.png")),
        output_dir,
        anchor=output_dir,
    )


def write_report(
    output_dir: Path,
    n_samples: int,
    n_genes_before: int,
    n_genes_after: int,
    formula: str,
    contrast: str,
    backend_used: str,
    de_results: pd.DataFrame,
    shrinkage_meta: dict[str, str | bool],
    calls: dict[str, int],
    group_sizes: dict[str, int],
    notes: list[str],
    is_demo: bool = False,
) -> None:
    _, numerator, denominator = parse_contrast(contrast)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    top = de_results.head(10)
    top_rows = "\n".join(
        [
            f"| {row.gene} | {row.log2FoldChange:.3f} | {row.log2FoldChange_unshrunk:.3f} "
            f"| {'n/a' if pd.isna(row.padj) else format(row.padj, '.3e')} |"
            for row in top.itertuples(index=False)
        ]
    )
    demo_line = "> **Synthetic demo data.** Gene names and counts are made up.\n\n" if is_demo else ""
    baseline = (
        "mean of DESeq2-normalised counts" if backend_used == "pydeseq2" else "mean counts per million"
    )
    report = f"""# ClawBio RNA-seq Differential Expression Report

{demo_line}**Date**: {now}
**Samples**: {n_samples}
**Genes (pre-filter)**: {n_genes_before}
**Genes (post-filter)**: {n_genes_after}
**Formula**: `{formula}`
**Contrast**: `{contrast}`
**Groups**: {numerator} n={group_sizes[numerator]}, {denominator} n={group_sizes[denominator]}
**Backend used**: `{backend_used}`
**LFC shrinkage**: `{"applied" if shrinkage_meta.get("lfc_shrinkage_applied") else "not applied"}`
"""
    if shrinkage_meta.get("lfc_shrinkage_coeff"):
        report += f"**LFC shrinkage coefficient**: `{shrinkage_meta['lfc_shrinkage_coeff']}`\n"
    if shrinkage_meta.get("lfc_shrinkage_note"):
        report += f"**LFC shrinkage note**: {shrinkage_meta['lfc_shrinkage_note']}\n"
    if notes:
        report += "\n## Warnings\n\n" + "\n".join(f"- {note}" for note in notes) + "\n"
    report += f"""

## Pre-DE QC + PCA

- QC summary: `tables/qc_summary.csv`
- PCA figure: `figures/pca.png`

## Differential Expression

A positive log2FoldChange means higher in **{numerator}** than in **{denominator}**.

| Result | Genes |
|---|---:|
| Tested | {calls["tested"]} |
| Significant (padj < {PADJ_CUTOFF}) | {calls["significant"]} |
| Significant and higher in {numerator} by 2-fold or more | {calls["up"]} |
| Significant and lower in {numerator} by 2-fold or more | {calls["down"]} |
| No adjusted p-value (not a "no change" result) | {calls["padj_missing"]} |

Genes have no adjusted p-value when the count is too low to test (DESeq2 independent
filtering), when one sample is an extreme outlier, or when the values have no spread.
The {n_genes_before - n_genes_after} gene(s) removed before testing are in `tables/filtered_genes.csv`.
`baseMean` is the {baseline}. `tables/normalized_counts.csv` holds ln(CPM + 1).

- Full results: `tables/de_results.csv`
- Volcano plot: `figures/volcano.png`
- MA plot: `figures/ma_plot.png`

### Top Genes (by adjusted p-value)

| Gene | log2FoldChange | log2FC before shrinkage | padj |
|---|---:|---:|---:|
{top_rows}

## Reproducibility

- Commands: `reproducibility/commands.sh`
- Environment: `reproducibility/environment.yml`
- Checksums: `reproducibility/checksums.sha256`

## Disclaimer

{DISCLAIMER}
"""
    (output_dir / "report.md").write_text(report, encoding="utf-8")


def count_calls(de_results: pd.DataFrame) -> dict[str, int]:
    significant = de_results["padj"] < PADJ_CUTOFF
    lfc = de_results["log2FoldChange"]
    return {
        "tested": int(len(de_results)),
        "significant": int(significant.sum()),
        "up": int((significant & (lfc >= LFC_CUTOFF)).sum()),
        "down": int((significant & (lfc <= -LFC_CUTOFF)).sum()),
        "padj_missing": int(de_results["padj"].isna().sum()),
    }


def run_analysis(
    counts_path: Path,
    metadata_path: Path,
    formula: str,
    contrast: str,
    output_dir: Path,
    backend: str = "auto",
    min_count: int = 10,
    min_samples: int = 2,
    is_demo: bool = False,
) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory '{output_dir}' is not empty. "
            "Choose a new --output path to avoid overwriting existing reports."
        )

    formula_terms = parse_formula_terms(formula)
    factor, numerator, denominator = parse_contrast(contrast)
    counts = load_counts(counts_path)
    metadata = load_metadata(metadata_path)
    dropped = [sample for sample in metadata.index if sample not in counts.columns]
    counts, metadata = align_and_validate(counts, metadata, formula_terms, factor, numerator, denominator)
    notes = design_warnings(
        metadata, dropped, formula_terms, factor, numerator, denominator, counts
    )
    groups = metadata[factor].astype(str)
    group_sizes = {level: int((groups == level).sum()) for level in (numerator, denominator)}

    n_genes_before = counts.shape[0]
    qc = compute_qc(counts)
    filtered = filter_low_counts(counts, min_count=min_count, min_samples=min_samples)
    n_genes_after = filtered.shape[0]
    norm_log = cpm_log1p(filtered)
    pca_df, var_ratio = run_pca(norm_log)
    de_results, backend_used, shrinkage_meta = run_de(
        filtered,
        metadata,
        formula_terms,
        factor,
        numerator,
        denominator,
        backend,
    )
    if backend_used == "simple":
        ignored = [t for t in formula_terms if t != factor]
        if backend == "auto":
            notes.insert(0, "PyDESeq2 is not installed, so this is a Welch t-test on log2 CPM, not DESeq2.")
        if ignored:
            notes.insert(0, (
                f"The simple backend ignored {', '.join(repr(t) for t in ignored)}: the result is "
                f"for '~ {factor}', NOT adjusted for the other formula terms. Use --backend pydeseq2."
            ))
    calls = count_calls(de_results)

    # Created only once the analysis has succeeded, so a failed run can be repeated.
    (output_dir / "figures").mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    removed = counts.loc[~counts.index.isin(filtered.index)]
    pd.DataFrame({"gene": removed.index, "total_count": removed.sum(axis=1).to_numpy()}).to_csv(
        output_dir / "tables" / "filtered_genes.csv", index=False
    )
    qc.to_csv(output_dir / "tables" / "qc_summary.csv", index=False)
    norm_log.to_csv(output_dir / "tables" / "normalized_counts.csv")
    de_results.to_csv(output_dir / "tables" / "de_results.csv", index=False)

    plot_pca(pca_df, metadata, factor, var_ratio, output_dir / "figures" / "pca.png")
    plot_volcano(de_results, output_dir / "figures" / "volcano.png")
    plot_ma(de_results, output_dir / "figures" / "ma_plot.png")

    write_repro_files(
        output_dir, counts_path, metadata_path, formula, contrast, backend, min_count, min_samples
    )
    write_report(
        output_dir,
        n_samples=counts.shape[1],
        n_genes_before=n_genes_before,
        n_genes_after=n_genes_after,
        formula=formula,
        contrast=contrast,
        backend_used=backend_used,
        de_results=de_results,
        shrinkage_meta=shrinkage_meta,
        calls=calls,
        group_sizes=group_sizes,
        notes=notes,
        is_demo=is_demo,
    )
    write_result_json(
        output_dir=output_dir,
        skill="rnaseq",
        version="0.2.0",
        summary={
            "samples": counts.shape[1],
            "genes_pre": n_genes_before,
            "genes_post": n_genes_after,
            "formula": formula,
            "contrast": contrast,
            "backend_used": backend_used,
            "effective_formula": f"~ {factor}" if backend_used == "simple" else formula,
            "group_sizes": group_sizes,
            "positive_log2fc_means": f"higher in {numerator} than in {denominator}",
            "thresholds": {"padj": PADJ_CUTOFF, "abs_log2fc": LFC_CUTOFF},
            "genes": calls,
            "warnings": notes,
            "synthetic_demo": is_demo,
            "lfc_shrinkage_applied": bool(shrinkage_meta.get("lfc_shrinkage_applied")),
            "lfc_shrinkage_coeff": str(shrinkage_meta.get("lfc_shrinkage_coeff", "")),
            "lfc_shrinkage_note": str(shrinkage_meta.get("lfc_shrinkage_note", "")),
        },
        data={
            "input": {
                "counts": counts_path.name,
                "metadata": metadata_path.name,
            },
            "tables": ["qc_summary.csv", "normalized_counts.csv", "filtered_genes.csv", "de_results.csv"],
            "figures": ["pca.png", "volcano.png", "ma_plot.png"],
            "disclaimer": DISCLAIMER,
        },
    )
    write_output_checksums(output_dir)

    return {
        "output_dir": str(output_dir),
        "samples": counts.shape[1],
        "genes_pre": n_genes_before,
        "genes_post": n_genes_after,
        "backend_used": backend_used,
        "significant_up": calls["up"],
        "significant_down": calls["down"],
        "warnings": notes,
        "lfc_shrinkage_applied": bool(shrinkage_meta.get("lfc_shrinkage_applied")),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RNA-seq differential expression (bulk + pseudo-bulk)")
    parser.add_argument("--input", help="Compatibility input as 'counts.csv,metadata.csv'")
    parser.add_argument("--counts", help="Path to counts matrix (.csv/.tsv)")
    parser.add_argument("--metadata", help="Path to sample metadata (.csv/.tsv)")
    parser.add_argument("--formula", default="~ condition", help="Design formula, e.g. '~ batch + condition'")
    parser.add_argument("--contrast", default="condition,treated,control", help="Contrast: factor,numerator,denominator")
    parser.add_argument("--backend", choices=["auto", "pydeseq2", "simple"], default="auto")
    parser.add_argument("--min-count", type=int, default=10)
    parser.add_argument("--min-samples", type=int, default=2)
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--demo", action="store_true", help="Run with bundled toy dataset")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    if args.demo:
        counts_path = here / "examples" / "demo_counts.csv"
        metadata_path = here / "examples" / "demo_metadata.csv"
        formula = "~ batch + condition"
        contrast = "condition,treated,control"
    else:
        if args.input and (not args.counts and not args.metadata):
            parts = [part.strip() for part in args.input.split(",")]
            if len(parts) != 2 or any(not part for part in parts):
                parser.error("--input for rnaseq-de must be 'counts.csv,metadata.csv'")
            counts_path = Path(parts[0])
            metadata_path = Path(parts[1])
        else:
            if not args.counts or not args.metadata:
                parser.error("Either use --demo, provide --counts/--metadata, or use --input 'counts,metadata'")
            counts_path = Path(args.counts)
            metadata_path = Path(args.metadata)
        formula = args.formula
        contrast = args.contrast

    try:
        result = run_analysis(
            counts_path=counts_path,
            metadata_path=metadata_path,
            formula=formula,
            contrast=contrast,
            output_dir=Path(args.output),
            backend=args.backend,
            min_count=args.min_count,
            min_samples=args.min_samples,
            is_demo=args.demo,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
