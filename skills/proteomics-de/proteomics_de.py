#!/usr/bin/env python3

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.checksums import sha256_hex  # noqa: E402
from clawbio.common.report import write_result_json  # noqa: E402
from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
    write_ro_crate,
)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA


DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)


SKILL_VERSION = "0.2.0"

# A protein needs this many non-missing values in at least one of the two groups before it is
# tested. Below it, one side of the fold change is made entirely of imputed numbers drawn from a
# distribution the skill invented, and the t-test's variance comes from that distribution too.
# Published Perseus workflows usually filter harder on valid values per group; the Perseus paper
# states no default figure, so none is quoted here. 2 is simply the floor at which a within-group
# variance exists at all.
DEFAULT_MIN_VALID = 2


def _sep_for(path: Path) -> str:
    return "\t" if path.suffix.lower() in (".txt", ".tsv") else ","


def parse_contrast(contrast: str) -> tuple[str, str]:
    parts = [part.strip() for part in contrast.split(",")]
    if len(parts) != 2 or any(not part for part in parts):
        raise ValueError("Contrast must be: treatment,control")
    if parts[0] == parts[1]:
        raise ValueError(
            f"Contrast compares '{parts[0]}' with itself. Give two different groups, as "
            "treatment,control."
        )
    return parts[0], parts[1]

def load_diann_output(path:Path) -> pd.DataFrame:
    """Load DIA-NN output file and extract LFQ intensity columns"""
    sep = _sep_for(path)
    diann_df = pd.read_csv(path, sep=sep, low_memory=False)
    intensity_cols = [i for i in diann_df.columns if i.endswith('.raw')]
    protein_id_col = ['Protein.Ids']
    diann_df = diann_df[protein_id_col + intensity_cols]
    
    #set index
    diann_df = diann_df.set_index(protein_id_col)
    
    if diann_df.shape[0] < 2:
        raise ValueError("Too few proteins remaining after filtering")
    return diann_df
    
def load_protein_groups(path: Path) -> pd.DataFrame:
    """Load MaxQuant proteinGroups.txt file and apply initial filtering"""
    sep = _sep_for(path)
    proteinGroups_df = pd.read_csv(path, sep=sep, low_memory=False)

    # Auto-detect contaminant column name
    contaminant_col = 'Potential contaminant' if 'Potential contaminant' in proteinGroups_df.columns else 'Contaminant'

    # Select required columns
    need_to_choose = [i for i in proteinGroups_df.columns if i.startswith('LFQ')] +\
        ['Majority protein IDs'] + ['Reverse', 'Only identified by site', contaminant_col]
    proteinGroups_df = proteinGroups_df[need_to_choose]
    proteinGroups_df['Majority protein IDs'] = proteinGroups_df['Majority protein IDs'].fillna('')

    # Contaminant removal
    print(f'Matrix contains {proteinGroups_df.shape[0]} proteins')
    print('Removing reverse, only identified by site, and potential contaminant proteins...')
    proteinGroups_df = proteinGroups_df[~((proteinGroups_df['Reverse'] == '+') |
                        (proteinGroups_df['Only identified by site'] == '+') |
                        (proteinGroups_df[contaminant_col] == '+'))]
    proteinGroups_df = proteinGroups_df.drop(columns=['Reverse', 'Only identified by site', contaminant_col])
    print(f'After contaminant removal, {proteinGroups_df.shape[0]} proteins remain ')

    # Set index
    proteinGroups_df = proteinGroups_df.set_index(['Majority protein IDs'])

    # Convert to numeric, replace 0 with NaN
    proteinGroups_df = proteinGroups_df.apply(pd.to_numeric, errors="coerce")
    proteinGroups_df = proteinGroups_df.replace(0, np.nan)

    # Remove proteins with all missing values
    proteinGroups_df = proteinGroups_df.dropna(how="all")

    if proteinGroups_df.shape[0] < 2:
        raise ValueError("Too few proteins remaining after filtering")

    print('Done!')
    return proteinGroups_df


def load_metadata(path: Path) -> pd.DataFrame:
    sep = _sep_for(path)
    metadata = pd.read_csv(path, sep=sep)
    if "sample_id" not in metadata.columns:
        raise ValueError("Metadata must include a 'sample_id' column")
    if "group" not in metadata.columns:
        raise ValueError("Metadata must include a 'group' column")

    metadata = metadata.copy()
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    metadata = metadata.set_index("sample_id")
    metadata.index.name = "sample_id"
    
    return metadata


