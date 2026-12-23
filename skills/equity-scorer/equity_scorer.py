#!/usr/bin/env python3
"""Equity Scorer: HEIM diversity metrics from VCF or ancestry data.

Usage:
    python equity_scorer.py --input <vcf_or_csv> [--pop-map <csv>] [--output <dir>]

Computes from real genotype data:
  - Observed and expected heterozygosity per population
  - Pairwise Nei's GST between all population pairs
  - PCA of genotype matrix (PC1 vs PC2)
  - Population representation statistics
  - Composite HEIM Equity Score (0-100)

Outputs a markdown report with figures and tables to the output directory.
"""

from __future__ import annotations

from pathlib import Path
import argparse
import json
import math
import sys
from collections import Counter, OrderedDict
from datetime import datetime, timezone
from itertools import combinations
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Shared library imports
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.parsers import parse_vcf_matrix
from clawbio.common.checksums import sha256_file as _sha256_file
from clawbio.common.report import write_result_json, DISCLAIMER as _DISCLAIMER
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Global population proportions (1000 Genomes superpopulations, approximate)
GLOBAL_PROPORTIONS = {
    "AFR": 0.17,
    "AMR": 0.13,
    "EAS": 0.22,
    "EUR": 0.16,
    "SAS": 0.26,
    "OCE": 0.005,
    "MID": 0.06,
}

DEFAULT_WEIGHTS = (0.35, 0.25, 0.20, 0.20)

# The continent each reference population belongs to. The geographic spread is
# a fraction of this map's length, so the two cannot disagree.
CONTINENT_MAP = {
    "AFR": "Africa",
    "AMR": "Americas",
    "EAS": "East Asia",
    "EUR": "Europe",
    "SAS": "South Asia",
    "OCE": "Oceania",
    "MID": "Middle East",
}

# The largest value expected heterozygosity (2pq) can take at a biallelic
# site, reached at p = q = 0.5. It is the denominator of the heterozygosity
# balance, so the numerator has to be an expected heterozygosity too; see
# compute_heterozygosity_balance.
MAX_EXPECTED_HET = 0.5

# The label used for a sample whose ancestry is not known, and for any label
# that is not one of the reference populations.
UNKNOWN_POP = "UNKNOWN"

# Expected heterozygosity per superpopulation, for an ancestry CSV that
# carries no genotypes. These are NOT computed from the input: they are
# published population-level estimates (1000 Genomes Project Consortium,
# 2015). They are expected heterozygosities, which is what the HEIM
# heterozygosity balance divides by MAX_EXPECTED_HET.
LITERATURE_HET = {
    "AFR": 0.35, "AMR": 0.28, "EAS": 0.25,
    "EUR": 0.27, "SAS": 0.26, "OCE": 0.30,
    "MID": 0.28, UNKNOWN_POP: 0.25,
}

# Colours for population plots (colourblind-friendly palette)
POP_COLOURS = {
    "AFR": "#E69F00",
    "AMR": "#56B4E9",
    "EAS": "#009E73",
    "EUR": "#F0E442",
    "SAS": "#0072B2",
    "OCE": "#D55E00",
    "MID": "#CC79A7",
    "UNKNOWN": "#999999",
}


# ===================================================================
# REPRODUCIBILITY BUNDLE (delegates to shared library)
# ===================================================================

def _repro_input_arg(
    value: Path,
    *,
    output_dir: Path,
    var_name: str,
    preflight: list,
):
    """Classify an input path for portable reproducibility command rendering.

    Inputs outside the repo must not be recorded as absolute paths: a
    deposited bundle would disclose the local filesystem location of a
    cohort file. They are rendered as "$<var_name>/<basename>" with a
    preflight line requiring the variable at replay time.
    """
    value = value.resolve()
    try:
        value.relative_to(_PROJECT_ROOT)
        return ReproPath(value, anchor="repo_root")
    except ValueError:
        pass

    try:
        value.relative_to(output_dir.resolve())
        return ReproPath(value, anchor="output_dir")
    except ValueError:
        preflight.append(
            ': "${%s:?Set %s to the directory containing %s}"'
            % (var_name, var_name, value.name)
        )
        return '"$%s/%s"' % (var_name, value.name)


def _write_repro_bundle(
    output_dir: Path,
    input_path: Path,
    pop_map_path: Optional[Path],
    weights: Tuple[float, ...],
    checksum_paths: List[Path],
) -> None:
    """Write commands.sh, environment.yml, and checksums.sha256 to
    <output_dir>/reproducibility/ via clawbio.common.reproducibility."""
    preflight: list = []
    args: list = [
        "--input",
        _repro_input_arg(
            input_path, output_dir=output_dir, var_name="INPUT_DIR",
            preflight=preflight,
        ),
    ]
    if pop_map_path is not None:
        args += [
            "--pop-map",
            _repro_input_arg(
                pop_map_path, output_dir=output_dir, var_name="POP_MAP_DIR",
                preflight=preflight,
            ),
        ]
    args += [
        "--output", ReproPath(output_dir, anchor="output_dir"),
        # str() round-trips floats exactly; rounding here would record a
        # different command than the one that ran.
        "--weights", ",".join(str(w) for w in weights),
    ]
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/equity-scorer/equity_scorer.py"),
            args=args,
            comment="Replay this ClawBio equity-scorer run",
            preflight=preflight,
        ),
        repo_root=_PROJECT_ROOT,
    )

    # Version bounds mirror SKILL.md "Dependencies". pip_deps stays empty:
    # the script imports clawbio.common via its own sys.path insert, so the
    # environment needs no installed clawbio package.
    write_environment_yml(
        output_dir,
        env_name="clawbio-equity-scorer",
        conda_deps=[
            "biopython>=1.82",
            "numpy>=1.24",
            "pandas>=2.0",
            "matplotlib>=3.7",
            "scikit-learn>=1.3",
        ],
        pip_deps=[],
    )

    # Checksum the derived numerical/graphical artefacts only, labelled
    # relative to output_dir so `cd <output_dir> && sha256sum -c` works.
    # report.md and result.json embed wall-clock timestamps and would never
    # re-verify; inputs live outside output_dir and are excluded (result.json
    # already records the input digest as input_checksum). The caller names
    # this run's outputs explicitly — globbing tables/ and figures/ would
    # certify stale artefacts left behind by a previous run into the same
    # directory. Figures skipped at runtime (no matplotlib) are skipped by
    # write_checksums too.
    write_checksums(checksum_paths, output_dir, anchor=output_dir)


# ===================================================================
# POPULATION LABELS
# ===================================================================

def normalise_population_label(label: object) -> str:
    """Return the canonical form of a population label.

    `AFR`, `afr` and `" Afr "` name one population, so a label is trimmed and
    upper-cased before anything is counted. Every place that reads a label out
    of a file passes it through here, and so does every public scoring helper:
    the letter case of a column must not be able to change a score.

    A blank label, or one of the spellings pandas and VCF writers use for a
    missing value, becomes `UNKNOWN` rather than a population of its own.
    """
    if label is None:
        return UNKNOWN_POP
    text = str(label).strip()
    if not text or text.lower() in ("nan", "na", "n/a", "none", "null", "."):
        return UNKNOWN_POP
    return text.upper()


