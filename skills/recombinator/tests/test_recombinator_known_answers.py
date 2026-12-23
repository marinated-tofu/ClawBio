"""Answers from outside this code: Mendelian segregation, the registries' own fields, hand sums.

Mendel's ratios fix what these tests expect. Two heterozygous carriers of an autosomal recessive
condition have affected children a quarter of the time, and over many children the genotype counts
go 1 : 2 : 1 (Mendel 1866; the 25/50/25 split per pregnancy is stated in MedlinePlus's
"Autosomal recessive" article, medlineplus.gov/ency/article/002052.htm). A homozygous parent
transmits its allele to every child, and sex is a coin flip.

The parents in `reference/demo_parents` are invented characters and the conditions in
`reference/disease_registry.json` are invented too, with the "SIM-" prefix to keep them from being
read as the real conditions whose shape they borrow.
"""
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from recombinator import (  # noqa: E402
    DEMO_DISEASE_REGISTRY,
    DEMO_PARENTS_DIR,
    DEMO_TRAIT_REGISTRY,
    MAX_OFFSPRING,
    RecombinatorError,
    breed_pair,
    evaluate_clinical,
    health_score,
    infer_traits,
    inherit_allele,
    load_genome,
    load_registries,
    recombine,
    run_breed,
)

TRAITS, DISEASES = load_registries(DEMO_TRAIT_REGISTRY, DEMO_DISEASE_REGISTRY)
FATHER = load_genome("sim-pa-g0", DEMO_PARENTS_DIR)
MOTHER = load_genome("sim-ma-g0", DEMO_PARENTS_DIR)


def locus(ref: str, alt: str, dose: int) -> dict:
    return {"ref": ref, "alt": alt, "chromosome": "1", "position": 1,
            "dominance": "additive", "effect_size": 1.0,
            "alleles": {0: [ref, ref], 1: [ref, alt], 2: [alt, alt]}[dose]}


# --- segregation ------------------------------------------------------------------------------

def test_an_allele_comes_from_one_of_the_parent_copies():
    rng = random.Random(0)
    drawn = {inherit_allele(locus("A", "T", 1), rng) for _ in range(50)}
    assert drawn == {"A", "T"}
    assert {inherit_allele(locus("A", "T", 2), rng) for _ in range(10)} == {"T"}


def test_a_non_diploid_parent_genotype_is_refused():
    with pytest.raises(RecombinatorError):
        inherit_allele({"ref": "A", "alt": "T", "alleles": ["A"]}, random.Random(0))


def test_two_carriers_give_a_quarter_affected_children():
    """The 1 : 2 : 1 ratio. Both demo parents are ref/alt at DIS_R1, which is fully penetrant in
    the bundled registry, so the affected share over many children must be near 1/4."""
    children = breed_pair(FATHER, MOTHER, generation=1, num_offspring=MAX_OFFSPRING,
                          trait_reg=TRAITS, disease_reg=DISEASES, rng=random.Random(11))
    doses = Counter(child["loci"]["DIS_R1"]["alleles"].count("T") for child in children)
    affected = sum(1 for child in children
                   if any(c["name"].startswith("SIM-R1") for c in child["clinical_history"]))
    assert doses[2] / MAX_OFFSPRING == pytest.approx(0.25, abs=0.12)
    assert doses[1] / MAX_OFFSPRING == pytest.approx(0.50, abs=0.14)
    assert affected == doses[2]  # fully penetrant, so every alt/alt child manifests


def test_a_homozygous_parent_transmits_its_allele_to_every_child():
    """Sim Pa is alt/alt at LOC_F1, so no child can be ref/ref there."""
    children = breed_pair(FATHER, MOTHER, generation=1, num_offspring=40,
                          trait_reg=TRAITS, disease_reg=DISEASES, rng=random.Random(3))
    assert all("G" in child["loci"]["LOC_F1"]["alleles"] for child in children)


def test_sex_is_a_coin_flip():
    children = breed_pair(FATHER, MOTHER, generation=1, num_offspring=120,
                          trait_reg=TRAITS, disease_reg=DISEASES, rng=random.Random(5))
    males = sum(1 for child in children if child["sex"] == "Male")
    assert 0.3 < males / 120 < 0.7
    assert all(child["sex_chromosomes"] == ("XY" if child["sex"] == "Male" else "XX")
               for child in children)