def align_and_validate(
    proteomics_matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    treatment: str,
    control: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Clean sample names from columns (support both MaxQuant LFQ and DIA-NN raw format)
    sample_names = []
    for col in proteomics_matrix.columns:
        # Handle MaxQuant format: "LFQ intensity SampleName"
        if col.startswith("LFQ intensity "):
            sample_name = col.replace("LFQ intensity ", "")
        # Handle DIA-NN format: "SampleName.raw"
        elif col.endswith(".raw"):
            sample_name = Path(col).stem
        else:
            sample_name = col
        sample_names.append(sample_name)
    proteomics_matrix.columns = sample_names

    # Clean metadata sample ids (remove path and .raw suffix if present)
    metadata.index = metadata.index.map(lambda x: Path(x).stem if x.endswith('.raw') else x)

    # Check samples are present in metadata
    missing_samples = [sample for sample in sample_names if sample not in metadata.index]
    if missing_samples:
        raise ValueError(f"Metadata missing samples: {missing_samples[:5]}")

    # Reorder metadata to match matrix columns
    metadata = metadata.loc[sample_names].copy()
    metadata.index = metadata.index.astype(str)
    metadata.index.name = "sample_id"

    # Check groups exist
    groups = metadata["group"].astype(str)
    if treatment not in set(groups):
        raise ValueError(f"Treatment group '{treatment}' not present in metadata")
    if control not in set(groups):
        raise ValueError(f"Control group '{control}' not present in metadata")

    n_treat = int((groups == treatment).sum())
    n_ctrl = int((groups == control).sum())
    if n_treat < 2 or n_ctrl < 2:
        raise ValueError("Treatment and control groups need at least 2 samples each")

    return proteomics_matrix, metadata


def log2_transform(df: pd.DataFrame) -> pd.DataFrame:
    """Log2 transform LFQ intensities"""
    return np.log2(df)


def down_shift_imputation(log2_transformed_proteinGroups: pd.DataFrame, down_shift: float = 1.8,
                          width: float = 0.3, plot_path: Path = None,
                          seed: int = 42) -> pd.DataFrame:
    """Down-shift imputation for missing values.

    Every missing value is drawn from N(median - shift x sd, (width x sd)^2) over the whole matrix,
    the usual stand-in for "missing because it was below the detection limit". It is an assumption,
    not a measurement: a value missing for any other reason (a wrong search, a bad run, a peptide
    that does not fly) is replaced by a low number all the same.
    """
    import seaborn as sns
    import matplotlib.pyplot as plt

    rng = np.random.default_rng(seed)
    df = log2_transformed_proteinGroups.replace(-np.inf, np.nan)
    values = df.to_numpy(dtype=float)
    print('Calculating distribution of total matrix...')
    median = np.nanmedian(values)
    std = np.nanstd(values)
    mu = median - down_shift * std
    sigma = width * std
    print(f'Median: {median:.2f}, Std: {std:.2f}')
    print(f'In down-shifted distribution, mean: {mu:.2f}, std: {sigma:.2f}')

    # Vectorised: the original drew one normal variate per missing cell inside a Python loop over
    # every row and every column, which is minutes rather than seconds on a DIA matrix.
    print('Imputing missing values...')
    missing = np.isnan(values)
    filled = values.copy()
    filled[missing] = rng.normal(loc=mu, scale=sigma, size=int(missing.sum()))
    impute_df = pd.DataFrame(filled, columns=df.columns, index=df.index)
    only_imputed_vals = filled[missing]
    print(f'Done! {int(missing.sum()):,} of {missing.size:,} values imputed '
          f'({100 * missing.sum() / missing.size:.1f}%)')

    # Plot imputation distribution (combined single plot)
    if plot_path:
        original_data = values[~missing]

        plt.figure(figsize=(9, 6))

        # Plot original data in blue
        sns.histplot(original_data, kde=True, color='#1f77b4', alpha=0.5, label='Original Data')
        # Plot only imputed data in green
        sns.histplot(only_imputed_vals, kde=True, color='#2ca02c', alpha=0.5, label='Imputed Data')

        plt.title('Data Distribution: Original vs Imputed', fontsize=12)
        plt.xlabel('Log2(LFQ Intensity)', fontsize=10)
        plt.ylabel('Count', fontsize=10)
        plt.legend(fontsize=10)

        plt.tight_layout()
        plt.savefig(plot_path, dpi=200)
        plt.close()

    return impute_df


def run_pca(norm_matrix: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """Run PCA on normalized proteomics data"""
    model = PCA(n_components=2)
    matrix = norm_matrix.T.values
    coords = model.fit_transform(matrix)
    pca_df = pd.DataFrame({
        "sample_id": norm_matrix.columns,
        "PC1": coords[:, 0],
        "PC2": coords[:, 1],
    })
    return pca_df, model.explained_variance_ratio_


def _bh_fdr(pvalues: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg FDR correction"""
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


def s0_based_FDR_correction(fc_pvalue_df: pd.DataFrame, degree_of_freedom: int, fdr: float = 0.05, s0: float = 0.1) -> pd.DataFrame:
    '''
    Calculate FDR based on s0 and ta smooth threshold, and annotate regulation status
    '''
    from scipy.stats import t

    def smooth_threshold(x, ta, s0, df):
        """Calculate smoothed -log10(p) threshold for given fold change"""
        import warnings
        warnings.filterwarnings('ignore', category=RuntimeWarning)

        xp = x[x > (ta * s0)]
        xn = x[x < (-ta * s0)]

        dp = xp / ta - s0
        dn = xn / (-ta) - s0
        dp = s0 / dp
        dp = ta * (1 + dp)
        dn = s0 / dn
        dn = ta * (1 + dn)

        fp = t.cdf(dp, df)
        fn = t.cdf(dn, df)
        yp = -np.log10(2 * (1 - fp))
        yn = -np.log10(2 * (1 - fn))

        return {'negative': pd.DataFrame({'log2(FC)': xn, '-log10(p)': yn}, index=xn.index),
                'positive': pd.DataFrame({'log2(FC)': xp, '-log10(p)': yp}, index=xp.index)}

    # Normalize column names
    if 'log2FoldChange' in fc_pvalue_df.columns:
        fc_col = 'log2FoldChange'
    elif 'fc' in fc_pvalue_df.columns:
        fc_col = 'fc'
    else:
        raise ValueError("fc_pvalue_df must contain either 'log2FoldChange' or 'fc' column")

    # Calculate ta from t-distribution based on FDR
    ta = t.ppf(1 - (fdr / 2), df=degree_of_freedom)
    fc_df = fc_pvalue_df[fc_col]

    # Get threshold values
    correction_dict = smooth_threshold(fc_df, ta=ta, s0=s0, df=degree_of_freedom)

    # Merge thresholds
    thresholds = pd.Series(np.nan, index=fc_pvalue_df.index)
    thresholds.loc[correction_dict['positive'].index] = correction_dict['positive']['-log10(p)']
    thresholds.loc[correction_dict['negative'].index] = correction_dict['negative']['-log10(p)']

    # Calculate -log10(pvalue)
    fc_pvalue_df['-log10(pvalue)'] = -np.log10(fc_pvalue_df['pvalue'].clip(lower=1e-300))
    fc_pvalue_df['s0_corrected_-log10(pvalue)'] = thresholds

    # Annotate regulation status
    conditions = [
        (fc_pvalue_df[fc_col] > ta * s0) & (fc_pvalue_df['-log10(pvalue)'] >= fc_pvalue_df['s0_corrected_-log10(pvalue)']),
        (fc_pvalue_df[fc_col] < -ta * s0) & (fc_pvalue_df['-log10(pvalue)'] >= fc_pvalue_df['s0_corrected_-log10(pvalue)']),
    ]
    choices = ['upregulated', 'downregulated']
    fc_pvalue_df['regulation'] = np.select(conditions, choices, default='non significant')

    return fc_pvalue_df


def pooled_ttest_df(n_treatment: int, n_control: int) -> int:
    """Degrees of freedom of the pooled two-sample t-test: n1 + n2 - 2."""
    return max(1, n_treatment + n_control - 2)


def count_valid_values(
    raw_matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    treatment: str,
    control: str,
) -> pd.DataFrame:
    """Non-missing values per protein per group, counted *before* imputation.

    Without this the output cannot tell a fold change measured in both groups from one where a
    whole group was invented by the imputer.
    """
    groups = metadata["group"].astype(str)
    treat = raw_matrix[groups[groups == treatment].index]
    ctrl = raw_matrix[groups[groups == control].index]
    return pd.DataFrame({
        "n_valid_treatment": treat.notna().sum(axis=1).astype(int),
        "n_valid_control": ctrl.notna().sum(axis=1).astype(int),
    })


def _curve_threshold(log2fc: np.ndarray, ta: float, s0: float, df: int) -> np.ndarray:
    """-log10(p) that a protein must beat at each fold change, on the s0 curve."""
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.full(log2fc.shape, np.inf)
        positive = log2fc > ta * s0
        negative = log2fc < -ta * s0
        dp = ta * (1 + s0 / (log2fc[positive] / ta - s0))
        dn = ta * (1 + s0 / (log2fc[negative] / (-ta) - s0))
        out[positive] = -np.log10(2 * (1 - stats.t.cdf(dp, df)))
        out[negative] = -np.log10(2 * (1 - stats.t.cdf(dn, df)))
    return out


def permutation_fdr(
    matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    treatment: str,
    control: str,
    ta: float,
    s0: float,
    df: int,
    n_called: int,
    permutations: int = 250,
    seed: int = 42,
) -> dict:
    """Estimate the false discovery rate of the called set by permuting the group labels.

    The s0 curve is a per-test significance boundary, not a false discovery rate: calling it "FDR"
    because the boundary was drawn at alpha = 0.05, as this skill used to, says nothing about how
    many of the proteins past it are noise. This is the SAM / Perseus answer: relabel the samples at
    random, count how many proteins clear the same curve when there is nothing to find, and compare
    that with the real count.
    """
    groups = metadata["group"].astype(str)
    treat_index = [matrix.columns.get_loc(c) for c in groups[groups == treatment].index]
    ctrl_index = [matrix.columns.get_loc(c) for c in groups[groups == control].index]
    pool = np.array(treat_index + ctrl_index)
    n_treat = len(treat_index)
    values = matrix.to_numpy(dtype=float)

    # Which relabellings to use. With few replicates there are few distinct ones, so they are
    # enumerated exactly; the real grouping and its mirror image are excluded, because including
    # them puts the true result into the null distribution (a 3-vs-3 design has only nine other
    # splits, so one identity permutation moved the estimate visibly).
    from itertools import combinations

    pool_set = frozenset(treat_index)
    n_total = len(pool)
    exhaustive = []
    from math import comb
    if comb(n_total, n_treat) <= max(permutations, 1) * 4 and comb(n_total, n_treat) <= 20_000:
        seen: set[frozenset] = set()
        for chosen in combinations(range(n_total), n_treat):
            as_columns = frozenset(pool[list(chosen)])
            if as_columns == pool_set or as_columns == frozenset(ctrl_index):
                continue
            rest = [i for i in range(n_total) if i not in chosen]
            # A split and its mirror image give the same two-sample statistic, so counting both
            # would report twice as many "distinct relabellings" as the design has. A 3-vs-3 design
            # has 20 splits: the true one, its mirror, and nine further partitions.
            mirror = frozenset(pool[rest])
            if as_columns in seen or mirror in seen:
                continue
            seen.add(as_columns)
            exhaustive.append(np.concatenate([pool[list(chosen)], pool[rest]]))
        exhaustive = exhaustive[:permutations] if permutations else exhaustive

    rng = np.random.default_rng(seed)
    counts = []
    relabellings = exhaustive if exhaustive else None
    for index in range(len(relabellings) if relabellings is not None else permutations):
        if relabellings is not None:
            shuffled = relabellings[index]
        else:
            while True:
                shuffled = rng.permutation(pool)
                if frozenset(shuffled[:n_treat]) not in (pool_set, frozenset(ctrl_index)):
                    break
        a = values[:, shuffled[:n_treat]]
        b = values[:, shuffled[n_treat:]]
        with np.errstate(invalid="ignore"):
            _, pvalues = stats.ttest_ind(a, b, axis=1, equal_var=True, nan_policy="omit")
            log2fc = np.nanmean(a, axis=1) - np.nanmean(b, axis=1)
            neg_log_p = -np.log10(np.clip(pvalues, 1e-300, None))
            counts.append(int(np.sum(neg_log_p >= _curve_threshold(log2fc, ta, s0, df))))

    if not counts:
        return {"permutations": 0, "median_calls_under_permutation": None,
                "mean_calls_under_permutation": None, "max_calls_under_permutation": None,
                "estimated_fdr": None, "n_called": int(n_called),
                "note": ("switched off with --permutations 0" if permutations == 0 else
                         "no relabelling of this design differs from the real grouping")}
    counts_array = np.array(counts, dtype=float)
    median_false = float(np.median(counts_array))
    return {
        "permutations": len(counts),
        "exhaustive": relabellings is not None,
        "median_calls_under_permutation": median_false,
        "mean_calls_under_permutation": float(counts_array.mean()),
        "max_calls_under_permutation": int(counts_array.max()),
        "estimated_fdr": (round(min(1.0, median_false / n_called), 4) if n_called else None),
        "n_called": int(n_called),
    }


def run_differential_expression(
    matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    treatment: str,
    control: str,
    s0: float = 0.1,
    fdr: float = 0.05,
    ttest_df: int | None = None,
    valid_counts: pd.DataFrame | None = None,
    min_valid: int = DEFAULT_MIN_VALID,
) -> pd.DataFrame:
    """Pooled two-sample t-test per protein, then the s0 significance curve.

    The test is the pooled (equal-variance) t-test with df = n1 + n2 - 2, because that is the
    statistic the s0 curve is drawn for. The original ran Welch's t-test, whose degrees of freedom
    differ per protein, and then judged its p-values against a curve computed at a fixed df taken
    from a command-line flag — by default 4, whatever the real number of replicates was.
    """
    groups = metadata["group"].astype(str)
    treat_samples = groups[groups == treatment].index
    ctrl_samples = groups[groups == control].index
    n_treat, n_ctrl = len(treat_samples), len(ctrl_samples)
    df = pooled_ttest_df(n_treat, n_ctrl) if ttest_df is None else int(ttest_df)

    treat_vals = matrix[treat_samples].values
    ctrl_vals = matrix[ctrl_samples].values

    mean_treat = np.nanmean(treat_vals, axis=1)
    mean_ctrl = np.nanmean(ctrl_vals, axis=1)
    log2fc = mean_treat - mean_ctrl

    _, pvalues = stats.ttest_ind(treat_vals, ctrl_vals, axis=1, equal_var=True, nan_policy="omit")
    padj = _bh_fdr(pvalues)
    mean_intensity = np.nanmean(matrix.values, axis=1)

    result = pd.DataFrame({
        "protein_id": matrix.index,
        "mean_intensity": mean_intensity,
        "mean_treatment": mean_treat,
        "mean_control": mean_ctrl,
        "log2FoldChange": log2fc,
        "pvalue": pvalues,
        "padj": padj,
        "ttest_df": df,
    })
    if valid_counts is not None:
        counts = valid_counts.reindex(matrix.index)
        result["n_valid_treatment"] = counts["n_valid_treatment"].to_numpy()
        result["n_valid_control"] = counts["n_valid_control"].to_numpy()
        result["imputation_driven"] = (
            (result["n_valid_treatment"] < min_valid) | (result["n_valid_control"] < min_valid)
        )
    result = result.sort_values("padj", ascending=True)

    result = s0_based_FDR_correction(result, degree_of_freedom=df, fdr=fdr, s0=s0)
    result["significant_bh"] = result["padj"] < fdr
    return result


def plot_pca(pca_df: pd.DataFrame, metadata: pd.DataFrame, var_ratio: np.ndarray, outpath: Path) -> None:
    """Plot PCA figure"""
    plot_df = pca_df.merge(metadata.reset_index(), on="sample_id", how="left")
    plt.figure(figsize=(7, 5))
    for group, group_df in plot_df.groupby("group"):
        plt.scatter(group_df["PC1"], group_df["PC2"], label=str(group), s=50)
    plt.xlabel(f"PC1 ({var_ratio[0] * 100:.1f}%)")
    plt.ylabel(f"PC2 ({var_ratio[1] * 100:.1f}%)")
    plt.title("Proteomics PCA (post-imputation)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def plot_volcano(de_results: pd.DataFrame, outpath: Path, s0: float = 0.1, fdr: float = 0.05, ttest_df: int = 4) -> None:
    """Plot volcano plot with s0 smooth threshold curve"""
    from scipy.stats import t

    df = de_results.copy()
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["log2FoldChange", "pvalue"])

    # Calculate smooth threshold curve for plotting
    ta = t.ppf(1 - (fdr / 2), df=ttest_df)
    x_range = np.linspace(df["log2FoldChange"].min() - 1, df["log2FoldChange"].max() + 1, 1000)

    def get_threshold_curve(x_values, ta, s0, ttest_df):
        import warnings
        warnings.filterwarnings('ignore', category=RuntimeWarning)
        thresholds = []
        for x in x_values:
            if abs(x) <= ta * s0:
                thresholds.append(np.nan)
            else:
                if x > 0:
                    dp = x / ta - s0
                    dp = s0 / dp
                    dp = ta * (1 + dp)
                    fp = t.cdf(dp, ttest_df)
                    y = -np.log10(2 * (1 - fp))
                else:
                    dn = x / (-ta) - s0
                    dn = s0 / dn
                    dn = ta * (1 + dn)
                    fn = t.cdf(dn, ttest_df)
                    y = -np.log10(2 * (1 - fn))
                thresholds.append(y)
        return np.array(thresholds)

    threshold_curve = get_threshold_curve(x_range, ta=ta, s0=s0, ttest_df=ttest_df)

    plt.figure(figsize=(10, 7))

    # Plot points by regulation status
    colors = {
        'upregulated': '#e63946',
        'downregulated': '#1d3557',
        'non significant': '#a8dadc'
    }

    # Rename for backward compatibility
    df['threshold'] = df['s0_corrected_-log10(pvalue)']

    for status, color in colors.items():
        mask = df['regulation'] == status
        plt.scatter(
            df.loc[mask, 'log2FoldChange'],
            df.loc[mask, '-log10(pvalue)'],
            s=15,
            alpha=0.7,
            color=color,
            label=status
        )

    # Plot s0 threshold curve
    plt.plot(x_range, threshold_curve, color='black', linestyle='-', linewidth=1.5, label=f's0={s0}, FDR={fdr} threshold')

    plt.axvline(0, linestyle='-', linewidth=0.8, color='gray')
    plt.axhline(0, linestyle='-', linewidth=0.8, color='gray')

    plt.xlabel("log2 Fold Change (Treatment / Control)", fontsize=12)
    plt.ylabel("-log10 p-value", fontsize=12)
    plt.title("Proteomics Differential Expression Volcano Plot", fontsize=14)
    plt.legend(fontsize=10)
    plt.grid(alpha=0.2, linestyle='--')
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def repro_command_for_bundle(
    output_dir: Path,
    input_path: Path,
    input_type: str,
    metadata_path: Path,
    contrast: str,
    s0: float,
    fdr: float,
    ttest_df: int,
    imputation_shift: float,
    imputation_scale: float,
    min_valid: int = DEFAULT_MIN_VALID,
    permutations: int = 250,
    seed: int = 42,
) -> ReproCommand:
    """Build the structured ReproCommand for the proteomics-de reproducibility bundle."""
    return ReproCommand(
        script_path=Path("skills/proteomics-de/proteomics_de.py"),
        args=[
            "--input", ReproPath(input_path, anchor="auto"),
            "--input-type", input_type,
            "--metadata", ReproPath(metadata_path, anchor="auto"),
            "--contrast", contrast,
            "--s0", str(s0),
            "--fdr", str(fdr),
            "--ttest-df", str(ttest_df),
            "--imputation-shift", str(imputation_shift),
            "--imputation-scale", str(imputation_scale),
            "--min-valid", str(min_valid),
            "--permutations", str(permutations),
            "--seed", str(seed),
            "--output", ReproPath(output_dir / "replay", anchor="output_dir"),
        ],
        comment="Replay this ClawBio proteomics-de run",
    )


def write_repro_files(
    output_dir: Path,
    input_path: Path,
    input_type: str,
    metadata_path: Path,
    contrast: str,
    s0: float,
    fdr: float,
    ttest_df: int,
    imputation_shift: float,
    imputation_scale: float,
    min_valid: int = DEFAULT_MIN_VALID,
    permutations: int = 250,
    seed: int = 42,
) -> None:
    """Write reproducibility files (commands, environment, checksums)"""
    write_portable_commands_sh(
        output_dir,
        repro_command_for_bundle(
            output_dir, input_path, input_type, metadata_path,
            contrast, s0, fdr, ttest_df, imputation_shift, imputation_scale,
            min_valid, permutations, seed,
        ),
        repo_root=_PROJECT_ROOT,
    )

    write_environment_yml(
        output_dir,
        env_name="clawbio-proteomics-de",
        pip_deps=["pandas", "numpy", "matplotlib", "scikit-learn", "scipy", "seaborn"],
        python_version="3.10",
    )

    checksum_paths = [
        *[p for p in (output_dir / "report.md", output_dir / "result.json") if p.exists()],
        *sorted((output_dir / "tables").glob("*.csv")),
        *sorted((output_dir / "figures").glob("*.png")),
    ]
    write_checksums(checksum_paths, output_dir, anchor=output_dir)


def run_analysis(
    input_path: Path,
    input_type: str,
    metadata_path: Path,
    contrast: str,
    output_dir: Path,
    s0: float = 0.1,
    fdr: float = 0.05,
    ttest_df: int | None = None,
    imputation_shift: float = 1.8,
    imputation_scale: float = 0.3,
    min_valid: int = DEFAULT_MIN_VALID,
    permutations: int = 250,
    seed: int = 42,
) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory '{output_dir}' is not empty. "
            "Choose a new --output path to avoid overwriting existing reports."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)

    treatment, control = parse_contrast(contrast)

    # Load data
    raw_input = pd.read_csv(input_path, sep=_sep_for(input_path), low_memory=False)
    n_proteins_before = raw_input.shape[0]

    if input_type == "maxquant":
        protein_matrix = load_protein_groups(input_path)
    elif input_type == "diann":
        protein_matrix = load_diann_output(input_path)
    else:
        raise ValueError(f"Unsupported input type: {input_type}")

    metadata = load_metadata(metadata_path)
    protein_matrix, metadata = align_and_validate(protein_matrix, metadata, treatment, control)

    groups = metadata["group"].astype(str)
    n_treat = int((groups == treatment).sum())
    n_ctrl = int((groups == control).sum())
    df_from_data = pooled_ttest_df(n_treat, n_ctrl)
    if ttest_df is not None and int(ttest_df) != df_from_data:
        print(
            f"Warning: --ttest-df {ttest_df} contradicts this design: {n_treat} vs {n_ctrl} "
            f"replicates give df = {df_from_data}. Using {ttest_df} because you asked for it; "
            "drop the flag to use the design's own degrees of freedom.",
            file=sys.stderr,
        )

    # Non-missing values per group, counted before anything is imputed.
    valid_counts = count_valid_values(protein_matrix, metadata, treatment, control)
    testable = (
        (valid_counts["n_valid_treatment"] >= min_valid)
        | (valid_counts["n_valid_control"] >= min_valid)
    )
    not_tested = protein_matrix.loc[~testable]
    if int(testable.sum()) < 2:
        raise ValueError(
            f"Only {int(testable.sum())} protein(s) have at least {min_valid} measured values in "
            f"either group, so there is nothing to test. Lower --min-valid only if you accept that "
            "a fold change against an imputed group is a statement about the imputer."
        )
    if len(not_tested):
        print(f"{len(not_tested)} proteins have fewer than {min_valid} measured values in both "
              f"groups and are listed in tables/not_tested.csv instead of being tested")
    protein_matrix = protein_matrix.loc[testable]
    valid_counts = valid_counts.loc[testable]

    # Preprocessing
    log2_matrix = log2_transform(protein_matrix)

    # Imputation + plot
    imputed_matrix = down_shift_imputation(
        log2_matrix,
        down_shift=imputation_shift,
        width=imputation_scale,
        plot_path=output_dir / "figures" / "imputation_distribution.png",
        seed=seed,
    )
    n_proteins_after = imputed_matrix.shape[0]

    # PCA + plot
    pca_df, var_ratio = run_pca(imputed_matrix)
    plot_pca(pca_df, metadata, var_ratio, output_dir / "figures" / "pca.png")

    # Differential expression
    de_results = run_differential_expression(
        imputed_matrix,
        metadata,
        treatment,
        control,
        s0=s0,
        fdr=fdr,
        ttest_df=ttest_df,
        valid_counts=valid_counts,
        min_valid=min_valid,
    )
    df_used = int(de_results["ttest_df"].iloc[0])

    # How many of the called proteins would be called if the labels meant nothing
    n_called = int((de_results["regulation"] != "non significant").sum())
    fdr_estimate = permutation_fdr(
        imputed_matrix, metadata, treatment, control,
        ta=float(stats.t.ppf(1 - fdr / 2, df=df_used)), s0=s0, df=df_used,
        n_called=n_called, permutations=permutations, seed=seed,
    )

    # Volcano plot
    plot_volcano(de_results, output_dir / "figures" / "volcano.png", s0=s0, fdr=fdr,
                 ttest_df=df_used)

    # Save results
    de_results.to_csv(output_dir / "tables" / "de_results.csv", index=False)
    imputed_matrix.to_csv(output_dir / "tables" / "imputed_proteinGroups.csv")
    if len(not_tested):
        not_tested_table = not_tested.notna().sum(axis=1).rename("n_valid_total").to_frame()
        not_tested_table["n_valid_treatment"] = \
            count_valid_values(not_tested, metadata, treatment, control)["n_valid_treatment"]
        not_tested_table["n_valid_control"] = \
            count_valid_values(not_tested, metadata, treatment, control)["n_valid_control"]
        not_tested_table["reason"] = f"fewer than {min_valid} measured values in both groups"
        not_tested_table.to_csv(output_dir / "tables" / "not_tested.csv")

    # Generate top proteins tables
    upregulated = de_results[de_results['regulation'] == 'upregulated'].sort_values('log2FoldChange', ascending=False).head(10)
    downregulated = de_results[de_results['regulation'] == 'downregulated'].sort_values('log2FoldChange', ascending=True).head(10)

    # Format top upregulated table
    up_rows = []
    for _, row in upregulated.iterrows():
        up_rows.append(f"| {row['protein_id']} | {row['log2FoldChange']:.3f} | {row['-log10(pvalue)']:.3f} |")
    up_table = "\n".join(up_rows) if up_rows else "| No upregulated proteins | | |"

    # Format top downregulated table
    down_rows = []
    for _, row in downregulated.iterrows():
        down_rows.append(f"| {row['protein_id']} | {row['log2FoldChange']:.3f} | {row['-log10(pvalue)']:.3f} |")
    down_table = "\n".join(down_rows) if down_rows else "| No downregulated proteins | | |"

    n_up = int((de_results["regulation"] == "upregulated").sum())
    n_down = int((de_results["regulation"] == "downregulated").sum())
    n_imputation_driven = int(
        ((de_results["regulation"] != "non significant") & de_results["imputation_driven"]).sum()
    ) if "imputation_driven" in de_results else 0
    n_bh = int((de_results["significant_bh"] & (de_results["regulation"] != "non significant")).sum())
    estimated = fdr_estimate["estimated_fdr"]
    estimated_text = "not estimated" if estimated is None else f"{estimated:.1%}"
    median_false = fdr_estimate["median_calls_under_permutation"]
    if not fdr_estimate["permutations"]:
        fdr_paragraph = (
            f"The permutation estimate was not made ({fdr_estimate.get('note', 'unavailable')}), "
            "so the false discovery rate of this call set is unknown. Read the count above as "
            "proteins past a per-test boundary, nothing more."
        )
    else:
        how_many = (f"{fdr_estimate['permutations']} ways"
                    + (" (every distinct relabelling of this design)"
                       if fdr_estimate.get("exhaustive") else ""))
        null_calls = (f"{median_false:.0f} protein" + ("" if median_false == 1 else "s"))
        if n_called == 0:
            fdr_paragraph = (
                f"Nothing was called, so there is no false discovery rate to estimate. For scale, "
                f"relabelling the samples {how_many} and applying the same curve calls a median of "
                f"{null_calls} when there is nothing to find."
            )
        else:
            fdr_paragraph = (
                f"Relabelling the samples {how_many} and applying the same curve calls a median of "
                f"{null_calls} when there is nothing to find, which puts the false discovery rate "
                f"of this call set at about **{estimated_text}**."
            )

    # Simple report
    report = f"""# Proteomics Differential Expression Report

## Summary
- Samples: {protein_matrix.shape[1]} ({n_treat} {treatment}, {n_ctrl} {control})
- Proteins pre-filter: {n_proteins_before}
- Proteins post-filter/imputation: {n_proteins_after}
- Proteins not tested (fewer than {min_valid} measured values in both groups): {len(not_tested)}
- Contrast: `{treatment} vs {control}`
- Proteins past the s0 curve: {n_called}
  - Upregulated: {n_up}
  - Downregulated: {n_down}
  - Of those, resting on an imputed group: {n_imputation_driven}
  - Of those, also significant after Benjamini-Hochberg at {fdr}: {n_bh}

### What "past the s0 curve" does and does not mean

The curve is a per-test significance boundary drawn at alpha = {fdr} for a pooled t-test with
df = {df_used}, with the fudge factor s0 = {s0}. It is **not** a false discovery rate, and the count
above is not a count of discoveries. {fdr_paragraph} The `padj` column holds the
Benjamini-Hochberg value for each protein, and `significant_bh` says whether it clears {fdr} on
its own.

## Preprocessing
- Imputation distribution: `figures/imputation_distribution.png`
- PCA (sample clustering): `figures/pca.png`

## Differential Expression Results
- Full results: `tables/de_results.csv`
- Imputed protein matrix: `tables/imputed_proteinGroups.csv`
- Volcano plot: `figures/volcano.png`

### Top 10 Upregulated Proteins (by log2 fold change)

| Protein ID | log2FoldChange | -log10(pvalue) |
|---|---:|---:|
{up_table}

### Top 10 Downregulated Proteins (by log2 fold change)

| Protein ID | log2FoldChange | -log10(pvalue) |
|---|---:|---:|
{down_table}

## Reproducibility
- Random seed: {seed} (imputation and permutations; rerun with `--seed {seed}`)
- Commands: `reproducibility/commands.sh`
- Environment: `reproducibility/environment.yml`
- Checksums: `reproducibility/checksums.sha256`
- Provenance: `ro-crate-metadata.json`

## Disclaimer
{DISCLAIMER}
"""
    (output_dir / "report.md").write_text(report)

    write_result_json(
        output_dir=output_dir,
        skill="proteomics-de",
        version=SKILL_VERSION,
        summary={
            "samples": int(protein_matrix.shape[1]),
            "n_treatment": n_treat,
            "n_control": n_ctrl,
            "contrast": f"{treatment} vs {control}",
            "proteins_pre_filter": int(n_proteins_before),
            "proteins_tested": int(n_proteins_after),
            "proteins_not_tested": int(len(not_tested)),
            "past_s0_curve": n_called,
            "upregulated": n_up,
            "downregulated": n_down,
            "resting_on_an_imputed_group": n_imputation_driven,
            "also_significant_after_bh": n_bh,
            "estimated_fdr_by_permutation": estimated,
            "ttest_df": df_used,
            "seed": seed,
        },
        data={
            "parameters": {
                "input_type": input_type, "contrast": contrast, "s0": s0, "fdr": fdr,
                "ttest_df": df_used, "ttest_df_from_design": df_from_data,
                "imputation_shift": imputation_shift, "imputation_scale": imputation_scale,
                "min_valid": min_valid, "permutations": permutations, "seed": seed,
            },
            "permutation_fdr": fdr_estimate,
            "top_upregulated": upregulated[["protein_id", "log2FoldChange", "pvalue", "padj"]]
                .to_dict(orient="records"),
            "top_downregulated": downregulated[["protein_id", "log2FoldChange", "pvalue", "padj"]]
                .to_dict(orient="records"),
        },
        input_checksum=sha256_hex(str(input_path)),
    )

    # Write reproducibility files last, so report.md and result.json are checksummed too
    write_repro_files(
        output_dir,
        input_path=input_path,
        input_type=input_type,
        metadata_path=metadata_path,
        contrast=contrast,
        s0=s0,
        fdr=fdr,
        ttest_df=df_used,
        imputation_shift=imputation_shift,
        imputation_scale=imputation_scale,
        min_valid=min_valid,
        permutations=permutations,
        seed=seed,
    )

    print(f"Analysis complete! Output saved to: {output_dir}")
    return {
        "output_dir": str(output_dir),
        "samples": protein_matrix.shape[1],
        "proteins_pre": n_proteins_before,
        "proteins_post": n_proteins_after,
        "significant_proteins": n_called,
        "estimated_fdr_by_permutation": estimated,
        "resting_on_an_imputed_group": n_imputation_driven,
    }


# ==== Argument Parsing ====
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Minimal proteomics differential expression analysis"
    )

    parser.add_argument("--input", help="Path to input protein quantification file (MaxQuant proteinGroups.txt or DIA-NN output)")
    parser.add_argument("--input-type", choices=["maxquant", "diann"], default="maxquant",
                        help="Input file type: maxquant (default) or diann")
    parser.add_argument("--metadata", help="Path to sample metadata (.csv/.tsv)")
    parser.add_argument("--contrast", default="treated,control", help="Contrast: treatment,control")
    parser.add_argument("--s0", type=float, default=0.1, help="s0 calibration parameter (default: 0.1)")
    parser.add_argument("--fdr", type=float, default=0.05, help="False discovery rate threshold (default: 0.05)")
    parser.add_argument("--ttest-df", type=int, default=None,
                        help="Override the t-test degrees of freedom. Default: taken from the "
                             "design, n_treatment + n_control - 2. Only pass this if you know why.")
    parser.add_argument("--imputation-shift", type=float, default=1.8, help="Down-shift for imputation (default: 1.8)")
    parser.add_argument("--imputation-scale", type=float, default=0.3, help="Scale factor for imputation (default: 0.3)")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--min-valid", type=int, default=DEFAULT_MIN_VALID,
                        help=f"Measured (non-imputed) values needed in at least one group before a "
                             f"protein is tested (default: {DEFAULT_MIN_VALID})")
    parser.add_argument("--permutations", type=int, default=250,
                        help="Label permutations used to estimate the false discovery rate of the "
                             "called set (default: 250; 0 skips it)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for imputation and permutations (default: 42)")
    parser.add_argument("--demo", action="store_true", help="Run with bundled toy dataset")

    return parser


def validate_args(args, parser):
    if args.demo:
        # --demo used to overwrite --input and --metadata in silence, so a user who passed both got
        # the demo dataset's numbers for their own file.
        if args.input or args.metadata:
            parser.error(
                "--demo runs the bundled toy dataset, so --input and --metadata would be ignored. "
                "Drop --demo to analyse your own files."
            )
        here = Path(__file__).resolve().parent
        args.input = str(here / "examples" / "test_proteinGroups.txt")
        args.metadata = str(here / "examples" / "test_metadata.csv")
        args.input_type = "maxquant"

    else:
        missing = []
        if args.input is None:
            missing.append("--input")
        if args.metadata is None:
            missing.append("--metadata")
        if args.input_type is None:
            missing.append("--input-type")

        if missing:
            parser.error(f"Missing required arguments: {', '.join(missing)}")

    for flag, value in (("--s0", args.s0), ("--imputation-scale", args.imputation_scale)):
        if value < 0:
            parser.error(f"{flag} cannot be negative.")
    if not 0 < args.fdr < 1:
        parser.error("--fdr must be between 0 and 1.")
    if args.min_valid < 0:
        parser.error("--min-valid cannot be negative.")
    if args.permutations < 0:
        parser.error("--permutations cannot be negative.")

    return args

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args = validate_args(args, parser)

    result = run_analysis(
        input_path=Path(args.input),
        input_type=args.input_type,
        metadata_path=Path(args.metadata),
        contrast=args.contrast,
        output_dir=Path(args.output),
        s0=args.s0,
        fdr=args.fdr,
        ttest_df=args.ttest_df,
        imputation_shift=args.imputation_shift,
        imputation_scale=args.imputation_scale,
        min_valid=args.min_valid,
        permutations=args.permutations,
        seed=args.seed,
    )

    write_ro_crate(
        Path(args.output),
        skill_name="proteomics-de",
        skill_version=SKILL_VERSION,
        script_path="skills/proteomics-de/proteomics_de.py",
        description="Proteomics differential expression from LFQ or DIA-NN data",
        params={
            "input_type": args.input_type,
            "contrast": args.contrast,
            "s0": args.s0,
            "fdr": args.fdr,
            "ttest_df": args.ttest_df,
            "imputation_shift": args.imputation_shift,
            "imputation_scale": args.imputation_scale,
            "min_valid": args.min_valid,
            "permutations": args.permutations,
            "seed": args.seed,
            "demo": args.demo,
        },
    )

    print(pd.Series(result).to_json(indent=2))


if __name__ == "__main__":
    main()
