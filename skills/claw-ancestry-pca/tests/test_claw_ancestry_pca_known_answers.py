"""Known answers, properties and error paths for claw-ancestry-pca.

Expected values are hand arithmetic (small matrices whose principal components can be written
down) or the VCF 4.3 specification. None is copied from the skill's output.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
sys.path.insert(0, str(SKILL_DIR.parent.parent))

import ancestry_pca as ap  # noqa: E402

SCRIPT = SKILL_DIR / "ancestry_pca.py"
HEADER = "##fileformat=VCFv4.3\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t"


def write_vcf(path: Path, samples: list[str], rows: list[tuple]) -> Path:
    """rows: (chrom, pos, ref, alt, [GT, ...])"""
    body = "".join(
        f"{c}\t{p}\t.\t{r}\t{a}\t.\tPASS\t.\tGT\t" + "\t".join(gts) + "\n" for c, p, r, a, gts in rows
    )
    path.write_text(HEADER + "\t".join(samples) + "\n" + body)
    return path


def cli(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


SIX = ["A_1", "A_2", "A_3", "B_1", "B_2", "B_3"]
SPLIT = ["0/0"] * 3 + ["1/1"] * 3


@pytest.fixture
def split_vcf(tmp_path):
    """Two groups fixed for opposite alleles at every site."""
    return write_vcf(tmp_path / "split.vcf", SIX, [("1", i, "A", "G", SPLIT) for i in range(1, 9)])


# ---- hand arithmetic -------------------------------------------------------------------------


def test_two_orthogonal_sites_split_variance_16_to_4():
    """Hand arithmetic: 4 samples, columns (0,0,2,2) and (0,1,0,1).

    Centred sums of squares are 4*1^2 = 4 and 4*0.5^2 = 1 and the columns are orthogonal, so
    PC1 explains 4/5 and PC2 1/5, and samples sit at +-1 on PC1 and +-0.5 on PC2.
    """
    coords, var = ap.compute_pca(np.array([[0, 0], [0, 1], [2, 0], [2, 1]]), 2)
    np.testing.assert_allclose(var, [0.8, 0.2])
    np.testing.assert_allclose(np.abs(coords), [[1, 0.5]] * 4)


def test_fixed_difference_puts_everything_on_pc1(split_vcf, tmp_path):
    """Hand arithmetic: identical columns have rank 1, so PC1 = 100%. Each centred row is
    (+-1)*8 sites, so every sample is sqrt(8) from the origin and the groups are on opposite sides."""
    ap.run_analysis(split_vcf, None, tmp_path / "out", no_figures=True)
    df = pd.read_csv(tmp_path / "out/tables/pc_coordinates.csv")
    np.testing.assert_allclose(df["PC1"].abs(), np.sqrt(8))
    assert len(set(np.sign(df["PC1"][:3]))) == 1 and np.sign(df["PC1"][0]) != np.sign(df["PC1"][3])
    assert json.loads((tmp_path / "out/result.json").read_text())["summary"]["pc1_variance"] == 100.0


def test_missing_call_is_imputed_to_the_mean_of_the_called_samples():
    """Hand arithmetic: one site 0,2,missing has mean 1 among calls, so the third sample is at 0."""
    coords, _ = ap.compute_pca(np.array([[0], [2], [-1]]), 1)
    np.testing.assert_allclose(sorted(coords[:, 0]), [-1, 0, 1])
    assert coords[2, 0] == pytest.approx(0)


# ---- properties ------------------------------------------------------------------------------

genotypes = arrays(np.int8, st.tuples(st.integers(4, 8), st.integers(3, 12)), elements=st.integers(0, 2)).filter(
    lambda m: (m.std(axis=0) > 0).any()
)


@given(genotypes, st.randoms(use_true_random=False))
@settings(deadline=None, max_examples=40)
def test_swapping_ref_and_alt_or_sample_order_keeps_distances(mat, rnd):
    """Which allele is REF is arbitrary, and so is column order: pairwise distances must not change."""
    n = min(mat.shape[0] - 1, mat.shape[1])

    def dist(coords):
        return np.linalg.norm(coords[:, None] - coords[None], axis=2)

    base = dist(ap.compute_pca(mat, n)[0])
    flip = mat.copy()
    j = rnd.randrange(mat.shape[1])
    flip[:, j] = 2 - flip[:, j]
    np.testing.assert_allclose(dist(ap.compute_pca(flip, n)[0]), base, atol=1e-8)
    order = list(range(mat.shape[0]))
    rnd.shuffle(order)
    np.testing.assert_allclose(dist(ap.compute_pca(mat[order], n)[0]), base[np.ix_(order, order)], atol=1e-8)


@given(genotypes)
@settings(deadline=None, max_examples=40)
def test_explained_variance_is_a_finite_share(mat):
    _, var = ap.compute_pca(mat, 10)
    assert np.isfinite(var).all() and (var >= -1e-12).all() and var.sum() <= 1 + 1e-9


# ---- which sites count -----------------------------------------------------------------------


def test_only_varying_autosomal_biallelic_snvs_are_used(tmp_path):
    """The report says "VCF with biallelic SNPs". VCF 4.3 section 1.6.1: ALT is comma separated for
    multi-allelic sites, `*` and `<...>` are not bases. chrX in males is haploid (1.6.2, GT) so it
    separates sexes, not ancestries."""
    rows = [
        ("1", 1, "A", "G", SPLIT),
        ("chr2", 1, "C", "T", ["0/1", "0/0", "0/0", "1/1", "0/1", "0/0"]),
        ("1", 2, "A", "G,T", SPLIT),
        ("1", 3, "AT", "A", SPLIT),
        ("1", 4, "A", "*", SPLIT),
        ("1", 5, "A", "<DEL>", SPLIT),
        ("chrX", 6, "A", "G", ["0", "1", "0", "1", "0", "1"]),
        ("MT", 7, "A", "G", SPLIT),
        ("1", 8, "A", "G", ["0/0"] * 6),
        ("1", 9, "A", "G", ["./."] * 6),
        ("1", 1, "A", "G", SPLIT),
    ]
    out = tmp_path / "out"
    ap.run_analysis(write_vcf(tmp_path / "m.vcf", SIX, rows), None, out, no_figures=True)
    result = json.loads((out / "result.json").read_text())
    assert result["summary"]["n_variants"] == 2
    assert result["summary"]["n_variants_input"] == 11
    assert result["data"]["variants_excluded"] == {
        "multi_allelic": 1, "not_a_snv": 3, "not_autosomal": 2, "duplicate_position": 1, "no_variation": 2,
    }
    assert "11" in (out / "report.md").read_text()


# ---- confident wrong output ------------------------------------------------------------------


@pytest.mark.parametrize("samples,gts,why", [
    (["S1"], ["0/1"], "sample"),
    (["A_1", "A_2"], ["0/0", "1/1"], "sample"),
    (SIX, ["0/0"] * 6, "varies"),
    (SIX, ["./."] * 6, "varies"),
])
@pytest.mark.parametrize("save", [True, False])
def test_no_pca_is_reported_when_none_exists(tmp_path, samples, gts, why, save):
    """With one sample or no variation the total variance is 0, so a share of it is 0/0."""
    vcf = write_vcf(tmp_path / "x.vcf", samples, [("1", i, "A", "G", gts) for i in range(1, 20)])
    out = tmp_path / "out"
    done = cli("--input", vcf, *(["--output", out] if save else []))
    assert done.returncode == 1
    assert why in done.stderr and "Traceback" not in done.stderr
    assert "nan" not in done.stdout.lower() and not (out / "report.md").exists()


def test_sample_with_few_calls_is_named(tmp_path):
    """Imputed calls pull a sample to the centre, where it looks admixed. PLINK's --mind default is 10%."""
    rows = [("1", i, "A", "G", SPLIT[:5] + (["1/1"] if i <= 2 else ["./."])) for i in range(1, 11)]
    out = tmp_path / "out"
    ap.run_analysis(write_vcf(tmp_path / "m.vcf", SIX, rows), None, out, no_figures=True)
    result = json.loads((out / "result.json").read_text())
    assert result["data"]["high_missingness_samples"] == {"B_3": 0.8}
    report = (out / "report.md").read_text()
    assert "B_3" in report and "80.0%" in report


