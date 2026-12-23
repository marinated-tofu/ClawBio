"""Tests for proteomics-de — differential expression pipeline."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from inline_snapshot import snapshot

from clawbio.common import demo_runner

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from proteomics_de import (
    _sep_for,
    parse_contrast,
    load_metadata,
    align_and_validate,
    log2_transform,
    down_shift_imputation,
    run_pca,
    _bh_fdr,
    run_differential_expression,
)


# ---------------------------------------------------------------------------
# Helpers: synthetic data
# ---------------------------------------------------------------------------

def _make_matrix(n_proteins=10, n_samples=6):
    """Create a synthetic proteomics matrix with some NaN."""
    np.random.seed(42)
    data = np.random.lognormal(mean=20, sigma=1, size=(n_proteins, n_samples))
    # Introduce some missing values
    data[0, 0] = np.nan
    if n_samples > 3:
        data[2, 3] = np.nan
    cols = [f"LFQ intensity S{i+1}" for i in range(n_samples)]
    idx = [f"P{i:05d}" for i in range(n_proteins)]
    return pd.DataFrame(data, index=idx, columns=cols)


def _make_metadata(n_samples=6):
    """Create matching metadata: first half treatment, second half control."""
    half = n_samples // 2
    groups = ["treated"] * half + ["control"] * (n_samples - half)
    df = pd.DataFrame({
        "sample_id": [f"S{i+1}" for i in range(n_samples)],
        "group": groups,
    })
    return df.set_index("sample_id")


# ---------------------------------------------------------------------------
# _sep_for
# ---------------------------------------------------------------------------

class TestSepFor:
    def test_tsv(self):
        assert _sep_for(Path("data.tsv")) == "\t"

    def test_txt(self):
        assert _sep_for(Path("data.txt")) == "\t"

    def test_csv(self):
        assert _sep_for(Path("data.csv")) == ","


# ---------------------------------------------------------------------------
# parse_contrast
# ---------------------------------------------------------------------------

class TestParseContrast:
    def test_valid(self):
        t, c = parse_contrast("treated,control")
        assert t == "treated"
        assert c == "control"

    def test_with_spaces(self):
        t, c = parse_contrast(" treated , control ")
        assert t == "treated"
        assert c == "control"

    def test_invalid_too_few(self):
        with pytest.raises(ValueError, match="Contrast must be"):
            parse_contrast("only_one")

    def test_invalid_too_many(self):
        with pytest.raises(ValueError, match="Contrast must be"):
            parse_contrast("a,b,c")

    def test_invalid_empty_part(self):
        with pytest.raises(ValueError, match="Contrast must be"):
            parse_contrast("treated,")


# ---------------------------------------------------------------------------
# load_metadata
# ---------------------------------------------------------------------------

class TestLoadMetadata:
    def test_valid(self, tmp_path):
        f = tmp_path / "meta.csv"
        f.write_text("sample_id,group\nS1,treated\nS2,control\n")
        meta = load_metadata(f)
        assert "group" in meta.columns
        assert meta.index.name == "sample_id"

    def test_missing_sample_id(self, tmp_path):
        f = tmp_path / "meta.csv"
        f.write_text("name,group\nS1,treated\n")
        with pytest.raises(ValueError, match="sample_id"):
            load_metadata(f)

    def test_missing_group(self, tmp_path):
        f = tmp_path / "meta.csv"
        f.write_text("sample_id,condition\nS1,treated\n")
        with pytest.raises(ValueError, match="group"):
            load_metadata(f)


# ---------------------------------------------------------------------------
# align_and_validate
# ---------------------------------------------------------------------------

class TestAlignAndValidate:
    def test_valid_alignment(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        m, md = align_and_validate(matrix, meta, "treated", "control")
        assert list(m.columns) == list(md.index)

    def test_missing_group_raises(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        with pytest.raises(ValueError, match="not present"):
            align_and_validate(matrix, meta, "treated", "nonexistent")

    def test_lfq_prefix_removed(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        m, _ = align_and_validate(matrix, meta, "treated", "control")
        assert all(not c.startswith("LFQ") for c in m.columns)

    def test_too_few_samples(self):
        matrix = _make_matrix(n_samples=2)
        meta = pd.DataFrame({
            "sample_id": ["S1", "S2"],
            "group": ["treated", "control"],
        }).set_index("sample_id")
        with pytest.raises(ValueError, match="at least 2"):
            align_and_validate(matrix, meta, "treated", "control")


# ---------------------------------------------------------------------------
# log2_transform
# ---------------------------------------------------------------------------

class TestLog2Transform:
    def test_known_values(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 4.0, 8.0]})
        result = log2_transform(df)
        expected = [0.0, 1.0, 2.0, 3.0]
        np.testing.assert_array_almost_equal(result["a"].values, expected)


# ---------------------------------------------------------------------------
# _bh_fdr
# ---------------------------------------------------------------------------

class TestBhFdr:
    def test_known_pvalues(self):
        pvals = np.array([0.01, 0.04, 0.03, 0.20])
        adj = _bh_fdr(pvals)
        assert all(0 <= v <= 1 for v in adj)
        # Adjusted p-values should be >= original
        assert all(a >= p for a, p in zip(adj, pvals))

    def test_monotonicity_of_sorted(self):
        pvals = np.array([0.001, 0.01, 0.05, 0.10, 0.50])
        adj = _bh_fdr(pvals)
        sorted_adj = np.sort(adj)
        # Monotonically non-decreasing when sorted
        assert all(sorted_adj[i] <= sorted_adj[i+1] for i in range(len(sorted_adj)-1))

    def test_single_pvalue(self):
        adj = _bh_fdr(np.array([0.05]))
        assert adj[0] == pytest.approx(0.05)


# ---------------------------------------------------------------------------
# run_differential_expression
# ---------------------------------------------------------------------------

class TestRunDE:
    def test_basic_output(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        matrix, meta = align_and_validate(matrix, meta, "treated", "control")
        log_matrix = log2_transform(matrix)
        imp_matrix = down_shift_imputation(log_matrix)
        result = run_differential_expression(imp_matrix, meta, "treated", "control")
        assert "log2FoldChange" in result.columns
        assert "pvalue" in result.columns
        assert "padj" in result.columns
        assert len(result) == 10

    def test_pvalues_in_range(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        matrix, meta = align_and_validate(matrix, meta, "treated", "control")
        log_matrix = log2_transform(matrix)
        imp_matrix = down_shift_imputation(log_matrix)
        result = run_differential_expression(imp_matrix, meta, "treated", "control")
        assert all(0 <= p <= 1 for p in result["pvalue"].dropna())
        assert all(0 <= p <= 1 for p in result["padj"].dropna())


# ---------------------------------------------------------------------------
# run_pca
# ---------------------------------------------------------------------------

class TestRunPCA:
    def test_output_shape(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        matrix, meta = align_and_validate(matrix, meta, "treated", "control")
        log_matrix = log2_transform(matrix)
        imp_matrix = down_shift_imputation(log_matrix)
        pca_df, var_ratio = run_pca(imp_matrix)
        assert pca_df.shape == (6, 3)  # 6 samples, 3 columns (sample_id, PC1, PC2)
        assert len(var_ratio) == 2
        assert sum(var_ratio) <= 1.0 + 1e-10


# ---------------------------------------------------------------------------
# down_shift_imputation
# ---------------------------------------------------------------------------

class TestDownShiftImputation:
    def test_no_nan_in_output(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        matrix, meta = align_and_validate(matrix, meta, "treated", "control")
        log_matrix = log2_transform(matrix)
        result = down_shift_imputation(log_matrix)
        assert not result.isnull().any().any()

    def test_shape_preserved(self):
        matrix = _make_matrix()
        meta = _make_metadata()
        matrix, meta = align_and_validate(matrix, meta, "treated", "control")
        log_matrix = log2_transform(matrix)
        result = down_shift_imputation(log_matrix)
        assert result.shape == log_matrix.shape


# ── Demo output snapshot ──────────────────────────────────────────────────────
# Fails when a code change alters any demo number. If the change is intended,
# run `pytest skills/proteomics-de/tests --inline-snapshot=fix`; it rewrites the
# snapshot() values below, and the PR diff shows which numbers moved.

@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    assert demo_runner.demo_outputs("proteomics-de", tmp_path) == snapshot({'report.md': """\
# Proteomics Differential Expression Report