def normalise_pop_counts(pop_counts: Dict[str, int]) -> "OrderedDict[str, int]":
    """Normalise the labels of a cohort's counts, merging labels that become
    equal and dropping populations with no samples.

    A population with a zero count is not in the cohort. Both the number of
    populations and the continents represented are read off these keys, so a
    label left behind with a count of zero would otherwise be counted as
    present.

    Raises:
        ValueError: a count that is negative or not a finite number.
    """
    merged: "OrderedDict[str, int]" = OrderedDict()
    for label, count in pop_counts.items():
        if isinstance(count, float) and not math.isfinite(count):
            raise ValueError(
                "population %r has a sample count that is not a finite number: %r"
                % (label, count)
            )
        count = int(count)
        if count < 0:
            raise ValueError(
                "population %r has a negative sample count: %d" % (label, count)
            )
        if count == 0:
            continue
        key = normalise_population_label(label)
        merged[key] = merged.get(key, 0) + count
    return merged


# ===================================================================
# VCF PARSING (delegates to shared library)
# ===================================================================

def parse_vcf(filepath: Path) -> Tuple[List[str], List[str], np.ndarray]:
    """Parse a VCF file into a genotype matrix.

    Delegates to ``clawbio.common.parsers.parse_vcf_matrix``.

    Returns:
        samples: list of sample IDs
        variant_ids: list of variant IDs (or CHROM:POS)
        genotype_matrix: numpy array of shape (n_samples, n_variants)
                         with values 0 (hom ref), 1 (het), 2 (hom alt), -1 (missing)
    """
    return parse_vcf_matrix(filepath)


def load_population_map(
    filepath: Optional[Path], samples: List[str]
) -> Dict[str, str]:
    """Load population assignments from a CSV or infer from sample IDs.

    The CSV should have columns: sample_id, population
    If no map is provided, infer from sample ID prefixes (e.g., AFR_001 -> AFR).
    """
    if filepath and filepath.exists():
        df = pd.read_csv(filepath)
        col_map = {}
        pop_found = False
        sid_found = False
        for col in df.columns:
            lower = col.lower().strip()
            if not pop_found and lower in ("population", "ancestry", "pop"):
                col_map[col] = "population"
                pop_found = True
            elif not pop_found and lower == "superpopulation":
                col_map[col] = "population"
                pop_found = True
            elif not sid_found and lower in ("sample_id", "sample", "id", "iid"):
                col_map[col] = "sample_id"
                sid_found = True
        df = df.rename(columns=col_map)
        # Labels are normalised on the way in, so a map written in lower case
        # and one written in upper case describe the same cohort.
        return {
            str(sid): normalise_population_label(pop)
            for sid, pop in zip(df["sample_id"], df["population"])
        }

    # Infer from sample ID prefix
    pop_map = {}
    for s in samples:
        prefix = normalise_population_label(s.split("_")[0])
        pop_map[s] = prefix if prefix in GLOBAL_PROPORTIONS else UNKNOWN_POP
    return pop_map


def parse_ancestry_csv(filepath: Path) -> pd.DataFrame:
    """Parse a CSV with sample_id and population/ancestry columns."""
    df = pd.read_csv(filepath)
    col_map = {}
    for col in df.columns:
        lower = col.lower().strip()
        if lower in ("population", "ancestry", "pop", "superpopulation"):
            col_map[col] = "population"
        elif lower in ("sample_id", "sample", "id", "iid"):
            col_map[col] = "sample_id"
    df = df.rename(columns=col_map)

    if "population" not in df.columns:
        raise ValueError(
            "No population/ancestry column found. Columns: %s" % list(df.columns)
        )
    if "sample_id" not in df.columns:
        df["sample_id"] = ["SAMPLE_%d" % i for i in range(len(df))]
    df["population"] = [normalise_population_label(v) for v in df["population"]]
    return df


# ===================================================================
# POPULATION GENETICS METRICS
# ===================================================================

def compute_allele_frequencies(
    geno_matrix: np.ndarray, pop_indices: Dict[str, List[int]]
) -> Dict[str, np.ndarray]:
    """Compute per-population allele frequencies for the alt allele.

    Args:
        geno_matrix: (n_samples, n_variants), values 0/1/2/-1
        pop_indices: dict mapping population name to list of sample indices

    Returns:
        dict mapping population name to array of alt allele frequencies (n_variants,)
    """
    afs = {}
    for pop, indices in pop_indices.items():
        sub = geno_matrix[indices, :]
        # Mask missing values
        valid = sub != -1
        allele_sum = np.where(valid, sub, 0).sum(axis=0).astype(np.float64)
        allele_count = valid.sum(axis=0) * 2  # diploid
        # Sites with no valid genotypes get NaN (not fabricated 0.0)
        with np.errstate(invalid="ignore"):
            af = np.where(allele_count == 0, np.nan, allele_sum / allele_count)
        afs[pop] = af
    return afs


def _nanmean(values: np.ndarray) -> float:
    """Mean of the non-NaN entries, or NaN when there are none.

    `np.nanmean` of an all-NaN slice is NaN with a RuntimeWarning; the warning
    is noise on a population that simply has no calls, which the caller
    reports as not measured.
    """
    if values.size == 0 or not bool(np.any(~np.isnan(values))):
        return float("nan")
    return float(np.nanmean(values))


def compute_heterozygosity(
    geno_matrix: np.ndarray, pop_indices: Dict[str, List[int]]
) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, np.ndarray], Dict[str, np.ndarray]]:
    """Compute observed and expected heterozygosity per population.

    Observed Het = fraction of heterozygous genotypes (per site, averaged)
    Expected Het = 2pq (per site, averaged)

    Returns:
        obs_het: mean observed Het per population
        exp_het: mean expected Het per population
        obs_het_per_site: per-site observed Het arrays
        exp_het_per_site: per-site expected Het arrays
    """
    afs = compute_allele_frequencies(geno_matrix, pop_indices)
    obs_het = {}
    exp_het = {}
    obs_per_site = {}
    exp_per_site = {}

    for pop, indices in pop_indices.items():
        sub = geno_matrix[indices, :]
        valid = sub != -1
        n_valid = valid.sum(axis=0).astype(np.float64)

        # Observed: count of het genotypes (value == 1)
        het_count = ((sub == 1) & valid).sum(axis=0).astype(np.float64)
        # Sites with no valid genotypes get NaN (not fabricated 0.0)
        with np.errstate(invalid="ignore"):
            site_obs_het = np.where(n_valid == 0, np.nan, het_count / n_valid)
        obs_per_site[pop] = site_obs_het
        obs_het[pop] = _nanmean(site_obs_het)

        # Expected: 2pq (NaN propagates from allele frequencies with no data)
        p = afs[pop]
        q = 1 - p
        site_exp_het = 2 * p * q
        exp_per_site[pop] = site_exp_het
        exp_het[pop] = _nanmean(site_exp_het)

    return obs_het, exp_het, obs_per_site, exp_per_site


