"""Answers from outside this code: Punnett-square probabilities, hand arithmetic, the file format.

Mendelian inheritance fixes every probability checked here, independently of this implementation:
a cross of two heterozygous carriers of an autosomal recessive condition gives 1/4 affected
offspring and 1/2 heterozygous offspring (Mendel 1866, and any genetics textbook; the ratios are
the 25/50/25 split per pregnancy is stated in MedlinePlus's "Autosomal recessive" article,
medlineplus.gov/ency/article/002052.htm). A carrier
crossed with an affected (homozygous) parent gives 1/2 affected, and two affected parents 1.
For an autosomal dominant condition one affected heterozygous parent gives 1/2 affected offspring.

The genomes in `reference/demo_generation` are invented characters, not people, and the conditions
in `reference/disease_registry.json` are invented too.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from genome_match import (  # noqa: E402
    DEMO_DISEASE_REGISTRY,
    DEMO_GENOMES_DIR,
    GenomeMatchError,
    compute_compatibility,
    expected_offspring_heterozygosity,
    load_disease_registry,
    load_genomes,
    match_generation,
    offspring_disease_risk,
    run_match,
    select_mating_pairs,
    trait_complementarity,
)

REGISTRY = load_disease_registry(DEMO_DISEASE_REGISTRY)


def person(dosages: dict, traits: dict | None = None, sex: str = "Male", pid: str = "x") -> dict:
    """A genome with the given ALT dosage (0, 1 or 2) at each named locus."""
    loci = {}
    for locus_id, dose in dosages.items():
        alleles = {0: ["A", "A"], 1: ["A", "T"], 2: ["T", "T"]}[dose]
        loci[locus_id] = {"ref": "A", "alt": "T", "alleles": alleles}
    return {"id": pid, "name": pid, "sex": sex, "generation": 0, "loci": loci,
            "trait_scores": traits or {}}


# --- offspring heterozygosity -----------------------------------------------------------------

@pytest.mark.parametrize(
    "dose_a,dose_b,expected",
    [
        (1, 1, 0.5),   # Aa x Aa -> 1 AA : 2 Aa : 1 aa, so half the offspring are heterozygous
        (0, 2, 1.0),   # AA x aa -> every offspring Aa
        (1, 0, 0.5),   # Aa x AA -> half Aa
        (1, 2, 0.5),   # Aa x aa -> half Aa
        (0, 0, 0.0),   # AA x AA -> none
        (2, 2, 0.0),   # aa x aa -> none
    ],
)
def test_offspring_heterozygosity_matches_the_punnett_square(dose_a, dose_b, expected):
    """The first version compared the parents' allele *sets*: Aa x Aa scored 0 and Aa x AA scored
    1, where the Punnett square gives 0.5 for both."""
    result = expected_offspring_heterozygosity(person({"L1": dose_a}), person({"L1": dose_b}))
    assert result["score"] == pytest.approx(expected)
    assert result["n_loci"] == 1


def test_heterozygosity_averages_over_the_loci_both_carry():
    a = person({"L1": 0, "L2": 1, "L3": 2})
    b = person({"L1": 2, "L2": 1, "L4": 0})
    result = expected_offspring_heterozygosity(a, b)
    assert result["n_loci"] == 2 and result["shared_loci"] == 2
    assert result["score"] == pytest.approx((1.0 + 0.5) / 2)


def test_no_shared_locus_scores_zero_and_says_so():
    result = expected_offspring_heterozygosity(person({"L1": 1}), person({"L2": 1}))
    assert result == {"score": 0.0, "n_loci": 0, "per_locus": {}, "shared_loci": 0}


@given(
    dose_a=st.integers(min_value=0, max_value=2),
    dose_b=st.integers(min_value=0, max_value=2),
)
def test_heterozygosity_is_a_probability_and_is_symmetric(dose_a, dose_b):
    forward = expected_offspring_heterozygosity(person({"L": dose_a}), person({"L": dose_b}))
    backward = expected_offspring_heterozygosity(person({"L": dose_b}), person({"L": dose_a}))
    assert 0.0 <= forward["score"] <= 1.0
    assert forward["score"] == pytest.approx(backward["score"])


# --- disease risk -----------------------------------------------------------------------------

RECESSIVE = {"diseases": {"SIM-R": {"inheritance": "autosomal_recessive",
                                    "required_genotype": {"L1": "alt/alt"}, "severity": "severe"}}}
DOMINANT = {"diseases": {"SIM-D": {"inheritance": "autosomal_dominant",
                                   "required_genotype": {"L1": "ref/alt"}, "severity": "severe"}}}


@pytest.mark.parametrize(
    "dose_a,dose_b,expected",
    [
        (1, 1, 0.25),  # two carriers: the classic 25%
        (1, 2, 0.5),   # carrier x affected
        (2, 2, 1.0),   # two affected parents: every child affected
        (0, 2, 0.0),   # a non-carrier cannot pass the allele on
        (0, 1, 0.0),
    ],
)
def test_recessive_risk_is_the_real_probability(dose_a, dose_b, expected):
    """Every pair in which both parents carried an ALT allele used to be reported as "25%
    affected", so a cross certain to produce an affected child was understated fourfold."""
    result = offspring_disease_risk(person({"L1": dose_a}), person({"L1": dose_b}), RECESSIVE)
    if expected == 0.0:
        assert result["conditions"] == [] and result["risk"] == 0.0
    else:
        assert result["conditions"][0]["affected_offspring_probability"] == pytest.approx(expected)
        assert result["risk"] == pytest.approx(expected)
        assert f"{expected * 100:.0f}%" in result["conditions"][0]["risk"]