def test_the_same_seed_gives_the_same_brood():
    """Without a seed nothing in the reproducibility bundle could be reproduced at all."""
    first = breed_pair(FATHER, MOTHER, 1, 5, TRAITS, DISEASES, random.Random(42))
    second = breed_pair(FATHER, MOTHER, 1, 5, TRAITS, DISEASES, random.Random(42))
    assert [c["loci"] for c in first] == [c["loci"] for c in second]
    assert [c["sex"] for c in first] == [c["sex"] for c in second]


def test_parents_in_the_wrong_order_get_a_message_not_an_assertion_error():
    with pytest.raises(RecombinatorError) as excinfo:
        recombine(MOTHER, FATHER, 1, 1, TRAITS, DISEASES, random.Random(0))
    assert "other way round" in str(excinfo.value)


def test_parents_with_no_shared_locus_are_refused():
    father = {"id": "a", "sex": "Male", "loci": {"L1": locus("A", "T", 1)}}
    mother = {"id": "b", "sex": "Female", "loci": {"L2": locus("A", "T", 1)}}
    with pytest.raises(RecombinatorError) as excinfo:
        recombine(father, mother, 1, 1, TRAITS, DISEASES, random.Random(0))
    assert "share no locus" in str(excinfo.value)


def test_a_locus_only_one_parent_carries_is_recorded_not_silently_dropped():
    father = {"id": "a", "sex": "Male", "loci": {"L1": locus("A", "T", 1), "L9": locus("A", "T", 2)}}
    mother = {"id": "b", "sex": "Female", "loci": {"L1": locus("A", "T", 1)}}
    child = recombine(father, mother, 1, 1, TRAITS, {"diseases": {}}, random.Random(0))
    assert child["loci_in_one_parent_only"] == ["L9"]
    assert "L9" not in child["loci"]


# --- clinical evaluation ----------------------------------------------------------------------

RECESSIVE = {"diseases": {"SIM-R": {"inheritance": "autosomal_recessive",
                                    "required_genotype": {"L1": "alt/alt"},
                                    "penetrance": 1.0, "fitness_cost": -0.4,
                                    "severity": "severe"}}}


def test_a_homozygous_offspring_manifests_a_fully_penetrant_condition():
    result = evaluate_clinical({"L1": locus("A", "T", 2)}, RECESSIVE, 1, random.Random(0))
    assert [c["name"] for c in result["manifested"]] == ["SIM-R"]
    assert result["unmanifested"] == []


def test_a_carrier_offspring_manifests_nothing_recessive():
    result = evaluate_clinical({"L1": locus("A", "T", 1)}, RECESSIVE, 1, random.Random(0))
    assert result["manifested"] == [] and result["unmanifested"] == []


def test_a_genotype_that_fails_its_penetrance_roll_is_still_reported():
    """The Genomebook engine dropped it, so a child homozygous for a disease allele came back with
    "Conditions: 0" and nothing to say the genotype was there."""
    registry = {"diseases": {"SIM-R": {"inheritance": "autosomal_recessive",
                                      "required_genotype": {"L1": "alt/alt"},
                                      "penetrance": 0.0, "fitness_cost": -0.4}}}
    result = evaluate_clinical({"L1": locus("A", "T", 2)}, registry, 1, random.Random(0))
    assert result["manifested"] == []
    assert result["unmanifested"][0]["name"] == "SIM-R"
    assert "penetrance" in result["unmanifested"][0]["why"]


def test_an_x_linked_entry_is_reported_as_not_modelled():
    """It used to be evaluated as if it were autosomal and reported as a diagnosis."""
    registry = {"diseases": {"SIM-X": {"inheritance": "x_linked_recessive",
                                      "required_genotype": {"L1": "alt/alt"},
                                      "penetrance": 1.0}}}
    result = evaluate_clinical({"L1": locus("A", "T", 2)}, registry, 1, random.Random(0))
    assert result["manifested"] == []
    assert result["unmodelled"][0]["name"] == "SIM-X"