def compute_pairwise_fst(
    geno_matrix: np.ndarray, pop_indices: Dict[str, List[int]]
) -> Tuple[pd.DataFrame, Dict[Tuple[str, str], float]]:
    """Compute pairwise FST between all population pairs.

    Uses Nei's GST approach (robust with small samples):
        Per-site: FST = (HT - HS) / HT
        where HT = 2 * p_total * (1 - p_total)  [total expected Het]
              HS = weighted mean of 2*pi*(1-pi)  [within-pop expected Het]

    Final FST = mean across all polymorphic sites (ratio of averages).

    Returns:
        fst_df: DataFrame with populations as index/columns, values = FST
        fst_dict: dict mapping (pop1, pop2) tuple to FST value
    """
    afs = compute_allele_frequencies(geno_matrix, pop_indices)
    pops = sorted(pop_indices.keys())
    n_pops = len(pops)

    fst_matrix = np.zeros((n_pops, n_pops))
    fst_dict = {}

    for i, j in combinations(range(n_pops), 2):
        pop1, pop2 = pops[i], pops[j]
        p1 = afs[pop1]
        p2 = afs[pop2]
        n1 = len(pop_indices[pop1])
        n2 = len(pop_indices[pop2])
        total_n = n1 + n2

        # Weighted mean allele frequency (pooled)
        p_total = (p1 * n1 + p2 * n2) / total_n

        # Total expected heterozygosity
        ht = 2 * p_total * (1 - p_total)

        # Within-population expected heterozygosity (weighted mean)
        hs = (n1 * 2 * p1 * (1 - p1) + n2 * 2 * p2 * (1 - p2)) / total_n

        # FST per site
        numerator = ht - hs
        denominator = ht

        # Ratio of averages across polymorphic sites
        valid = denominator > 0.001
        if valid.any():
            fst_val = float(np.sum(numerator[valid]) / np.sum(denominator[valid]))
            fst_val = max(0.0, fst_val)
        else:
            # No polymorphic sites: FST is undefined, not zero
            fst_val = np.nan

        fst_matrix[i, j] = fst_val
        fst_matrix[j, i] = fst_val
        fst_dict[(pop1, pop2)] = fst_val

    fst_df = pd.DataFrame(fst_matrix, index=pops, columns=pops)
    return fst_df, fst_dict


def compute_pca(
    geno_matrix: np.ndarray, n_components: int = 10
) -> Tuple[np.ndarray, np.ndarray]:
    """Run PCA on the genotype matrix.

    Handles missing data by mean imputation per variant.

    Returns:
        coords: (n_samples, n_components) principal component coordinates
        explained_var: explained variance ratio per component
    """
    from sklearn.decomposition import PCA

    # Mean-impute missing values per variant
    mat = geno_matrix.astype(np.float64).copy()
    for j in range(mat.shape[1]):
        col = mat[:, j]
        missing = col == -1
        if missing.any():
            valid_mean = col[~missing].mean() if (~missing).any() else 0.0
            col[missing] = valid_mean

    n_components = min(n_components, mat.shape[0], mat.shape[1])
    pca = PCA(n_components=n_components)
    coords = pca.fit_transform(mat)
    return coords, pca.explained_variance_ratio_


# ===================================================================
# HEIM EQUITY SCORE
# ===================================================================

def compute_representation_index(pop_counts: Dict[str, int]) -> dict:
    """Measure how well sample proportions match global proportions (0-1).

    A sample counts as having unknown ancestry when its label is not one of
    the reference populations in ``GLOBAL_PROPORTIONS``. `UNKNOWN` is one such
    label, but so is any cohort-specific or free-text label: a deviation from
    a global proportion can only be measured against a population the
    reference knows, so a label it does not know carries no information about
    representation and must not be read as if it did.

    The index is the documented ``1 - max_deviation_from_global_proportions``
    over the samples whose ancestry is known, scaled by the fraction of the
    cohort those samples are. The deviations are taken over the known samples
    rather than over the whole cohort so that unlabelled samples cannot flatter
    an over-represented population, and the scaling is what makes relabelling a
    known sample as unknown unable to raise the index. For a cohort in which
    every sample's ancestry is known the scaling is 1 and the index is exactly
    the documented formula.

    Returns:
        dict with keys: representation_index (float or None),
                        unknown_fraction (float),
                        unknown_labels (list of str),
                        warning (str or None)
    """
    counts = normalise_pop_counts(pop_counts)
    total = sum(counts.values())
    if total == 0:
        return {
            "representation_index": None,
            "unknown_fraction": 0.0,
            "unknown_labels": [],
            "warning": "No samples provided.",
        }

    unknown_labels = sorted(k for k in counts if k not in GLOBAL_PROPORTIONS)
    unknown_count = sum(counts[k] for k in unknown_labels)
    unknown_fraction = unknown_count / total
    labels_note = ", ".join(unknown_labels)

    if unknown_fraction > 0.5:
        return {
            "representation_index": None,
            "unknown_fraction": round(unknown_fraction, 3),
            "unknown_labels": unknown_labels,
            "warning": (
                "%.1f%% of samples have an ancestry that is not one of the "
                "reference populations (%s). Representation index is "
                "unreliable and has been set to None. Provide a population "
                "map using the reference labels (%s) to resolve."
                % (unknown_fraction * 100, labels_note,
                   ", ".join(GLOBAL_PROPORTIONS))
            ),
        }

    # unknown_fraction <= 0.5 and total > 0, so at least one sample is known.
    known_total = total - unknown_count
    max_deviation = 0.0
    for pop, global_prop in GLOBAL_PROPORTIONS.items():
        sample_prop = counts.get(pop, 0) / known_total
        deviation = abs(sample_prop - global_prop)
        max_deviation = max(max_deviation, deviation)
    ri = max(0.0, 1.0 - max_deviation) * (known_total / total)

    warning = None
    if unknown_fraction > 0:
        warning = (
            "%.1f%% of samples have an ancestry that is not one of the "
            "reference populations (%s). The representation index is scaled "
            "down by that fraction." % (unknown_fraction * 100, labels_note)
        )

    return {
        "representation_index": ri,
        "unknown_fraction": round(unknown_fraction, 3),
        "unknown_labels": unknown_labels,
        "warning": warning,
    }


def compute_heterozygosity_balance(
    het_values: Dict[str, float], max_het: float = MAX_EXPECTED_HET
) -> Optional[float]:
    """Mean heterozygosity as a fraction of its theoretical maximum (0-1).

    `het_values` must hold **expected** heterozygosity (2pq) per population.
    The denominator is ``MAX_EXPECTED_HET`` = 0.5, which is the largest value
    2pq can take at a biallelic site; observed heterozygosity runs to 1.0, so
    passing it here would let a cohort saturate the ratio at half the
    diversity the component claims to measure.

    NaN means a population with no valid genotype calls: it is excluded from
    the mean, and the caller is expected to report it as not measured, which
    `compute_heim_score` does. Any other non-finite value, and any value above
    `max_het`, is a programming error rather than missing data and is refused.
    Without those checks the `min` below would turn an infinity, or a mean of
    `+inf` and `-inf`, back into a perfect 1.0, and an observed heterozygosity
    passed by mistake would saturate the component instead of being noticed.

    Returns:
        The balance, or None when no population was measured. None is not
        zero: zero is the worst possible diversity, and a cohort nothing is
        known about has not earned that verdict either.

    Raises:
        ValueError: a heterozygosity that is infinite, negative, or above
            `max_het`.
    """
    # Room for the last bit of 2*p*(1-p) at p = 0.5, and no more.
    tolerance = 1e-9
    measured = []
    for pop, value in het_values.items():
        v = float(value)
        if math.isnan(v):
            continue
        if not math.isfinite(v):
            raise ValueError(
                "heterozygosity for population %r is not a finite number: %r"
                % (pop, value)
            )
        if v < 0.0:
            raise ValueError(
                "heterozygosity for population %r is negative: %r" % (pop, value)
            )
        if v > max_het + tolerance:
            raise ValueError(
                "heterozygosity for population %r is %r, above the theoretical "
                "maximum of %r for expected heterozygosity (2pq). This helper "
                "takes expected heterozygosity, not observed."
                % (pop, value, max_het)
            )
        measured.append(min(v, max_het))
    if not measured:
        return None
    # Every value is now finite, so this min clamps and cannot swallow a NaN.
    return float(min(1.0, (sum(measured) / len(measured)) / max_het))