@pytest.mark.parametrize("dose_a,dose_b,expected", [(1, 0, 0.5), (0, 0, 0.0), (1, 1, 0.75), (2, 0, 1.0)])
def test_dominant_risk_is_the_chance_either_parent_passes_the_allele(dose_a, dose_b, expected):
    result = offspring_disease_risk(person({"L1": dose_a}), person({"L1": dose_b}), DOMINANT)
    assert result["risk"] == pytest.approx(expected)


def test_an_inheritance_mode_this_skill_cannot_score_is_reported_not_ignored():
    """A registry of X-linked conditions used to come back as a clean bill of health."""
    registry = {"diseases": {"SIM-X": {"inheritance": "x_linked_recessive",
                                      "required_genotype": {"L1": "alt/alt"}}}}
    result = offspring_disease_risk(person({"L1": 2}), person({"L1": 2}), registry)
    assert result["risk"] == 0.0 and result["conditions"] == []
    assert result["unscored"][0]["disease"] == "SIM-X"
    assert "x_linked_recessive" in result["unscored"][0]["inheritance"]


def test_a_condition_whose_locus_is_not_genotyped_is_reported_as_unscored():
    result = offspring_disease_risk(person({"L9": 1}), person({"L9": 1}), RECESSIVE)
    assert result["conditions"] == []
    assert "L1" in result["unscored"][0]["why"]
    assert "neither genome" in result["unscored"][0]["why"]


def test_one_genome_missing_the_locus_is_not_described_as_neither():
    """The message said "neither genome is genotyped" whenever either one lacked the locus, which
    sends the reader looking for the wrong missing file."""
    a = person({"L1": 1}, pid="ALPHA")
    b = person({"L9": 1}, pid="BETA")
    result = offspring_disease_risk(a, b, RECESSIVE)
    why = result["unscored"][0]["why"]
    assert "only one genome is genotyped" in why and "ALPHA" in why
    assert "neither" not in why


def test_two_independent_carrier_pairs_combine_as_independent_loci():
    """0.15 per flagged condition, as the first version had it, made two carrier pairs 0.30; the
    chance of a child affected by either is 1 - 0.75 x 0.75 = 0.4375."""
    registry = {"diseases": {
        "SIM-R1": {"inheritance": "autosomal_recessive", "required_genotype": {"L1": "alt/alt"}},
        "SIM-R2": {"inheritance": "autosomal_recessive", "required_genotype": {"L2": "alt/alt"}},
    }}
    result = offspring_disease_risk(person({"L1": 1, "L2": 1}), person({"L1": 1, "L2": 1}), registry)
    assert result["risk"] == pytest.approx(0.4375)


# --- composite score --------------------------------------------------------------------------