## Summary
- Samples: 6 (3 treated, 3 control)
- Proteins pre-filter: 2383
- Proteins post-filter/imputation: 2032
- Proteins not tested (fewer than 2 measured values in both groups): 37
- Contrast: `treated vs control`
- Proteins past the s0 curve: 214
  - Upregulated: 66
  - Downregulated: 148
  - Of those, resting on an imputed group: 65
  - Of those, also significant after Benjamini-Hochberg at 0.05: 52

### What "past the s0 curve" does and does not mean

The curve is a per-test significance boundary drawn at alpha = 0.05 for a pooled t-test with
df = 4, with the fudge factor s0 = 0.1. It is **not** a false discovery rate, and the count
above is not a count of discoveries. Relabelling the samples 18 ways (every distinct relabelling of this design) and applying the same curve calls a median of 5 proteins when there is nothing to find, which puts the false discovery rate of this call set at about **2.3%**. The `padj` column holds the
Benjamini-Hochberg value for each protein, and `significant_bh` says whether it clears 0.05 on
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
| P16522 | 12.509 | 5.696 |
| Q12379 | 8.234 | 3.691 |
| P09798 | 8.031 | 3.277 |
| P38042 | 6.817 | 1.852 |
| P53886 | 6.432 | 3.506 |
| P42935 | 6.293 | 2.674 |
| Q3E747 | 5.729 | 2.291 |
| P06633 | 5.353 | 2.267 |
| P31111 | 5.119 | 2.287 |
| P53068 | 5.083 | 1.556 |