def unmeasured_populations(het_values: Dict[str, float]) -> List[str]:
    """The populations whose heterozygosity is NaN: no valid genotype call."""
    return sorted(
        normalise_population_label(pop)
        for pop, value in het_values.items()
        if math.isnan(float(value))
    )


def compute_fst_coverage(
    n_populations: int, n_pairwise_computed: int
) -> Optional[float]:
    """Fraction of possible pairwise FST values actually computed.

    `n_populations` must be the number of populations that have genotype calls,
    not the number of labels in the cohort: a pair involving a population with
    no calls cannot be computed, so counting it in the denominator reports a
    failure to compute where the real problem -- a population with no data --
    is already reported on its own.

    Returns:
        The fraction, or None when fewer than two populations leave no pair to
        compute. Coverage of nothing is not zero coverage, and a cohort with
        one population must not be marked down for a comparison that does not
        exist.

    Raises:
        ValueError: a negative count.
    """
    if n_populations < 0 or n_pairwise_computed < 0:
        raise ValueError(
            "FST coverage needs non-negative counts, got n_populations=%r, "
            "n_pairwise_computed=%r" % (n_populations, n_pairwise_computed)
        )
    n_possible = n_populations * (n_populations - 1) // 2
    if n_possible == 0:
        return None
    return min(1.0, n_pairwise_computed / n_possible)


def compute_geographic_spread(populations) -> float:
    """Fraction of continental groups represented, out of ``CONTINENT_MAP``.

    Pass only populations that have samples: a label with a count of zero is
    not a continent represented. `compute_heim_score` drops those before it
    gets here.
    """
    continents = set()
    for pop in populations:
        label = normalise_population_label(pop)
        if label in CONTINENT_MAP:
            continents.add(CONTINENT_MAP[label])
    return len(continents) / float(len(CONTINENT_MAP))


def compute_heim_score(
    pop_counts: Dict[str, int],
    het_values: Dict[str, float],
    n_pairwise_fst: int,
    weights: Tuple[float, float, float, float] = DEFAULT_WEIGHTS,
    n_populations_measured: Optional[int] = None,
) -> dict:
    """Compute the composite HEIM Equity Score (0-100).

    Args:
        pop_counts: samples per population. Labels are normalised and merged,
            and populations with no samples are dropped.
        het_values: expected heterozygosity (2pq) per population; NaN for a
            population with no valid genotype calls.
        n_pairwise_fst: how many pairwise FST values came out defined.
        weights: RI, HB, FC, GS, in any non-negative finite scale.
        n_populations_measured: how many populations have genotype calls, for
            the FST coverage denominator. Defaults to the number of
            populations minus those whose heterozygosity is NaN.

    A component that could not be determined is None in `components`, with
    the reason under `indeterminate_components`, and contributes nothing to
    the score. That is a floor, not a verdict: the reason is in `result.json`
    and in the report so a reader can tell "no evidence" from "no diversity".

    Raises:
        ValueError: a cohort with no samples, a weight that is negative or not
            finite, weights that are all zero or that sum to infinity, or a
            heterozygosity outside 0 to 1.
    """
    counts = normalise_pop_counts(pop_counts)
    n_samples = sum(counts.values())
    if n_samples == 0:
        raise ValueError(
            "HEIM score needs at least one sample; pop_counts has none"
        )
    n_pops = len(counts)

    ri_result = compute_representation_index(counts)
    ri = ri_result["representation_index"]
    ri_warning = ri_result.get("warning")
    unknown_fraction = ri_result["unknown_fraction"]

    if ri_warning:
        print("  WARNING: %s" % ri_warning, file=sys.stderr)

    hb = compute_heterozygosity_balance(het_values)
    unmeasured = unmeasured_populations(het_values)
    measured_pops = (
        n_populations_measured
        if n_populations_measured is not None
        else max(0, n_pops - len(unmeasured))
    )
    fc = compute_fst_coverage(measured_pops, n_pairwise_fst)
    gs = compute_geographic_spread(counts.keys())

    indeterminate = {}
    if ri is None:
        indeterminate["representation_index"] = ri_warning or "No samples provided."
    if hb is None:
        indeterminate["heterozygosity_balance"] = (
            "No population had a valid genotype call, so heterozygosity could "
            "not be measured."
        )
    if fc is None:
        indeterminate["fst_coverage"] = (
            "%d population(s) have genotype calls, so there is no pair to "
            "compute an FST for." % measured_pops
        )
    if unmeasured:
        indeterminate.setdefault("unmeasured_populations", None)
        indeterminate["unmeasured_populations"] = (
            "No valid genotype call in: %s." % ", ".join(unmeasured)
        )

    # A component that could not be determined scores as 0; the reason above
    # says why, so the floor is never read as a measurement.
    ri_for_score = ri if ri is not None else 0.0
    hb_for_score = hb if hb is not None else 0.0
    fc_for_score = fc if fc is not None else 0.0

    w1, w2, w3, w4 = weights
    if not all(np.isfinite(w) and w >= 0 for w in weights):
        raise ValueError("HEIM weights must be finite and non-negative, got: %s" % (weights,))
    w_sum = w1 + w2 + w3 + w4
    if w_sum == 0:
        raise ValueError("HEIM weights must not all be zero")
    if not math.isfinite(w_sum):
        # Four finite weights can still overflow to infinity, and every
        # normalised weight would then be 0.0 and the score a silent 0.
        raise ValueError(
            "HEIM weights are each finite but sum to infinity, got: %s" % (weights,)
        )
    # Normalize weights so score stays in [0, 100]
    w1, w2, w3, w4 = w1 / w_sum, w2 / w_sum, w3 / w_sum, w4 / w_sum
    score = (w1 * ri_for_score + w2 * hb_for_score + w3 * fc_for_score + w4 * gs) * 100
    score = max(0.0, min(100.0, score))

    rating = (
        "Excellent" if score >= 80 else
        "Good" if score >= 60 else
        "Fair" if score >= 40 else
        "Poor" if score >= 20 else
        "Critical"
    )

    return {
        "heim_score": round(score, 1),
        "rating": rating,
        "components": {
            "representation_index": round(ri, 3) if ri is not None else None,
            "heterozygosity_balance": round(hb, 3) if hb is not None else None,
            "fst_coverage": round(fc, 3) if fc is not None else None,
            "geographic_spread": round(gs, 3),
        },
        "weights": {"w1": w1, "w2": w2, "w3": w3, "w4": w4},
        "n_samples": n_samples,
        "n_populations": n_pops,
        "n_populations_measured": measured_pops,
        "population_counts": dict(counts),
        "unknown_fraction": unknown_fraction,
        "unknown_labels": ri_result.get("unknown_labels", []),
        "unmeasured_populations": unmeasured,
        "indeterminate_components": indeterminate,
        "representation_warning": ri_warning,
    }