def test_composite_score_is_hand_computable():
    """0.50 x het + 0.50 x complementarity - 0.20 x risk, re-weighted over what exists."""
    a = person({"L1": 1}, {"t": 0.6}, sex="Male")
    b = person({"L1": 1}, {"t": 0.8}, sex="Female")
    complementarity = trait_complementarity(a, b)["score"]
    assert complementarity == pytest.approx(abs(0.6 - 0.8) * 0.3 + 0.7 * 0.7)
    result = compute_compatibility(a, b, RECESSIVE)
    expected = (0.50 * 0.5 + 0.50 * complementarity) / 1.00 - 0.20 * 0.25
    assert result["score"] == pytest.approx(round(expected, 4), abs=0.0005)
    assert result["disease_risk"] == 0.25


def test_a_pair_with_no_trait_sheet_is_not_scored_as_though_it_were_zero():
    """Re-weighting over the components that exist, rather than treating a missing trait sheet as
    0, keeps a pairing from being punished for data the simulation never wrote."""
    a = person({"L1": 0}, sex="Male")
    b = person({"L1": 2}, sex="Female")
    result = compute_compatibility(a, b, RECESSIVE)
    assert result["complementarity"] is None
    assert result["score"] == pytest.approx(1.0)


def test_scores_stay_within_zero_and_one():
    a = person({"L1": 2}, {"t": 1.0}, sex="Male")
    b = person({"L1": 2}, {"t": 0.0}, sex="Female")
    result = compute_compatibility(a, b, RECESSIVE)
    assert 0.0 <= result["score"] <= 1.0


# --- loading ----------------------------------------------------------------------------------

def test_the_bundled_demo_generation_loads_and_is_all_generation_zero():
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    assert len(genomes) == 6
    assert {g["sex"] for g in genomes.values()} == {"Male", "Female"}
    assert all(g["generation"] == 0 for g in genomes.values())


def test_a_generation_zero_name_beginning_with_g_is_still_loaded(tmp_path):
    """GENOMEBOOK's own loader decides a file's generation from its name first — gen 0 is "every
    file that does not start with g" — so galileo-g0.genome.json was dropped whenever another
    file matched. Here the file's own `generation` field decides."""
    for name, pid in (("darwin-g0", "darwin-g0"), ("galileo-g0", "galileo-g0")):
        genome = person({"L1": 1}, pid=pid)
        genome["generation"] = 0
        (tmp_path / f"{name}.genome.json").write_text(json.dumps(genome))
    assert set(load_genomes(generation=0, genome_dir=tmp_path)) == {"darwin-g0", "galileo-g0"}


def test_a_missing_genome_directory_is_a_message_not_a_traceback(tmp_path):
    with pytest.raises(GenomeMatchError) as excinfo:
        load_genomes(generation=0, genome_dir=tmp_path / "nowhere")
    assert "--demo" in str(excinfo.value)


def test_an_empty_generation_says_which_generations_exist(tmp_path):
    genome = person({"L1": 1}, pid="a")
    (tmp_path / "a.genome.json").write_text(json.dumps(genome))
    with pytest.raises(GenomeMatchError) as excinfo:
        load_genomes(generation=3, genome_dir=tmp_path)
    assert "generation 3" in str(excinfo.value)


def test_a_duplicate_id_is_refused(tmp_path):
    for name in ("one", "two"):
        (tmp_path / f"{name}.genome.json").write_text(json.dumps(person({"L1": 1}, pid="same")))
    with pytest.raises(GenomeMatchError):
        load_genomes(generation=0, genome_dir=tmp_path)


def test_a_missing_disease_registry_is_a_message(tmp_path):
    with pytest.raises(GenomeMatchError) as excinfo:
        load_disease_registry(tmp_path / "nothing.json")
    assert "--disease-registry" in str(excinfo.value)


# --- pairing and selection --------------------------------------------------------------------

def test_only_male_female_pairings_are_scored():
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    pairings = match_generation(genomes, REGISTRY)
    assert len(pairings) == 3 * 3
    assert all(genomes[p["male"]]["sex"] == "Male" for p in pairings)
    assert all(genomes[p["female"]]["sex"] == "Female" for p in pairings)


def test_pairings_are_ranked_highest_first():
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    scores = [p["score"] for p in match_generation(genomes, REGISTRY)]
    assert scores == sorted(scores, reverse=True)