def test_a_condition_whose_locus_is_absent_is_reported_as_not_modelled():
    result = evaluate_clinical({"L7": locus("A", "T", 2)}, RECESSIVE, 1, random.Random(0))
    assert result["manifested"] == [] and result["unmodelled"][0]["name"] == "SIM-R"


# --- health score -----------------------------------------------------------------------------

@pytest.mark.parametrize("costs,expected", [
    ([], 1.0),
    ([-0.4], 0.6),
    ([0.4], 0.6),          # a registry that writes its costs as positive numbers
    ([-0.4, -0.2], 0.4),
    ([-0.9, -0.9], 0.0),   # floored, never negative
])
def test_health_score_treats_a_fitness_cost_as_a_penalty_whichever_sign_it_carries(costs, expected):
    """`1.0 + Σ cost`, as the engine had it, gave a severely affected offspring a perfect 1.0
    whenever the registry wrote its costs as positive numbers."""
    assert health_score([{"fitness_cost": c} for c in costs]) == pytest.approx(expected)


def test_the_demo_registrys_costs_are_negative_so_both_conventions_are_exercised():
    costs = [d.get("fitness_cost") for d in DISEASES["diseases"].values()]
    assert all(c <= 0 for c in costs if c is not None)


# --- trait inference --------------------------------------------------------------------------

def test_trait_inference_follows_the_registrys_dominance_model():
    """sim_focus: LOC_F1 additive with effect 1.0, LOC_F2 dominant with effect 0.5. An offspring
    alt/alt at LOC_F1 and ref/alt at LOC_F2 scores (1.0x1.0 + 1.0x0.5) / 1.5 = 1.0."""
    loci = {"LOC_F1": locus("A", "G", 2), "LOC_F2": locus("C", "T", 1)}
    assert infer_traits(loci, TRAITS)["sim_focus"] == pytest.approx(1.0)
    loci = {"LOC_F1": locus("A", "G", 1), "LOC_F2": locus("C", "T", 0)}
    assert infer_traits(loci, TRAITS)["sim_focus"] == pytest.approx((0.5 * 1.0) / 1.5, abs=1e-4)


def test_a_recessive_trait_locus_needs_both_copies():
    assert infer_traits({"LOC_V1": locus("G", "A", 1)}, TRAITS)["sim_vigour"] == 0.0
    assert infer_traits({"LOC_V1": locus("G", "A", 2)}, TRAITS)["sim_vigour"] == 1.0


def test_a_trait_with_no_genotyped_locus_is_none_not_a_middling_score():
    """It used to come back as 0.5, which reads as a measured, average trait."""
    assert infer_traits({}, TRAITS) == {"sim_focus": None, "sim_vigour": None}


# --- loading and the CLI ----------------------------------------------------------------------

def test_a_missing_parent_id_lists_the_ids_that_exist():
    with pytest.raises(RecombinatorError) as excinfo:
        load_genome("nobody-g0", DEMO_PARENTS_DIR)
    assert "sim-pa-g0" in str(excinfo.value)


def test_a_missing_registry_names_the_flag(tmp_path):
    with pytest.raises(RecombinatorError) as excinfo:
        load_registries(tmp_path / "none.json", DEMO_DISEASE_REGISTRY)
    assert "--trait-registry" in str(excinfo.value)


@pytest.mark.parametrize("count", [0, -3, MAX_OFFSPRING + 1])
def test_an_impossible_offspring_count_is_refused(count):
    with pytest.raises(RecombinatorError):
        breed_pair(FATHER, MOTHER, 1, count, TRAITS, DISEASES, random.Random(0))


def test_demo_writes_offspring_report_result_and_bundle(tmp_path):
    out = tmp_path / "brood"
    result = run_breed("sim-pa-g0", "sim-ma-g0", num_offspring=3, generation=1,
                       output_dir=out, seed=7, demo=True)
    assert result["seed"] == 7
    genomes = sorted((out / "genomes").glob("*.genome.json"))
    assert len(genomes) == 3
    first = json.loads(genomes[0].read_text())
    assert first["simulated"] is True and first["parents"] == ["sim-pa-g0", "sim-ma-g0"]

    report = (out / "report.md").read_text()
    assert "--seed 7" in report and "simulation" in report.lower()
    assert "not a medical device" in report
    assert "no linkage and no crossover" in report

    payload = json.loads((out / "result.json").read_text())
    summary = payload["summary"] if "summary" in payload else payload
    assert summary["seed"] == 7 and summary["n_offspring"] == 3 and summary["simulation"] is True

    commands = (out / "reproducibility" / "commands.sh").read_text()
    assert "--seed" in commands and "7" in commands and str(out) not in commands
    # The demo bundle used to carry --demo together with --father/--mother, which main() refuses,
    # so the bundle could not be replayed at all.
    assert "--father" not in commands and "--mother" not in commands