# ===================================================================
# VISUALISATION
# ===================================================================

def _get_pop_colour(pop: str) -> str:
    return POP_COLOURS.get(pop.upper(), "#999999")


def plot_pca(
    coords: np.ndarray,
    explained_var: np.ndarray,
    sample_pops: List[str],
    output_path: Path,
) -> None:
    """PCA scatter plot: PC1 vs PC2 coloured by population."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pops_unique = sorted(set(sample_pops))
    fig, ax = plt.subplots(figsize=(9, 7))

    for pop in pops_unique:
        mask = [p == pop for p in sample_pops]
        ax.scatter(
            coords[mask, 0], coords[mask, 1],
            c=_get_pop_colour(pop),
            label=pop,
            s=60, alpha=0.8, edgecolors="white", linewidths=0.5,
        )

    ax.set_xlabel("PC1 (%.1f%% variance)" % (explained_var[0] * 100))
    ax.set_ylabel("PC2 (%.1f%% variance)" % (explained_var[1] * 100))
    ax.set_title("Principal Component Analysis of Genotype Data")
    ax.legend(title="Population", loc="best", framealpha=0.9)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_fst_heatmap(fst_df: pd.DataFrame, output_path: Path) -> None:
    """Heatmap of pairwise FST values."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pops = list(fst_df.index)
    n = len(pops)
    fig, ax = plt.subplots(figsize=(7, 6))

    im = ax.imshow(fst_df.values, cmap="YlOrRd", aspect="equal", vmin=0)
    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("FST (Nei's GST)")

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(pops, fontsize=11)
    ax.set_yticklabels(pops, fontsize=11)
    ax.set_title("Pairwise FST Between Populations")

    # Annotate cells
    for i in range(n):
        for j in range(n):
            val = fst_df.values[i, j]
            colour = "white" if val > fst_df.values.max() * 0.6 else "black"
            ax.text(j, i, "%.3f" % val, ha="center", va="center",
                    fontsize=10, color=colour)

    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_heterozygosity(
    obs_het: Dict[str, float],
    exp_het: Dict[str, float],
    output_path: Path,
) -> None:
    """Grouped bar chart: observed vs expected heterozygosity per population."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pops = sorted(obs_het.keys())
    x = np.arange(len(pops))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 5))
    bars_obs = ax.bar(x - width / 2, [obs_het[p] for p in pops], width,
                      label="Observed", color="#2196F3", edgecolor="white")
    bars_exp = ax.bar(x + width / 2, [exp_het[p] for p in pops], width,
                      label="Expected (2pq)", color="#FF9800", edgecolor="white")

    ax.set_ylabel("Mean Heterozygosity")
    ax.set_xlabel("Population")
    ax.set_title("Observed vs Expected Heterozygosity")
    ax.set_xticks(x)
    ax.set_xticklabels(pops)
    ax.legend()
    ax.set_ylim(0, max(max(obs_het.values()), max(exp_het.values())) * 1.2)
    ax.grid(True, axis="y", alpha=0.3)

    # Value labels
    for bar in bars_obs:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                "%.3f" % bar.get_height(), ha="center", va="bottom", fontsize=8)
    for bar in bars_exp:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                "%.3f" % bar.get_height(), ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_ancestry_bar(pop_counts: Dict[str, int], output_path: Path) -> None:
    """Bar chart of population proportions."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pops = sorted(pop_counts.keys())
    counts = [pop_counts[p] for p in pops]
    total = sum(counts)
    props = [c / total * 100 for c in counts]
    colours = [_get_pop_colour(p) for p in pops]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(pops, props, color=colours, edgecolor="white")
    ax.set_ylabel("Proportion (%)")
    ax.set_xlabel("Population")
    ax.set_title("Sample Ancestry Distribution")

    for bar, count in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                "n=%d" % count, ha="center", va="bottom", fontsize=9)

    # Reference line for global proportions
    for i, pop in enumerate(pops):
        global_pct = GLOBAL_PROPORTIONS.get(pop.upper(), 0) * 100
        if global_pct > 0:
            ax.plot([i - 0.3, i + 0.3], [global_pct, global_pct],
                    color="red", linewidth=2, linestyle="--")

    # Add legend for the reference line
    from matplotlib.lines import Line2D
    legend_line = Line2D([0], [0], color="red", linewidth=2, linestyle="--",
                         label="Global proportion")
    ax.legend(handles=[legend_line], loc="upper right")
    ax.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_heim_gauge(score: float, rating: str, output_path: Path) -> None:
    """Horizontal gauge bar showing the HEIM score."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 2.5))

    # Background gradient zones
    zones = [
        (0, 20, "#F44336", "Critical"),
        (20, 40, "#FF9800", "Poor"),
        (40, 60, "#FFC107", "Fair"),
        (60, 80, "#8BC34A", "Good"),
        (80, 100, "#4CAF50", "Excellent"),
    ]
    for start, end, colour, label in zones:
        ax.barh(0, end - start, left=start, height=0.7, color=colour, alpha=0.3)
        ax.text((start + end) / 2, -0.55, label, ha="center", va="top", fontsize=8,
                color=colour, fontweight="bold")

    # Score indicator
    score_colour = "#4CAF50" if score >= 80 else "#8BC34A" if score >= 60 else "#FFC107" if score >= 40 else "#FF9800" if score >= 20 else "#F44336"
    ax.barh(0, score, height=0.7, color=score_colour, edgecolor="none", alpha=0.85)
    ax.plot(score, 0, marker="v", markersize=14, color="black", zorder=5)

    ax.set_xlim(0, 100)
    ax.set_ylim(-1, 0.8)
    ax.set_yticks([])
    ax.set_xlabel("HEIM Equity Score")
    ax.set_title("HEIM Score: %.0f/100 (%s)" % (score, rating), fontsize=14, fontweight="bold")

    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


# ===================================================================
# REPORT GENERATION
# ===================================================================

def sha256_file(filepath: Path) -> str:
    """SHA-256 checksum — delegates to shared checksums module."""
    return _sha256_file(filepath)


def generate_report(
    heim_result: dict,
    input_path: Path,
    output_dir: Path,
    figures: Dict[str, Path],
    obs_het: Dict[str, float],
    exp_het: Dict[str, float],
    fst_df: Optional[pd.DataFrame],
    pca_variance: Optional[np.ndarray],
    n_variants: int,
) -> str:
    """Generate the full HEIM markdown report."""

    def fmt(value: Optional[float]) -> str:
        """A component, or `not determined` when it could not be measured."""
        return "not determined" if value is None else "%.3f" % value

    def fmt_het(value: float) -> str:
        return "not measured" if math.isnan(float(value)) else "%.4f" % value

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    checksum = sha256_file(input_path) if input_path.exists() else "N/A"
    pop_counts = heim_result["population_counts"]
    components = heim_result["components"]
    total = heim_result["n_samples"]

    # Build figure references
    fig_refs = {}
    for name, path in figures.items():
        rel = path.relative_to(output_dir)
        fig_refs[name] = "![%s](%s)" % (name, rel)

    # Population table
    pop_rows = []
    for pop in sorted(pop_counts.keys()):
        count = pop_counts[pop]
        pct = count / total * 100
        global_pct = GLOBAL_PROPORTIONS.get(normalise_population_label(pop), 0) * 100
        ratio = "%.2fx" % (pct / global_pct) if global_pct > 0 else "n/a"
        o_het = obs_het.get(pop, float("nan"))
        e_het = exp_het.get(pop, float("nan"))
        pop_rows.append(
            "| %s | %d | %.1f%% | %.1f%% | %s | %s | %s |"
            % (pop, count, pct, global_pct, ratio, fmt_het(o_het), fmt_het(e_het))
        )
    pop_table = "\n".join(pop_rows)

    # FST summary
    fst_section = ""
    if fst_df is not None:
        fst_rows = []
        pops = [p for p in sorted(pop_counts.keys()) if p in fst_df.index]
        for i, j in combinations(range(len(pops)), 2):
            val = fst_df.loc[pops[i], pops[j]]
            fst_rows.append(
                "| %s vs %s | %s |"
                % (pops[i], pops[j],
                   "not determined" if math.isnan(float(val)) else "%.4f" % val)
            )
        fst_table = "\n".join(fst_rows)
        fst_section = """## Pairwise FST