def test_each_character_is_selected_at_most_once():
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    selected = select_mating_pairs(match_generation(genomes, REGISTRY))
    assert len({p["male"] for p in selected}) == len(selected)
    assert len({p["female"] for p in selected}) == len(selected)
    assert len(selected) == 3  # three of each sex


def test_the_demo_carrier_pair_is_flagged_at_twenty_five_per_cent():
    """sim-001 and sim-004 are both ref/alt at DIS_CF1, so a quarter of their offspring would be
    affected: the figure a genetic counsellor quotes for two carriers of a recessive condition."""
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    pairings = {(p["male"], p["female"]): p for p in match_generation(genomes, REGISTRY)}
    pair = pairings[("sim-001-g0", "sim-004-g0")]
    flagged = {d["disease"]: d["affected_offspring_probability"] for d in pair["flagged_diseases"]}
    assert flagged == {"SIM-CF (simulated recessive)": 0.25}


def test_an_affected_parent_crossed_with_a_carrier_is_fifty_per_cent():
    """sim-002 is alt/alt at DIS_PKU1 and sim-005 is ref/alt, so half their offspring are
    affected. The first version reported this pairing, too, as "25% affected"."""
    genomes = load_genomes(generation=0, genome_dir=DEMO_GENOMES_DIR)
    pairings = {(p["male"], p["female"]): p for p in match_generation(genomes, REGISTRY)}
    pair = pairings[("sim-002-g0", "sim-005-g0")]
    flagged = {d["disease"]: d["affected_offspring_probability"] for d in pair["flagged_diseases"]}
    assert flagged == {"SIM-PKU (simulated recessive)": 0.5}


# --- outputs ----------------------------------------------------------------------------------

def test_demo_writes_a_report_result_json_and_bundle(tmp_path):
    out = tmp_path / "match"
    result = run_match(generation=0, demo=True, output_dir=out)
    report = (out / "report.md").read_text()
    assert "simulation" in report.lower()
    assert "25% of offspring" in report
    assert "not the highest-scoring set" in report
    assert "not a medical device" in report

    payload = json.loads((out / "result.json").read_text())
    summary = payload["summary"] if "summary" in payload else payload
    assert summary["n_pairings"] == 9 and summary["simulation"] is True
    assert result["selected_pairs"]

    commands = (out / "reproducibility" / "commands.sh").read_text()
    assert "--demo" in commands and str(out) not in commands
    assert (out / "reproducibility" / "checksums.sha256").exists()


def test_the_report_names_the_condition_it_could_not_score(tmp_path):
    out = tmp_path / "match"
    run_match(generation=0, demo=True, output_dir=out)
    assert "SIM-XL" in (out / "report.md").read_text()


def test_stdout_warns_that_this_is_a_simulation():
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "genome_match.py"), "--demo"],
        capture_output=True, text=True, check=True,
    )
    assert "simulation" in proc.stdout.lower()
    assert "real couple" in proc.stdout
    assert "not a medical device" in proc.stdout


def test_demo_and_a_genome_directory_together_are_refused(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "genome_match.py"), "--demo",
         "--genomes-dir", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0 and "--demo and --genomes-dir" in proc.stderr


def test_a_missing_genome_directory_exits_with_a_message_not_a_traceback(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "genome_match.py"),
         "--genomes-dir", str(tmp_path / "nowhere")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert "Traceback" not in proc.stderr and "Error:" in proc.stderr


@settings(deadline=None, max_examples=25)
@given(
    doses=st.lists(st.tuples(st.integers(0, 2), st.integers(0, 2)), min_size=1, max_size=6),
)
def test_every_pairing_score_is_a_number_between_zero_and_one(doses):
    a = person({f"L{i}": pair[0] for i, pair in enumerate(doses)}, {"t": 0.5}, sex="Male", pid="m")
    b = person({f"L{i}": pair[1] for i, pair in enumerate(doses)}, {"t": 0.5}, sex="Female", pid="f")
    result = compute_compatibility(a, b, REGISTRY)
    assert 0.0 <= result["score"] <= 1.0
    assert 0.0 <= result["disease_risk"] <= 1.0