def test_mistyped_population_map_stops_the_run(split_vcf, tmp_path):
    done = cli("--input", split_vcf, "--pop-map", tmp_path / "nope.csv", "--output", tmp_path / "out")
    assert done.returncode == 1 and "nope.csv" in done.stderr
    assert not (tmp_path / "out/report.md").exists()


def test_numeric_ids_and_the_label_na_survive(tmp_path):
    """`001` is an ID, not the number 1; `NA` is a label (North Africa), not a missing value."""
    path = tmp_path / "pops.csv"
    path.write_text("sample_id,population\n001,NA\n002,EUR\n")
    assert ap.load_population_map(path, []) == {"001": "NA", "002": "EUR"}


@pytest.mark.parametrize("name,sep", [("p.csv", "\t"), ("p.txt", ","), ("p.tsv", "\t")])
def test_separator_comes_from_the_content(tmp_path, name, sep):
    (tmp_path / name).write_text(f"sample{sep}pop\nS1{sep}AFR\n")
    assert ap.load_population_map(tmp_path / name, []) == {"S1": "AFR"}


def test_unmapped_samples_are_named(split_vcf, tmp_path):
    pops = tmp_path / "p.csv"
    pops.write_text("sample_id,population\n" + "".join(f"{s},X\n" for s in SIX[:5]))
    ap.run_analysis(split_vcf, pops, tmp_path / "out", no_figures=True)
    assert "B_3" in (tmp_path / "out/report.md").read_text()
    assert json.loads((tmp_path / "out/result.json").read_text())["data"]["samples_not_in_map"] == ["B_3"]