| Comparison | Nei's GST (FST) |
|------------|-----------------|
%s

%s
""" % (fst_table, fig_refs.get("FST Heatmap", ""))

    # PCA section
    pca_section = ""
    if pca_variance is not None:
        pca_section = """## Principal Component Analysis

%s

- PC1 explains %.1f%% of variance
- PC2 explains %.1f%% of variance
- Top 5 components explain %.1f%% of total variance
""" % (
            fig_refs.get("PCA", ""),
            pca_variance[0] * 100,
            pca_variance[1] * 100,
            sum(pca_variance[:min(5, len(pca_variance))]) * 100,
        )

    # Representation warning
    rep_warning_note = ""
    if heim_result.get("representation_warning"):
        rep_warning_note = "\n> **WARNING**: %s\n" % heim_result["representation_warning"]

    # Components that could not be determined, and populations with no calls
    indeterminate_note = ""
    reasons = heim_result.get("indeterminate_components") or {}
    if reasons:
        indeterminate_note = "\n> **Not determined**: %s\n" % " ".join(
            reasons[k] for k in sorted(reasons)
        )

    # Heterozygosity source note
    het_source_note = ""
    if heim_result.get("het_source") == "literature_estimate":
        het_source_note = (
            "\n> **Note**: Heterozygosity values are literature estimates "
            "(not computed from data). Provide VCF genotype data for computed values.\n"
        )

    measured_het = {
        pop: value for pop, value in obs_het.items() if not math.isnan(float(value))
    }

    # Most/least represented
    sorted_pops = sorted(pop_counts.items(), key=lambda x: x[1], reverse=True)
    most_rep = sorted_pops[0]
    least_rep = sorted_pops[-1]

    def ratio_note(pop: str, count: int) -> str:
        """`Nx global proportion`, or a note when there is no global
        proportion to compare with. This used to fall back to 0.01, so an
        UNKNOWN population was reported as a multiple of a 1% share nobody
        published."""
        global_prop = GLOBAL_PROPORTIONS.get(normalise_population_label(pop))
        if not global_prop:
            return "no global proportion for this label"
        return "%.1fx global proportion" % ((count / total) / global_prop)

    report = """# HEIM Equity Report

**Date**: %(date)s
**Input**: `%(input_name)s`
**Checksum (SHA-256)**: `%(checksum)s`
**Samples**: %(total)d
**Populations**: %(n_pops)d
**Variants analysed**: %(n_variants)d

---

## HEIM Equity Score: %(score)s/100 (%(rating)s)

%(gauge_fig)s

### Score Breakdown

| Component | Value | Weight | Description |
|-----------|-------|--------|-------------|
| Representation Index | %(ri)s | %(w1)s | Match to global population proportions, scaled by the fraction of samples with a reference ancestry |
| Heterozygosity Balance | %(hb)s | %(w2)s | Mean expected heterozygosity (2pq) over its maximum of 0.5 |
| FST Coverage | %(fc)s | %(w3)s | Fraction of pairwise comparisons computed, over the populations with genotype calls |
| Geographic Spread | %(gs)s | %(w4)s | Continental groups represented (out of 7) |

%(rep_warning_note)s%(indeterminate_note)s%(het_source_note)s### Key Findings

- **Most represented**: %(most_pop)s (%(most_pct).1f%%, %(most_ratio)s)
- **Least represented**: %(least_pop)s (%(least_pct).1f%%, %(least_ratio)s)
- **Mean observed heterozygosity**: %(mean_het)s (highest: %(max_het_pop)s at %(max_het)s)

---

## Population Distribution

| Population | Count | Sample %% | Global %% | Ratio | Obs Het | Exp Het |
|------------|-------|-----------|-----------|-------|---------|---------|
%(pop_table)s

%(ancestry_fig)s

## Heterozygosity

%(het_fig)s

%(fst_section)s

%(pca_section)s

---

## Methods

- **Tool**: ClawBio Equity Scorer v0.1.0
- **HEIM framework**: Health Equity Index for Minorities (Corpas, 2026)
- **Heterozygosity**: Observed = proportion of heterozygous genotypes per site, averaged across %(n_variants)d variants. Expected = 2pq from population allele frequencies. The HEIM heterozygosity balance uses the expected value, over its theoretical maximum of 0.5.
- **FST**: Nei's GST (HT-HS)/HT, ratio of averages across sites. Values floored at 0.
- **PCA**: scikit-learn PCA on mean-imputed genotype matrix (0/1/2 encoding).
- **Global reference**: Approximate continental proportions from the 1000 Genomes Project.

## Reproducibility

```bash
# Re-run this analysis
python equity_scorer.py --input %(input_name)s --output %(output_name)s
```

**Input checksum**: `%(checksum)s`

## References

- Corpas, M. (2026). ClawBio. https://github.com/ClawBio/ClawBio
- Nei, M. (1973). Analysis of Gene Diversity in Subdivided Populations. PNAS, 70(12), 3321-3323.
- Hudson, R.R., Slatkin, M. & Maddison, W.P. (1992). Estimation of levels of gene flow from DNA sequence data. Genetics, 132(2), 583-589.
- The 1000 Genomes Project Consortium (2015). A global reference for human genetic variation. Nature, 526, 68-74.

---

## Disclaimer

