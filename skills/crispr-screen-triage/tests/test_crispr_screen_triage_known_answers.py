"""
test_crispr_screen_triage_known_answers.py — expected values from outside the code.

Sources are cited per test: the normalisation step of MAGeCK (Li W, Xu H, Xiao T,
et al. "MAGeCK enables robust identification of essential genes from genome-scale
CRISPR/Cas9 knockout screens." Genome Biol 2014;15:554, PMID 25476604), which
normalises read counts between samples by the median ratio before any fold change
is computed, and hand arithmetic on log2 fold changes.
"""

import importlib.util
import math
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = SKILL_DIR / "crispr_screen_triage.py"


def load_module():
    spec = importlib.util.spec_from_file_location("crispr_screen_triage_ka", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rows(spec, essentiality=0.9, druggability=0.9):
    """spec: {gene: [(control, treatment), ...]}"""
    out = []
    for gene, pairs in spec.items():
        for i, (control, treatment) in enumerate(pairs, 1):
            out.append(
                {
                    "guide_id": f"g{gene}_{i}",
                    "gene": gene,
                    "control_count": float(control),
                    "treatment_count": float(treatment),
                    "essentiality": essentiality,
                    "druggability": druggability,
                }
            )
    return out


def by_gene(result):
    return {gene["gene"]: gene for gene in result["genes"]}


# ---------------------------------------------------------------------------
# Library depth
# ---------------------------------------------------------------------------


def test_uniform_depth_difference_is_not_read_as_depletion():
    """A treatment library at half the depth, with no dropout, must score ~0.

    Every guide here keeps exactly the same share of its library; only the
    sequencing depth differs. MAGeCK (Li et al. 2014, Genome Biol 15:554)
    normalises counts between samples by the median ratio before computing any
    fold change precisely so that this shift is removed. Unnormalised, each
    guide reads as log2(0.5) = -1.0 and the screen reports every gene as a
    one-fold depleted hit.
    """
    module = load_module()
    spec = {gene: [(1000, 500), (900, 450)] for gene in ("BRCA1", "PARP1", "SAFE1")}
    result = module.triage_genes(rows(spec))
    for gene in result["genes"]:
        assert abs(gene["median_log2_fold_change"]) < 0.05, gene
        assert gene["priority"] == "watch", gene
    assert result["top_hits"] == []


def test_normalisation_factor_is_reported():
    """The size factor must be in result.json, not applied invisibly.

    A reader cannot check a fold change without knowing what the counts were
    divided by (Li et al. 2014).
    """
    module = load_module()
    spec = {gene: [(1000, 500), (900, 450)] for gene in ("A", "B", "C")}
    result = module.triage_genes(rows(spec))
    factor = result["summary"]["treatment_size_factor"]
    assert factor == pytest.approx(0.5, abs=0.02)


def test_real_depletion_survives_normalisation():
    """Genuine dropout must still be called once the depth shift is removed.

    Eight neutral guides at ratio ~1.0 set the median, so the size factor is
    ~1.0 and the two BRCA1 guides keep their hand-computed depletion:
    log2((190 + 1) / (1200 + 1)) = log2(191/1201) = -2.653.
    """
    module = load_module()
    spec = {
        "BRCA1": [(1200, 190), (980, 160)],
        "NEUTRAL1": [(1000, 1000), (900, 900)],
        "NEUTRAL2": [(820, 820), (760, 760)],
        "NEUTRAL3": [(1100, 1100), (1050, 1050)],
        "NEUTRAL4": [(690, 690), (720, 720)],
    }
    result = module.triage_genes(rows(spec))
    assert result["summary"]["treatment_size_factor"] == pytest.approx(1.0, abs=0.01)
    brca1 = by_gene(result)["BRCA1"]
    assert brca1["median_log2_fold_change"] == pytest.approx(-2.63, abs=0.05)
    assert brca1["priority"] == "high"


def test_enriched_gene_is_never_a_hit():
    """A gene that gains reads has no depletion, so it cannot reach 'medium'.

    The score's depletion term is max(0, -median log2FC), so an enriched gene
    gets at most 0.25 (druggability) + 0.20 (essentiality) = 0.45, below the
    0.75 'medium' threshold, whatever its annotations. This skill triages
    dropout screens only; a positive-selection hit must not be presented as
    one of its hits.
    """
    module = load_module()
    spec = {
        "UP": [(300, 1200), (280, 1150)],
        "NEUTRAL1": [(1000, 1000), (900, 900)],
        "NEUTRAL2": [(820, 820), (760, 760)],
    }
    result = module.triage_genes(rows(spec, essentiality=1.0, druggability=1.0))
    up = by_gene(result)["UP"]
    assert up["median_log2_fold_change"] > 0
    assert up["priority"] == "watch"
    assert up["priority_score"] <= 0.45


# ---------------------------------------------------------------------------
# Hand arithmetic
# ---------------------------------------------------------------------------


def test_guide_log2_fold_change_by_hand():
    """log2((250 + 1) / (1000 + 1)) = log2(251/1001) = -1.9957 -> -1.996.

    The size factor is 1.0 here because every neutral guide is unchanged and
    the depleted guide pair cannot be the median of ten guides.
    """
    module = load_module()
    spec = {
        "HIT": [(1000, 250), (1000, 250)],
        "N1": [(1000, 1000), (900, 900)],
        "N2": [(800, 800), (700, 700)],
        "N3": [(600, 600), (500, 500)],
    }
    result = module.triage_genes(rows(spec))
    guide = next(g for g in result["guides"] if g["guide_id"] == "gHIT_1")
    assert guide["log2_fold_change"] == pytest.approx(math.log2(251 / 1001), abs=0.002)


def test_gene_value_is_the_median_not_the_mean_of_its_guides():
    """Four guides, one an outlier: the median ignores it, the mean would not.

    Guide log2FCs are about -0.06, -0.06, -0.06 and -3.0; the mean is -0.8 and
    the median is -0.06. SKILL.md states the median is used so that one noisy
    guide cannot dominate, and that is checked here rather than assumed.
    """
    module = load_module()
    spec = {
        "G": [(1000, 960), (1000, 960), (1000, 960), (1000, 124)],
        "N1": [(1000, 1000), (900, 900)],
        "N2": [(800, 800), (700, 700)],
    }
    result = module.triage_genes(rows(spec))
    gene = by_gene(result)["G"]
    assert gene["median_log2_fold_change"] == pytest.approx(-0.06, abs=0.03)


def test_demo_top_hit_is_brca1_with_hand_checkable_depletion():
    """The committed demo's top hit, from the file rather than from the code.

    demo_screen_counts.csv has twelve neutral guides at ratio ~1.0, so the
    median size factor is ~0.98 and gBRCA1_1 is
    log2((190/0.98 + 1) / (1200 + 1)) ~= -2.62.
    """
    module = load_module()
    result = module.triage_genes(module.load_counts(SKILL_DIR / "demo_screen_counts.csv"))
    assert result["summary"]["treatment_size_factor"] == pytest.approx(0.98, abs=0.03)
    genes = by_gene(result)
    assert result["genes"][0]["gene"] == "BRCA1"
    assert genes["BRCA1"]["median_log2_fold_change"] == pytest.approx(-2.62, abs=0.06)
    assert genes["BRCA1"]["priority"] == "high"
    # The safe-harbour and noise genes are the controls: they must not be hits.
    for neutral in ("SAFE1", "CTRL2", "CTRL3", "CTRL4", "CTRL5"):
        assert genes[neutral]["priority"] == "watch", neutral


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


@settings(deadline=None, max_examples=50)
@given(scale=st.floats(min_value=0.05, max_value=20.0))
def test_rescaling_the_whole_treatment_library_does_not_change_the_ranking(scale):
    """Multiplying every treatment count by one factor must not move a gene.

    This is what normalisation is for: the ranking is a property of the screen,
    not of how deeply the treatment sample happened to be sequenced
    (Li et al. 2014).
    """
    module = load_module()
    spec = {
        "HIT": [(1000, 200), (900, 180)],
        "MILD": [(1000, 600), (900, 540)],
        "N1": [(1000, 1000), (900, 900)],
        "N2": [(800, 800), (700, 700)],
        "N3": [(600, 600), (500, 500)],
    }
    base = module.triage_genes(rows(spec))
    scaled_spec = {
        gene: [(c, round(t * scale, 3)) for c, t in pairs] for gene, pairs in spec.items()
    }
    scaled = module.triage_genes(rows(scaled_spec))
    assert [g["gene"] for g in base["genes"]] == [g["gene"] for g in scaled["genes"]]
    for before, after in zip(base["genes"], scaled["genes"]):
        assert after["median_log2_fold_change"] == pytest.approx(
            before["median_log2_fold_change"], abs=0.15
        )