def test_the_demo_bundle_replays(tmp_path):
    """A reproducibility bundle that cannot be run is not reproducibility."""
    import os
    import subprocess

    out = tmp_path / "brood"
    run_breed("sim-pa-g0", "sim-ma-g0", num_offspring=2, generation=4, output_dir=out,
              seed=11, demo=True)
    script = out / "reproducibility" / "commands.sh"
    env = dict(os.environ, PYTHON=sys.executable)
    replay = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=env)
    assert replay.returncode == 0, replay.stderr
    original = sorted(p.name for p in (out / "genomes").glob("*.genome.json"))
    repeated = sorted(p.name for p in (out / "replay" / "genomes").glob("*.genome.json"))
    assert repeated == original, (original, repeated)
    # --offspring and --generation used to be dropped on the demo path, so the replay produced
    # three generation-1 children whatever the original run asked for.
    assert len(repeated) == 2
    child = json.loads(next((out / "replay" / "genomes").glob("*.genome.json")).read_text())
    assert child["generation"] == 4


def test_the_output_goes_to_the_given_folder_not_into_the_repo(tmp_path):
    """The engine wrote every offspring into GENOMEBOOK/DATA/GENOMES, inside the checkout."""
    out = tmp_path / "brood"
    before = sorted(SKILL_DIR.rglob("*.genome.json"))
    run_breed("sim-pa-g0", "sim-ma-g0", num_offspring=2, generation=1, output_dir=out,
              seed=1, demo=True)
    assert sorted(SKILL_DIR.rglob("*.genome.json")) == before
    assert len(list((out / "genomes").glob("*.genome.json"))) == 2


def test_the_same_seed_reproduces_the_run_through_the_cli(tmp_path):
    runs = []
    for i in range(2):
        out = tmp_path / f"run{i}"
        subprocess.run(
            [sys.executable, str(SKILL_DIR / "recombinator.py"), "--demo", "--seed", "99",
             "--offspring", "4", "--output", str(out)],
            check=True, capture_output=True, text=True,
        )
        runs.append(sorted(p.read_text() for p in (out / "genomes").glob("*.genome.json")))
    assert runs[0] == runs[1]


def test_stdout_says_it_is_a_simulation():
    proc = subprocess.run([sys.executable, str(SKILL_DIR / "recombinator.py"), "--demo"],
                          check=True, capture_output=True, text=True)
    assert "simulation" in proc.stdout.lower()
    assert "real pregnancy" in proc.stdout
    assert "not a medical device" in proc.stdout


def test_demo_with_parents_is_refused():
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "recombinator.py"), "--demo",
         "--father", "x", "--mother", "y"],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0 and "--demo breeds the bundled" in proc.stderr


def test_a_missing_genome_directory_exits_with_a_message_not_a_traceback(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "recombinator.py"), "--father", "a", "--mother", "b",
         "--genomes-dir", str(tmp_path), "--trait-registry", str(DEMO_TRAIT_REGISTRY),
         "--disease-registry", str(DEMO_DISEASE_REGISTRY)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert "Traceback" not in proc.stderr and "Error:" in proc.stderr


@settings(deadline=None, max_examples=20)
@given(seed=st.integers(min_value=0, max_value=10_000), count=st.integers(min_value=1, max_value=6))
def test_every_offspring_is_diploid_with_a_health_score_in_range(seed, count):
    for child in breed_pair(FATHER, MOTHER, 1, count, TRAITS, DISEASES, random.Random(seed)):
        assert all(len(l["alleles"]) == 2 for l in child["loci"].values())
        assert 0.0 <= child["health_score"] <= 1.0
        assert set(child["loci"]) == set(FATHER["loci"]) & set(MOTHER["loci"])