*%(disclaimer)s*
""" % {
        "date": now,
        "input_name": input_path.name,
        "checksum": checksum,
        "total": total,
        "n_pops": heim_result["n_populations"],
        "n_variants": n_variants,
        "score": heim_result["heim_score"],
        "rating": heim_result["rating"],
        "gauge_fig": fig_refs.get("HEIM Gauge", ""),
        "ri": fmt(components["representation_index"]),
        "hb": fmt(components["heterozygosity_balance"]),
        "fc": fmt(components["fst_coverage"]),
        "gs": fmt(components["geographic_spread"]),
        "w1": heim_result["weights"]["w1"],
        "w2": heim_result["weights"]["w2"],
        "w3": heim_result["weights"]["w3"],
        "w4": heim_result["weights"]["w4"],
        "most_pop": most_rep[0],
        "most_pct": most_rep[1] / total * 100,
        "most_ratio": ratio_note(most_rep[0], most_rep[1]),
        "least_pop": least_rep[0],
        "least_pct": least_rep[1] / total * 100,
        "least_ratio": ratio_note(least_rep[0], least_rep[1]),
        "mean_het": fmt_het(_nanmean(np.array(list(obs_het.values()), dtype=float))),
        "max_het_pop": max(measured_het, key=measured_het.get) if measured_het else "none",
        "max_het": fmt_het(max(measured_het.values()) if measured_het else float("nan")),
        "pop_table": pop_table,
        "ancestry_fig": fig_refs.get("Ancestry Distribution", ""),
        "het_fig": fig_refs.get("Heterozygosity", ""),
        "fst_section": fst_section,
        "pca_section": pca_section,
        "output_name": output_dir.name,
        "rep_warning_note": rep_warning_note,
        "indeterminate_note": indeterminate_note,
        "het_source_note": het_source_note,
        "disclaimer": _DISCLAIMER,
    }
    return report


# ===================================================================
# MAIN PIPELINE
# ===================================================================

def run_vcf_pipeline(
    vcf_path: Path,
    pop_map_path: Optional[Path],
    output_dir: Path,
    weights: Tuple[float, float, float, float],
) -> dict:
    """Full equity scoring pipeline from VCF genotype data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = output_dir / "figures"
    figures_dir.mkdir(exist_ok=True)
    tables_dir = output_dir / "tables"
    tables_dir.mkdir(exist_ok=True)

    print("Parsing VCF...")
    samples, variant_ids, geno_matrix = parse_vcf(vcf_path)
    n_samples, n_variants = geno_matrix.shape
    print("  %d samples, %d variants" % (n_samples, n_variants))

    # Population assignments
    pop_map = load_population_map(pop_map_path, samples)
    sample_pops = [pop_map.get(s, "UNKNOWN") for s in samples]
    # Warn about unmapped samples
    unmapped = [s for s, p in zip(samples, sample_pops) if p == "UNKNOWN"]
    if unmapped:
        pct = len(unmapped) / len(samples) * 100
        print(
            "  WARNING: %d/%d samples (%.1f%%) could not be mapped to a population "
            "and were assigned UNKNOWN. Provide a --pop-map to resolve."
            % (len(unmapped), len(samples), pct),
            file=sys.stderr,
        )
    pop_counts = normalise_pop_counts(Counter(sample_pops))
    if sum(pop_counts.values()) == 0:
        raise ValueError(
            "%s has no samples to score; it needs at least one genotype column"
            % vcf_path.name
        )
    pops = sorted(pop_counts.keys())
    print("  Populations: %s" % ", ".join("%s (n=%d)" % (p, pop_counts[p]) for p in pops))

    # Build index mapping
    pop_indices = {}
    for pop in pops:
        pop_indices[pop] = [i for i, p in enumerate(sample_pops) if p == pop]

    # Heterozygosity
    print("Computing heterozygosity...")
    obs_het, exp_het, obs_per_site, exp_per_site = compute_heterozygosity(geno_matrix, pop_indices)
    for pop in pops:
        print("  %s: obs=%.4f  exp=%.4f" % (pop, obs_het[pop], exp_het[pop]))

    # FST
    print("Computing pairwise FST...")
    fst_df, fst_dict = compute_pairwise_fst(geno_matrix, pop_indices)
    for (p1, p2), val in sorted(fst_dict.items()):
        print("  %s vs %s: %.4f" % (p1, p2, val))

    # PCA. Two finite components are needed to plot PC1 against PC2: a cohort
    # of one sample has only one component, and a cohort with no called
    # genotype has no variance to explain, so the ratios come back NaN. Either
    # way the PCA is dropped from the run rather than crashing it, the way a
    # missing matplotlib is.
    print("Computing PCA...")
    pca_coords, pca_variance = compute_pca(geno_matrix)
    if len(pca_variance) < 2 or not bool(np.all(np.isfinite(pca_variance))):
        print(
            "  WARNING: PCA needs at least two samples with called genotypes; "
            "skipping the PCA plot and section.",
            file=sys.stderr,
        )
        pca_coords, pca_variance = None, None
    else:
        print("  PC1: %.1f%%  PC2: %.1f%%" % (pca_variance[0] * 100, pca_variance[1] * 100))

    # HEIM score. The balance takes the expected heterozygosity (2pq), whose
    # maximum is the 0.5 the component divides by; observed heterozygosity runs
    # to 1.0 and would saturate the component at half the diversity it claims
    # to measure. Observed values stay in the report and the tables.
    print("Computing HEIM Equity Score...")
    n_fst_defined = sum(not np.isnan(v) for v in fst_dict.values())
    n_measured = sum(1 for p in pops if not math.isnan(float(exp_het[p])))
    heim_result = compute_heim_score(
        pop_counts, exp_het, n_fst_defined, weights,
        n_populations_measured=n_measured,
    )
    heim_result["het_source"] = "computed"
    heim_result["fst_estimator"] = "Nei_GST"
    print("  Score: %s/100 (%s)" % (heim_result["heim_score"], heim_result["rating"]))

    # Save tables
    pd.DataFrame([
        {"population": k, "count": v, "proportion": v / sum(pop_counts.values()),
         "obs_het": obs_het.get(k, float("nan")),
         "exp_het": exp_het.get(k, float("nan"))}
        for k, v in sorted(pop_counts.items())
    ]).to_csv(tables_dir / "population_summary.csv", index=False)

    fst_df.to_csv(tables_dir / "fst_matrix.csv")

    het_df = pd.DataFrame({
        "population": pops,
        "observed_het": [obs_het[p] for p in pops],
        "expected_het": [exp_het[p] for p in pops],
    })
    het_df.to_csv(tables_dir / "heterozygosity.csv", index=False)

    with open(tables_dir / "heim_score.json", "w") as f:
        json.dump(heim_result, f, indent=2, allow_nan=False)

    # Figures
    print("Generating figures...")
    figures = OrderedDict()
    try:
        gauge_path = figures_dir / "heim_gauge.png"
        plot_heim_gauge(heim_result["heim_score"], heim_result["rating"], gauge_path)
        figures["HEIM Gauge"] = gauge_path

        ancestry_path = figures_dir / "ancestry_bar.png"
        plot_ancestry_bar(pop_counts, ancestry_path)
        figures["Ancestry Distribution"] = ancestry_path

        # A population with no calls has a NaN heterozygosity and NaN FSTs.
        # matplotlib refuses NaN axis limits, so a figure with nothing finite
        # to draw is skipped rather than failing the run; the numbers are in
        # the report and the tables either way.
        if any(math.isfinite(float(v)) for v in exp_het.values()):
            het_path = figures_dir / "heterozygosity.png"
            plot_heterozygosity(obs_het, exp_het, het_path)
            figures["Heterozygosity"] = het_path
        else:
            print("  WARNING: no population has a called genotype; skipping "
                  "the heterozygosity plot.", file=sys.stderr)

        if bool(np.any(np.isfinite(fst_df.to_numpy(dtype=float)))):
            fst_path = figures_dir / "fst_heatmap.png"
            plot_fst_heatmap(fst_df, fst_path)
            figures["FST Heatmap"] = fst_path
        else:
            print("  WARNING: no pairwise FST could be computed; skipping the "
                  "FST heatmap.", file=sys.stderr)

        if pca_variance is not None:
            pca_path = figures_dir / "pca_plot.png"
            plot_pca(pca_coords, pca_variance, sample_pops, pca_path)
            figures["PCA"] = pca_path
    except ImportError as e:
        print("Warning: %s. Some figures skipped." % e, file=sys.stderr)

    # Report
    print("Generating report...")
    report = generate_report(
        heim_result, vcf_path, output_dir, figures,
        obs_het, exp_het, fst_df, pca_variance, n_variants,
    )
    report_path = output_dir / "report.md"
    report_path.write_text(report)

    # Standardised result.json envelope
    write_result_json(
        output_dir=output_dir,
        skill="equity-scorer",
        version="0.2.0",
        summary={
            "heim_score": heim_result["heim_score"],
            "rating": heim_result["rating"],
            "n_samples": heim_result["n_samples"],
            "n_populations": heim_result["n_populations"],
        },
        data=heim_result,
        input_checksum=sha256_file(str(vcf_path)) if vcf_path.exists() else "",
    )

    _write_repro_bundle(
        output_dir, vcf_path, pop_map_path, weights,
        checksum_paths=[
            tables_dir / "population_summary.csv",
            tables_dir / "fst_matrix.csv",
            tables_dir / "heterozygosity.csv",
            tables_dir / "heim_score.json",
            figures_dir / "heim_gauge.png",
            figures_dir / "ancestry_bar.png",
            figures_dir / "heterozygosity.png",
            figures_dir / "fst_heatmap.png",
            figures_dir / "pca_plot.png",
        ],
    )

    print("\nDone.")
    print("  HEIM Score: %s/100 (%s)" % (heim_result["heim_score"], heim_result["rating"]))
    print("  Report: %s" % report_path)
    print("  Figures: %s" % figures_dir)

    return heim_result