def test_map_that_matches_no_sample_stops_the_run(split_vcf, tmp_path):
    pops = tmp_path / "p.csv"
    pops.write_text("sample_id,population\nQ1,X\n")
    done = cli("--input", split_vcf, "--pop-map", pops, "--output", tmp_path / "out")
    assert done.returncode == 1 and "none of" in done.stderr.lower()


def test_labels_guessed_from_ids_are_declared(split_vcf, tmp_path):
    ap.run_analysis(split_vcf, None, tmp_path / "out", no_figures=True)
    result = json.loads((tmp_path / "out/result.json").read_text())
    assert result["data"]["label_source"] == "sample_id_prefix"
    assert "guessed" in (tmp_path / "out/report.md").read_text()


def test_report_says_no_reference_panel_was_used(split_vcf, tmp_path):
    """The code reads one VCF and no panel, so nothing may read as placement against SGDP."""
    ap.run_analysis(split_vcf, None, tmp_path / "out", no_figures=True)
    assert "No reference panel" in (tmp_path / "out/report.md").read_text()
    assert json.loads((tmp_path / "out/result.json").read_text())["data"]["reference_panel"] is None


@pytest.mark.parametrize("text", ["", "not a vcf\n", HEADER + "S1\tS2\tS3\n"])
def test_unusable_file_is_a_clean_error(tmp_path, text):
    path = tmp_path / "bad.vcf"
    path.write_text(text)
    done = cli("--input", path, "--output", tmp_path / "out")
    assert done.returncode == 1 and "Error" in done.stderr and "Traceback" not in done.stderr


@pytest.mark.parametrize("n", ["0", "-2"])
def test_component_count_must_be_positive(split_vcf, n):
    done = cli("--input", split_vcf, "--n-components", n)
    assert done.returncode != 0 and "Traceback" not in done.stderr


def test_skill_md_documents_only_real_flags_and_files(tmp_path):
    """SKILL.md once told users to pass --vcf, which argparse rejects."""
    import re
    text = (SKILL_DIR / "SKILL.md").read_text()
    known = set(re.findall(r"--[a-z-]+", cli("--help").stdout))
    for line in re.findall(r"ancestry_pca\.py((?:[^\n]*\\\n)*[^\n]*)", text):
        assert set(re.findall(r"--[a-z][a-z-]+", line)) <= known, line
    ap.run_analysis(ap.DEMO_VCF, ap.DEMO_POP_MAP, tmp_path, demo=True)
    for name in ("report.md", "result.json", "tables/pc_coordinates.csv", "tables/variance_explained.csv",
                 "figures/pca_composite.png", "reproducibility/commands.sh", "reproducibility/environment.yml",
                 "reproducibility/checksums.sha256"):
        assert (tmp_path / name).is_file() and Path(name).name in text