### Top 10 Downregulated Proteins (by log2 fold change)

| Protein ID | log2FoldChange | -log10(pvalue) |
|---|---:|---:|
| Q12341 | -9.909 | 4.166 |
| P39004;P39003 | -7.700 | 2.048 |
| Q08723 | -6.679 | 2.573 |
| P38210 | -6.484 | 3.008 |
| P46962 | -6.263 | 3.303 |
| Q03774 | -6.051 | 3.262 |
| P34163 | -5.750 | 4.450 |
| P38328 | -5.677 | 3.633 |
| P18963 | -5.417 | 3.429 |
| P53978 | -5.308 | 5.649 |

## Reproducibility
- Random seed: 42 (imputation and permutations; rerun with `--seed 42`)
- Commands: `reproducibility/commands.sh`
- Environment: `reproducibility/environment.yml`
- Checksums: `reproducibility/checksums.sha256`
- Provenance: `ro-crate-metadata.json`

## Disclaimer
ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.
""", 'result.json': """\
{
  "skill": "proteomics-de",
  "version": "0.2.0",
  "completed_at": "<TIMESTAMP>",
  "input_checksum": "sha256:a4092fbc536cf0d9",
  "datasets": [],
  "summary": {
    "samples": 6,
    "n_treatment": 3,
    "n_control": 3,
    "contrast": "treated vs control",
    "proteins_pre_filter": 2383,
    "proteins_tested": 2032,
    "proteins_not_tested": 37,
    "past_s0_curve": 214,
    "upregulated": 66,
    "downregulated": 148,
    "resting_on_an_imputed_group": 65,
    "also_significant_after_bh": 52,
    "estimated_fdr_by_permutation": 0.0234,
    "ttest_df": 4,
    "seed": 42
  },
  "data": {
    "parameters": {
      "input_type": "maxquant",
      "contrast": "treated,control",
      "s0": 0.1,
      "fdr": 0.05,
      "ttest_df": 4,
      "ttest_df_from_design": 4,
      "imputation_shift": 1.8,
      "imputation_scale": 0.3,
      "min_valid": 2,
      "permutations": 250,
      "seed": 42
    },
    "permutation_fdr": {
      "permutations": 18,
      "exhaustive": true,
      "median_calls_under_permutation": 5.0,
      "mean_calls_under_permutation": 9.333333333333334,
      "max_calls_under_permutation": 22,
      "estimated_fdr": 0.0234,
      "n_called": 214
    },
    "top_upregulated": [
      {
        "protein_id": "P16522",
        "log2FoldChange": 12.508979035920726,
        "pvalue": 2.01165712681574e-06,
        "padj": 0.0011402555990120832
      },
      {
        "protein_id": "Q12379",
        "log2FoldChange": 8.23382147675926,
        "pvalue": 0.00020372320974153022,
        "padj": 0.02570312087013483
      },
      {
        "protein_id": "P09798",
        "log2FoldChange": 8.030795967650587,
        "pvalue": 0.0005278962120125042,
        "padj": 0.03437388318501997
      },
      {
        "protein_id": "P38042",
        "log2FoldChange": 6.816522921717638,
        "pvalue": 0.01405260869558033,
        "padj": 0.14582985885709676
      },
      {
        "protein_id": "P53886",
        "log2FoldChange": 6.431887981091386,
        "pvalue": 0.00031222270440565,
        "padj": 0.027386994976598716
      },
      {
        "protein_id": "P42935",
        "log2FoldChange": 6.292829576222077,
        "pvalue": 0.0021204517120238806,
        "padj": 0.0643098190870526
      },
      {
        "protein_id": "Q3E747",
        "log2FoldChange": 5.728729681438939,
        "pvalue": 0.005114358456496184,
        "padj": 0.09116119634737058
      },
      {
        "protein_id": "P06633",
        "log2FoldChange": 5.353008147384983,
        "pvalue": 0.005412696989760689,
        "padj": 0.0925460599505695
      },
      {
        "protein_id": "P31111",
        "log2FoldChange": 5.1190229583860365,
        "pvalue": 0.005165787991029006,
        "padj": 0.09127722780670383
      },
      {
        "protein_id": "P53068",
        "log2FoldChange": 5.083181642859067,
        "pvalue": 0.02782658721267557,
        "padj": 0.2109836761796894
      }
    ],
    "top_downregulated": [
      {
        "protein_id": "Q12341",
        "log2FoldChange": -9.908802199906038,
        "pvalue": 6.825557869420455e-05,
        "padj": 0.017336916988327955
      },
      {
        "protein_id": "P39004;P39003",
        "log2FoldChange": -7.70013599631708,
        "pvalue": 0.008963177603272632,
        "padj": 0.12230669325247902
      },
      {
        "protein_id": "Q08723",
        "log2FoldChange": -6.679179076288076,
        "pvalue": 0.0026741763467904704,
        "padj": 0.06966572226510559
      },
      {
        "protein_id": "P38210",
        "log2FoldChange": -6.483879845175693,
        "pvalue": 0.000982523016979662,
        "padj": 0.04345716817662179
      },
      {
        "protein_id": "P46962",
        "log2FoldChange": -6.262965856493317,
        "pvalue": 0.000498149152781483,
        "padj": 0.033741302615065784
      },
      {
        "protein_id": "Q03774",
        "log2FoldChange": -6.051063001754105,
        "pvalue": 0.0005466409921826676,
        "padj": 0.03437388318501997
      },
      {
        "protein_id": "P34163",
        "log2FoldChange": -5.749955109380206,
        "pvalue": 3.5519957965144436e-05,
        "padj": 0.012029425764195583
      },
      {
        "protein_id": "P38328",
        "log2FoldChange": -5.677021609100535,
        "pvalue": 0.00023290053227447338,
        "padj": 0.02570312087013483
      },
      {
        "protein_id": "P18963",
        "log2FoldChange": -5.4171365366520945,
        "pvalue": 0.0003723744960097544,
        "padj": 0.027386994976598716
      },
      {
        "protein_id": "P53978",
        "log2FoldChange": -5.307976083365073,
        "pvalue": 2.2445976358505575e-06,
        "padj": 0.0011402555990120832
      }
    ]
  }
}\
""", 'ro-crate-metadata.json': """\
{
  "@context": "https://w3id.org/ro/crate/1.1/context",
  "@graph": [
    {
      "@id": "./",
      "@type": "Dataset",
      "datePublished": "<TIMESTAMP>",
      "name": "proteomics-de run",
      "description": "Proteomics differential expression from LFQ or DIA-NN data",
      "version": "0.2.0",
      "license": {
        "@id": "https://spdx.org/licenses/MIT.html"
      },
      "hasPart": [
        {
          "@id": "figures/imputation_distribution.png"
        },
        {
          "@id": "figures/pca.png"
        },
        {
          "@id": "figures/volcano.png"
        },
        {
          "@id": "report.md"
        },
        {
          "@id": "reproducibility/checksums.sha256"
        },
        {
          "@id": "reproducibility/commands.sh"
        },
        {
          "@id": "reproducibility/environment.yml"
        },
        {
          "@id": "result.json"
        },
        {
          "@id": "tables/de_results.csv"
        },
        {
          "@id": "tables/imputed_proteinGroups.csv"
        },
        {
          "@id": "tables/not_tested.csv"
        }
      ],
      "mentions": {
        "@id": "#run"
      }
    },
    {
      "@id": "ro-crate-metadata.json",
      "@type": "CreativeWork",
      "conformsTo": {
        "@id": "https://w3id.org/ro/crate/1.1"
      },
      "about": {
        "@id": "./"
      }
    },
    {
      "@id": "figures/imputation_distribution.png",
      "@type": "File"
    },
    {
      "@id": "figures/pca.png",
      "@type": "File"
    },
    {
      "@id": "figures/volcano.png",
      "@type": "File"
    },
    {
      "@id": "report.md",
      "@type": "File"
    },
    {
      "@id": "reproducibility/checksums.sha256",
      "@type": "File"
    },
    {
      "@id": "reproducibility/commands.sh",
      "@type": "File"
    },
    {
      "@id": "reproducibility/environment.yml",
      "@type": "File"
    },
    {
      "@id": "result.json",
      "@type": "File"
    },
    {
      "@id": "tables/de_results.csv",
      "@type": "File"
    },
    {
      "@id": "tables/imputed_proteinGroups.csv",
      "@type": "File"
    },
    {
      "@id": "tables/not_tested.csv",
      "@type": "File"
    },
    {
      "@id": "skills/proteomics-de/proteomics_de.py",
      "@type": "SoftwareSourceCode",
      "name": "proteomics-de",
      "version": "0.2.0",
      "programmingLanguage": {
        "@id": "https://www.python.org/"
      }
    },
    {
      "@id": "#input_type",
      "@type": "PropertyValue",
      "name": "input_type",
      "value": "maxquant"
    },
    {
      "@id": "#contrast",
      "@type": "PropertyValue",
      "name": "contrast",
      "value": "treated,control"
    },
    {
      "@id": "#s0",
      "@type": "PropertyValue",
      "name": "s0",
      "value": "0.1"
    },
    {
      "@id": "#fdr",
      "@type": "PropertyValue",
      "name": "fdr",
      "value": "0.05"
    },
    {
      "@id": "#ttest_df",
      "@type": "PropertyValue",
      "name": "ttest_df",
      "value": "None"
    },
    {
      "@id": "#imputation_shift",
      "@type": "PropertyValue",
      "name": "imputation_shift",
      "value": "1.8"
    },
    {
      "@id": "#imputation_scale",
      "@type": "PropertyValue",
      "name": "imputation_scale",
      "value": "0.3"
    },
    {
      "@id": "#min_valid",
      "@type": "PropertyValue",
      "name": "min_valid",
      "value": "2"
    },
    {
      "@id": "#permutations",
      "@type": "PropertyValue",
      "name": "permutations",
      "value": "250"
    },
    {
      "@id": "#seed",
      "@type": "PropertyValue",
      "name": "seed",
      "value": "42"
    },
    {
      "@id": "#demo",
      "@type": "PropertyValue",
      "name": "demo",
      "value": "True"
    },
    {
      "@id": "#run",
      "@type": "CreateAction",
      "name": "proteomics-de execution",
      "instrument": {
        "@id": "skills/proteomics-de/proteomics_de.py"
      },
      "endTime": "<TIMESTAMP>",
      "result": [
        {
          "@id": "figures/imputation_distribution.png"
        },
        {
          "@id": "figures/pca.png"
        },
        {
          "@id": "figures/volcano.png"
        },
        {
          "@id": "report.md"
        },
        {
          "@id": "reproducibility/checksums.sha256"
        },
        {
          "@id": "reproducibility/commands.sh"
        },
        {
          "@id": "reproducibility/environment.yml"
        },
        {
          "@id": "result.json"
        },
        {
          "@id": "tables/de_results.csv"
        },
        {
          "@id": "tables/imputed_proteinGroups.csv"
        },
        {
          "@id": "tables/not_tested.csv"
        }
      ],
      "object": [
        {
          "@id": "#input_type"
        },
        {
          "@id": "#contrast"
        },
        {
          "@id": "#s0"
        },
        {
          "@id": "#fdr"
        },
        {
          "@id": "#ttest_df"
        },
        {
          "@id": "#imputation_shift"
        },
        {
          "@id": "#imputation_scale"
        },
        {
          "@id": "#min_valid"
        },
        {
          "@id": "#permutations"
        },
        {
          "@id": "#seed"
        },
        {
          "@id": "#demo"
        }
      ]
    }
  ]
}\
""", 'tables/not_tested.csv': """\
Majority protein IDs,n_valid_total,n_valid_treatment,n_valid_control,reason
P17898,1,1,0,fewer than 2 measured values in both groups
Q12144,1,0,1,fewer than 2 measured values in both groups
Q12748,1,1,0,fewer than 2 measured values in both groups
P35197,1,0,1,fewer than 2 measured values in both groups
P38114,1,0,1,fewer than 2 measured values in both groups
P38230,1,1,0,fewer than 2 measured values in both groups
P39518,1,0,1,fewer than 2 measured values in both groups
P40481,1,0,1,fewer than 2 measured values in both groups
P47135,1,0,1,fewer than 2 measured values in both groups
P53177,2,1,1,fewer than 2 measured values in both groups
P53885,2,1,1,fewer than 2 measured values in both groups
Q04922,1,0,1,fewer than 2 measured values in both groups
Q08822,1,0,1,fewer than 2 measured values in both groups
Q12122,2,1,1,fewer than 2 measured values in both groups
P00729,1,1,0,fewer than 2 measured values in both groups
P07266,1,1,0,fewer than 2 measured values in both groups
P14747,1,0,1,fewer than 2 measured values in both groups
P25044,1,1,0,fewer than 2 measured values in both groups
P33203,1,0,1,fewer than 2 measured values in both groups
P33895,1,1,0,fewer than 2 measured values in both groups
P36123,1,1,0,fewer than 2 measured values in both groups
P38697,2,1,1,fewer than 2 measured values in both groups
P47019,1,0,1,fewer than 2 measured values in both groups
P19146,1,1,0,fewer than 2 measured values in both groups
P25378,1,0,1,fewer than 2 measured values in both groups
P36152,2,1,1,fewer than 2 measured values in both groups
P40017,2,1,1,fewer than 2 measured values in both groups
P40531,1,1,0,fewer than 2 measured values in both groups
P53111,1,0,1,fewer than 2 measured values in both groups
P20485,2,1,1,fewer than 2 measured values in both groups
P53207,1,1,0,fewer than 2 measured values in both groups
P00890,1,0,1,fewer than 2 measured values in both groups
P20795,1,1,0,fewer than 2 measured values in both groups
P30902,1,1,0,fewer than 2 measured values in both groups
P40989,1,1,0,fewer than 2 measured values in both groups
P25087,1,1,0,fewer than 2 measured values in both groups
P32639,2,1,1,fewer than 2 measured values in both groups
"""})