def run_csv_pipeline(
    csv_path: Path,
    output_dir: Path,
    weights: Tuple[float, float, float, float],
) -> dict:
    """Equity scoring from ancestry CSV (no genotype data)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = output_dir / "figures"
    figures_dir.mkdir(exist_ok=True)
    tables_dir = output_dir / "tables"
    tables_dir.mkdir(exist_ok=True)

    df = parse_ancestry_csv(csv_path)
    pop_counts = normalise_pop_counts(Counter(df["population"]))
    if sum(pop_counts.values()) == 0:
        raise ValueError(
            "%s has no samples to score; it needs at least one row with a "
            "sample_id and a population" % csv_path.name
        )

    # Literature-based heterozygosity estimates when there is no genotype
    # data; see LITERATURE_HET. A label the table does not list falls back to
    # the UNKNOWN estimate.
    obs_het = {
        pop: LITERATURE_HET.get(pop, LITERATURE_HET[UNKNOWN_POP])
        for pop in pop_counts
    }
    exp_het = obs_het.copy()

    # No FST was computed from CSV data — set to 0
    n_pairwise = 0

    heim_result = compute_heim_score(
        pop_counts, exp_het, n_pairwise, weights,
        n_populations_measured=len(pop_counts),
    )
    heim_result["het_source"] = "literature_estimate"

    pd.DataFrame([
        {"population": k, "count": v, "proportion": v / sum(pop_counts.values())}
        for k, v in sorted(pop_counts.items())
    ]).to_csv(tables_dir / "population_summary.csv", index=False)

    with open(tables_dir / "heim_score.json", "w") as f:
        json.dump(heim_result, f, indent=2, allow_nan=False)

    figures = OrderedDict()
    try:
        gauge_path = figures_dir / "heim_gauge.png"
        plot_heim_gauge(heim_result["heim_score"], heim_result["rating"], gauge_path)
        figures["HEIM Gauge"] = gauge_path

        bar_path = figures_dir / "ancestry_bar.png"
        plot_ancestry_bar(pop_counts, bar_path)
        figures["Ancestry Distribution"] = bar_path
    except ImportError:
        print("Warning: matplotlib not available, skipping figures", file=sys.stderr)

    report = generate_report(
        heim_result, csv_path, output_dir, figures,
        obs_het, exp_het, None, None, 0,
    )
    report_path = output_dir / "report.md"
    report_path.write_text(report)

    # Standardised result.json envelope
    write_result_json(
        output_dir=output_dir,
        skill="equity-scorer",
        version="0.2.0",
        summary={
            "heim_score": heim_result["heim_score"],
            "rating": heim_result["rating"],
            "n_samples": heim_result["n_samples"],
            "n_populations": heim_result["n_populations"],
        },
        data=heim_result,
        input_checksum=sha256_file(str(csv_path)) if csv_path.exists() else "",
    )

    _write_repro_bundle(
        output_dir, csv_path, None, weights,
        checksum_paths=[
            tables_dir / "population_summary.csv",
            tables_dir / "heim_score.json",
            figures_dir / "heim_gauge.png",
            figures_dir / "ancestry_bar.png",
        ],
    )

    print("HEIM Score: %s/100 (%s)" % (heim_result["heim_score"], heim_result["rating"]))
    print("Report: %s" % report_path)
    return heim_result


# ===================================================================
# CLI
# ===================================================================

def main() -> None:
    parser = argparse.ArgumentParser(
        description="HEIM Equity Scorer: diversity metrics from VCF or ancestry data"
    )
    parser.add_argument("--input", "-i", required=True,
                        help="Input VCF or ancestry CSV file")
    parser.add_argument("--pop-map", "-p", default=None,
                        help="Population map CSV (sample_id, population). "
                             "If not provided, infers from sample ID prefixes.")
    parser.add_argument("--output", "-o", default="equity_report",
                        help="Output directory for report and figures")
    parser.add_argument("--weights", default="0.35,0.25,0.20,0.20",
                        help="HEIM component weights: RI,HB,FC,GS (default: 0.35,0.25,0.20,0.20)")
    args = parser.parse_args()

    weights = tuple(float(w) for w in args.weights.split(","))
    if len(weights) != 4:
        print("Error: weights must be 4 comma-separated floats", file=sys.stderr)
        sys.exit(1)

    input_path = Path(args.input)
    output_dir = Path(args.output)
    pop_map_path = Path(args.pop_map) if args.pop_map else None

    suffix = input_path.suffix.lower()
    if suffix not in (".vcf", ".csv", ".tsv"):
        print("Error: unsupported file type '%s'. Use .vcf or .csv" % suffix,
              file=sys.stderr)
        sys.exit(1)

    # Bad input is reported as an error, not as a traceback: every refusal
    # raised by the parsers and the scoring helpers names the value it refused.
    try:
        if suffix == ".vcf":
            run_vcf_pipeline(input_path, pop_map_path, output_dir, weights)
        else:
            run_csv_pipeline(input_path, output_dir, weights)
    except (ValueError, KeyError) as exc:
        print("Error: %s" % exc, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