@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    from inline_snapshot import snapshot
    from clawbio.common import demo_runner
    assert demo_runner.demo_outputs("claw-ancestry-pca", tmp_path) == snapshot({'report.md': """\
# Ancestry Decomposition PCA

**Date**: <TIMESTAMP> UTC
**Skill**: claw-ancestry-pca
**Version**: 0.2.0
**Samples**: 50
**Populations**: 5
**Variants analysed**: 499
**Components computed**: 10
**Input files**:
- `demo_populations.vcf`: `f847bb32a384508cd062bda6caac0979297dbef3fe14d7e645c2b21f1f9f7c68`
- `demo_population_map.csv`: `38e694611ada17aa7d4d48013b7e35e3eec294a80192dff5455514a665080152`

---
## Variance Explained

| Component | Variance | Cumulative |
|-----------|----------|------------|
| PC1 | 7.61% | 7.61% |
| PC2 | 4.87% | 12.48% |
| PC3 | 3.82% | 16.30% |
| PC4 | 3.70% | 20.00% |
| PC5 | 3.00% | 23.00% |
| PC6 | 2.97% | 25.97% |
| PC7 | 2.80% | 28.77% |
| PC8 | 2.78% | 31.56% |
| PC9 | 2.62% | 34.17% |
| PC10 | 2.59% | 36.76% |

## Population Composition

| Population | Count | Proportion |
|------------|-------|------------|
| AFR | 8 | 16.0% |
| AMR | 5 | 10.0% |
| EAS | 7 | 14.0% |
| EUR | 22 | 44.0% |
| SAS | 8 | 16.0% |

## PCA Plots

![PCA Composite](figures/pca_composite.png)

**Panel A** (PC1 vs PC2): Main axis of population structure.
**Panel B** (PC2 vs PC3): Finer population differentiation.
**Panel C** (PC1 vs PC3): Third axis of variation.
**Panel D** (Scree plot): Variance explained per component.

## Interpretation

- **No reference panel was used.** Axes describe only the samples in this VCF. A sample's position is not a
  placement among world populations and not a percentage of any ancestry.
- With no structure at all, each PC would explain about 2.04%. PCs close to that are mostly noise.
- Close relatives, genotyping batches and long LD blocks can also create a PC. This skill does not test for them.
- The sign of a PC is arbitrary: left and right can swap between runs or tools.

## Methods

- **Tool**: ClawBio Ancestry PCA v0.2.0
- **PCA**: scikit-learn PCA on the centred, unscaled 0/1/2 count of ALT alleles
- **Missing data**: Per-variant mean imputation
- **Sites**: 499 of 500 VCF records used (left out: no variation 1)
- **Not done**: LD pruning, removal of relatives, minor allele frequency filter, comparison with a reference panel

## References

- To compare with world populations, merge the cohort with a panel before running, for example
  Mallick, S. et al. (2016). The Simons Genome Diversity Project. Nature, 538, 201-206.
- Corpas, M. (2026). ClawBio. https://github.com/ClawBio/ClawBio

## Reproducibility

```bash
python skills/claw-ancestry-pca/ancestry_pca.py \\
    --input demo_populations.vcf --pop-map demo_population_map.csv --output demo_output
```

---

## Disclaimer

*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*
""", 'result.json': """\
{
  "skill": "claw-ancestry-pca",
  "version": "0.2.0",
  "completed_at": "<TIMESTAMP>",
  "input_checksum": "sha256:f847bb32a384508cd062bda6caac0979297dbef3fe14d7e645c2b21f1f9f7c68",
  "datasets": [],
  "summary": {
    "n_samples": 50,
    "n_variants": 499,
    "n_variants_input": 500,
    "n_populations": 5,
    "n_components": 10,
    "pc1_variance": 7.61,
    "pc2_variance": 4.87
  },
  "data": {
    "population_counts": {
      "AFR": 8,
      "AMR": 5,
      "EAS": 7,
      "EUR": 22,
      "SAS": 8
    },
    "variance_explained": [
      0.076102,
      0.048713,
      0.038195,
      0.036982,
      0.030041,
      0.029709,
      0.027982,
      0.02784,
      0.026182,
      0.025866
    ],
    "reference_panel": null,
    "variants_excluded": {
      "multi_allelic": 0,
      "not_a_snv": 0,
      "not_autosomal": 0,
      "duplicate_position": 0,
      "no_variation": 1
    },
    "high_missingness_samples": {},
    "samples_not_in_map": [],
    "label_source": "population_map"
  }
}\
""", 'tables/pc_coordinates.csv': """\
sample_id,population,PC1,PC2,PC3,PC4,PC5,PC6,PC7,PC8,PC9,PC10
AFR_001,AFR,6.588584104475459,-2.4032581363144425,-2.206847479328907,3.18660983764428,2.045433765795111,3.8635128801406764,1.7034123070236369,1.5517224073009666,4.697853495703856,2.125915854149271
AFR_002,AFR,5.500074576751847,-1.3239001391177567,-1.7152282564757828,2.7491666501223646,4.405876490176543,0.20797273103472788,-5.310484958562185,0.41620429371307477,-2.2677662986156646,-2.174861948167946
AFR_003,AFR,6.622481881926123,-2.219365140592433,1.0863013276630198,4.285988572446731,1.6919006393142093,-2.5205522748712896,0.11362742048491667,1.5530410147475924,0.23723659218664,2.837320790673958
AFR_004,AFR,6.752906044066402,-1.8842529026646921,1.8568062452645582,3.521393640328779,-0.10404068340049841,-2.4407060747576765,-1.592013131067639,5.010883538596211,4.027657861212498,1.5265766553803901
AFR_005,AFR,7.06436821372616,-2.7485963963962483,-0.5696956941090396,1.1900391874062632,-0.7376323162482389,1.342417638889748,3.032101039838602,-0.6886027509921812,-3.454379332782649,-1.1086114739693362
AFR_006,AFR,7.361290987534117,-1.1879065700063154,1.2413814422478966,3.2711839240175475,-2.8537720676642224,5.441340411307702,-1.17198545062291,-2.3385186232621495,-3.3737671466427255,-0.15425519961207462
AFR_007,AFR,5.50941330259316,-2.03552836321791,1.3288569320441768,3.139541225795038,-0.7998620374066018,-2.956476227942688,5.675543484462224,-3.5805162431119797,1.6521397509822404,1.3551543226661031
AFR_008,AFR,5.30418254296342,-2.172116794690011,1.4507895287396049,3.797073731343414,-3.0152166554068454,-2.6264360358146046,-2.511177739610297,-2.4526074551568975,-0.5799524447827676,-4.477034350507962
AMR_001,AMR,1.992299939929458,2.466490613262745,6.062350663835782,-3.7681890334848647,-1.5692283496631088,1.6480843977423913,-0.4251030779476559,1.7230575197135225,0.06829281867043337,4.215350249595952
AMR_002,AMR,2.0250481395907403,0.6898415631979736,6.2565635576975644,-4.928425016811486,-1.0915042882185761,-0.7226825900842409,0.7849425395878605,1.2352505481420528,0.4046240633822967,-1.5452120277365502
AMR_003,AMR,2.0157448270476324,0.8010006022901924,5.259737902186875,-2.3921073556020707,5.65212521519309,4.256418146578023,-1.7300492702936627,-1.3579882152377314,3.926843133234203,-1.2994890829407018
AMR_004,AMR,0.4191880014742334,1.2777905896843051,6.150447939220375,-3.8633286462884486,2.0313674761817464,-0.9656896947747985,-3.1784010652308115,1.2854731321861685,-0.8993596737178925,1.346022698823585
AMR_005,AMR,2.083482458187155,0.6432646812366218,4.5460377119940985,-3.046594395727233,-3.9771978784759656,1.4069430928693105,2.393152079623009,-1.9808885389423003,0.6388995488402478,-1.768475055024346
EAS_001,EAS,-2.4650626070106876,5.825048734806156,0.9409384211685744,1.8415770670711393,0.46725592709927866,2.8301046230270974,-3.2103462256150577,0.7829193967441561,-0.7464825706265408,-0.6174407004279255
EAS_002,EAS,-2.0128431487625247,5.716532023273469,2.3236894693297994,2.798206307636072,-0.447214691773284,3.389029580234916,3.143685377231602,-0.17440992148960324,-1.437477171831693,-1.5846370833658034
EAS_003,EAS,-2.319483798328544,6.248314783484856,0.6119450685930052,2.2708824036837694,0.5678170273624232,-2.3672343116445815,-0.010756610962792758,-0.10206070867754058,0.49556786893420895,-1.6692597345337763
EAS_004,EAS,-1.6152145289936455,4.947917500192083,-0.5033790537961577,1.7751646530957637,1.2180649810510704,-0.5963665365873465,-0.5121644176032678,0.6286919051806632,-0.6904741007180549,-1.6106224074115951
EAS_005,EAS,-1.9619495547207162,5.457645797757852,-1.5318756279625143,3.6493649566558966,-1.8994176342998357,-0.009071612340075624,1.4903552091016385,3.181040229686095,-0.516042618805218,1.0463882498248085
EAS_006,EAS,-2.1784452403338257,6.958535652072076,1.2639434944025951,3.5473781099161688,-0.05361018865287152,-1.3143214027821444,0.8920972441851259,-0.152890219118126,-1.7462789607603584,-0.3175330055735972
EAS_007,EAS,-3.2003522300636016,6.059148135142756,-0.24369122872554877,2.9489669906913307,2.098329899387782,-3.041452196702952,2.5206632683696597,-0.8734147833597062,2.79855295249829,2.5554004345434618
EUR_001,EUR,-3.0050197933914085,-2.385174092298824,-2.0022240625172834,0.3451641991898051,2.8747801509864357,2.344853558200546,0.43178515287122304,-1.2470268960530242,0.16059977838043327,2.966252387014266
EUR_002,EUR,-2.9508428961943154,-3.322659993405623,0.5324082307118293,-0.5666602475014352,-1.84278565360564,-0.21175395273986267,1.0733407611257093,-1.5934649932350569,2.485800879532836,-1.4668660191917289
EUR_003,EUR,-3.6625593934558003,-3.3674306828791676,0.985851792441881,0.84773298657309,-1.0969963954025954,2.666360307564286,-0.9446763881369814,-0.0401098827932717,-1.2056614533006569,-2.9273956515321737
EUR_004,EUR,-2.620641953312174,-0.883942309030502,1.5176582326266648,0.5723342753885193,0.26083018609235686,1.386742390497149,-1.8672189463840017,-4.973894275751362,0.23279753047496682,0.8238097581043571
EUR_005,EUR,-4.171600699158693,-2.4616450145777438,-1.6933434884773817,-1.1197056549292563,1.489604443800173,-0.5829468590382506,-3.1130099984366626,0.15050228388495523,3.8722635998828316,1.722561129796175
EUR_006,EUR,-2.5074912854617075,-1.3640669899869484,-0.6088850728115471,0.7444004037245537,-3.5197592464056116,1.083577463741279,1.592045997176607,2.5170949084857415,0.6968555783927823,0.5366232570485528
EUR_007,EUR,-3.3626134828898584,-1.7015491315460514,1.0594211431898095,-1.6071999381369158,-2.2761094160380417,-4.60825031720281,-0.8017300987408791,1.7756995206338593,1.9613298598755062,-2.967817584920869
EUR_008,EUR,-4.132714929769827,-1.7021096063465124,-1.023979480224766,2.247211568802271,-0.688358707222918,-0.009239952940967723,1.625720593822179,1.6765263964248265,0.5610127216957725,0.5723117242511953
EUR_009,EUR,-2.2932062223572918,-2.2252797208210784,-1.913068087010586,-0.1247893071605309,0.9559722961566741,1.85374423251742,1.3949686513189619,3.77063238998776,0.06035630974148952,-3.338740441386121
EUR_010,EUR,-2.2601118780396203,-2.543803307020827,0.3032003991893551,1.0036966478917644,-1.5584032418752927,-1.1306633269858484,-2.4682151380713515,-3.629932490419558,-1.4905833363270704,3.9108305485368193
EUR_011,EUR,-4.167693640552881,-1.6917502072574144,-0.2555230458541812,-0.8016387337285853,1.263342835926397,1.7832584646232894,0.3189840304953703,-1.3297449306889093,-3.192043950445183,0.22355104789833377
EUR_012,EUR,-3.0274329728100087,-0.04489668211279005,-0.5313592363242774,0.3377934182186127,-5.3460058081167965,0.7805093860813958,-4.647976463313432,0.7969496524829358,2.810023029657602,1.7258617729957308
EUR_013,EUR,-2.9875903352605397,-2.976681314621196,-1.5752421810379695,0.5189689359156394,-1.6552791520009906,-1.583475857964358,-0.536636653150104,-1.7411825894757558,2.563469032308795,-1.1976192787354232
EUR_014,EUR,-3.7686359380488166,-4.008616014068067,0.5262553884369987,-0.9852596016242672,2.1070442849458515,-0.9285063450082255,4.182443885823889,4.330383147465327,-1.6559600300706157,-1.1845434513668145
EUR_015,EUR,-2.0504611474126686,-0.469905690978603,-0.019035025335270402,0.5699860315012055,2.015405427285692,0.5202439132496621,-0.5278359265072113,-1.4828714497725504,-0.15711034503958815,-2.7288311458759886
EUR_016,EUR,-4.488670978975389,-1.0300412301843138,-1.2833272966018023,-0.6494936817715771,-0.4883277057311102,0.0877047174148376,0.18503325342274152,-4.97841391128038,-0.501111831868485,3.6224793066803898
EUR_017,EUR,-2.7462219392758205,-3.178536221413854,1.9175094838199072,-0.46571753986035913,1.7348473414008778,-2.4550950594497745,1.9391384680807855,-0.5941663418208277,-2.3624574860356318,-0.07728101605281476
EUR_018,EUR,-3.4181475318635575,-1.1214938817617175,-1.9193486433277192,-0.1052402049855088,-1.7467971616301043,-0.2590665684937369,-3.90712031942651,0.09426523450906892,-0.22987064622875017,1.3690718743119732
EUR_019,EUR,-2.5648246753502706,-2.156469281876722,-2.14144985561307,-2.4504787657754004,-0.9562910936079748,4.905205445604309,3.5150268026339067,1.1669873305559262,-0.5498883057110716,-0.2174865314771818
EUR_020,EUR,-2.623786656818428,-2.8655666794461223,-1.0678847446536401,1.8346374423555891,1.9765446546545453,0.31047004097950065,-2.94129133705857,4.355774048010625,-3.1394352558069425,-0.42810620859579634
EUR_021,EUR,-2.456644245235249,-1.996876040111891,2.123086676251699,-0.40748573048210707,2.1843918448292268,0.6131075028550116,1.5553041033508868,1.0910581639713695,1.0025900952049094,1.2922811193803247
EUR_022,EUR,-3.2194015411023087,-1.9058672010898448,-0.0029246078519966846,1.1774382148884732,1.3580522542447222,-4.225656769519564,1.4363037767722946,-2.0259183426109404,-1.9381424780892764,-1.124460555581702
SAS_001,SAS,2.8578186371108276,1.2351303356942973,-4.7081401835980685,-4.972077174767763,-0.8806250021576771,0.005731216770816673,0.21755912079337358,2.024616927684317,1.6974141756320804,-3.015184697906283
SAS_002,SAS,3.5075102751836345,0.11234609764862843,0.19636177390104903,-4.747257638662263,2.0391744235643445,-4.562262466450105,-0.17175082436034456,-0.7202569484017323,-1.522134676350055,-1.6054531229099076
SAS_003,SAS,2.6923698332260475,2.104587889489552,-3.449960692522846,-3.4272834196173463,1.626289632919827,-0.06578312914633216,0.014073237621641447,1.5102549630762414,-5.205477079923779,3.6588883067378895
SAS_004,SAS,2.015706479437923,2.7110994887559143,-3.0502127938155565,-1.9507790523292334,-4.428722846753282,1.1318273023880852,0.4100737275644893,-0.06489263197034799,1.3268125945715779,-0.8743657684536098
SAS_005,SAS,3.9826334062726927,0.3092416082988624,-1.620597729409035,-2.9305044423977473,-3.160506489847954,-3.4326571616081756,-0.6389467060670335,1.2215400462947883,-3.939245042501341,2.983491007500009
SAS_006,SAS,3.119435085319241,3.1570716846969997,-5.073430511974224,-1.9752730218326633,3.257579187832261,-0.4552034720219005,-0.49279114136088137,-3.8485070250195377,1.6228137967899912,-3.8741977466439637
SAS_007,SAS,2.74481879938512,1.682605326122623,-3.294758815108022,-3.847752883667643,3.232141255119094,-0.0961958676566494,2.022851785138299,-1.6265347179867167,1.826989201892317,2.591333889777387
SAS_008,SAS,4.080307708748779,2.975672628727662,-5.536129930489929,-3.0386598951593693,-2.3605069297136776,0.30858662021677075,-0.9525514293904135,-0.25175411285005533,0.9723059673032045,0.34830490421105725
""", 'tables/variance_explained.csv': """\
component,variance_explained,cumulative
PC1,0.0761024102179469,0.0761024102179469
PC2,0.04871314960803685,0.12481555982598375
PC3,0.03819483049928446,0.1630103903252682
PC4,0.036982422460285075,0.19999281278555328
PC5,0.03004084456375479,0.23003365734930808
PC6,0.0297086746364528,0.2597423319857609
PC7,0.02798153971391601,0.28772387169967695
PC8,0.02783990168429502,0.31556377338397196
PC9,0.026182144903722494,0.34174591828769446
PC10,0.025865955517337218,0.3676118738050317
"""})
