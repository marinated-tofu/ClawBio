#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ClawBio Recombinator — offspring genomes for the Genomebook simulation.

Genomebook is a simulation. Both parents are invented characters in `.genome.json` files, the loci
and conditions are invented, and an "offspring" is a new JSON file. Nothing here is a prediction
about a real pregnancy, a real embryo or a real person's health.

Each locus is segregated independently: one allele is drawn from each parent, per Mendel. There is
no linkage and no crossover between loci, whatever the skill's name suggests, because the invented
loci have no shared haplotype to break.

Usage:
    python skills/recombinator/recombinator.py --demo
    python skills/recombinator/recombinator.py --father sim-pa-g0 --mother sim-ma-g0 \
        --genomes-dir GENOMEBOOK/DATA/GENOMES --offspring 3 --seed 7 --output ./brood
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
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
)

SKILL_DIR = Path(__file__).resolve().parent
REFERENCE_DIR = SKILL_DIR / "reference"
DEMO_PARENTS_DIR = REFERENCE_DIR / "demo_parents"
DEMO_TRAIT_REGISTRY = REFERENCE_DIR / "trait_registry.json"
DEMO_DISEASE_REGISTRY = REFERENCE_DIR / "disease_registry.json"
GENOMEBOOK_DATA = _PROJECT_ROOT / "GENOMEBOOK" / "DATA"
GENOMEBOOK_GENOMES_DIR = GENOMEBOOK_DATA / "GENOMES"
GENOMEBOOK_TRAIT_REGISTRY = GENOMEBOOK_DATA / "trait_registry.json"
GENOMEBOOK_DISEASE_REGISTRY = GENOMEBOOK_DATA / "disease_registry.json"

VERSION = "0.2.1"
MAX_OFFSPRING = 200

DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

SIMULATION_NOTICE = (
    "Genomebook is a simulation. The parents are invented characters, the loci and conditions are "
    "invented, and an offspring is a JSON file. None of this predicts a real pregnancy, a real "
    "embryo or anyone's health, and the health score is a game number, not a prognosis."
)

# Modelled inheritance modes. Anything else in the registry is listed as unmodelled rather than
# evaluated as though it were autosomal, which is what the Genomebook engine did: an X-linked
# condition was checked as a plain genotype and then reported as a diagnosis.
MODELLED_INHERITANCE = ("autosomal_recessive", "autosomal_dominant", "autosomal", "unspecified")

MUTATION_CONFIG = {
    "rate_per_allele_per_locus": 0.001,
    "hotspot_categories": ["cognitive", "immune", "metabolic"],
    "hotspot_multiplier": 3.0,
}


class RecombinatorError(RuntimeError):
    """A problem with the inputs that the user can act on."""


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #


def load_genome(genome_id: str, genomes_dir: Path) -> dict:
    """Load one `<id>.genome.json` from a directory."""
    path = Path(genomes_dir) / f"{genome_id}.genome.json"
    if not path.exists():
        available = sorted(p.name[: -len(".genome.json")] for p in Path(genomes_dir).glob("*.genome.json")) \
            if Path(genomes_dir).is_dir() else []
        hint = f" Available ids: {', '.join(available)}." if available else \
            f" There is no genome directory at {genomes_dir}; pass --genomes-dir, or --demo."
        raise RecombinatorError(f"No genome `{genome_id}` in {genomes_dir}.{hint}")
    genome = json.loads(path.read_text())
    for field in ("id", "sex", "loci"):
        if field not in genome:
            raise RecombinatorError(f"{path.name} has no `{field}` field.")
    return genome


def load_registries(trait_path: Path | None = None, disease_path: Path | None = None) -> tuple:
    """Load the trait and disease registries, with a message rather than a traceback."""
    trait_path = Path(trait_path) if trait_path else GENOMEBOOK_TRAIT_REGISTRY
    disease_path = Path(disease_path) if disease_path else GENOMEBOOK_DISEASE_REGISTRY
    for path, flag in ((trait_path, "--trait-registry"), (disease_path, "--disease-registry")):
        if not path.exists():
            raise RecombinatorError(
                f"No registry at {path}. Pass {flag}, or --demo to use the bundled synthetic ones."
            )
    traits = json.loads(trait_path.read_text())
    diseases = json.loads(disease_path.read_text())
    if "traits" not in traits:
        raise RecombinatorError(f"{trait_path.name} has no `traits` object.")
    if "diseases" not in diseases:
        raise RecombinatorError(f"{disease_path.name} has no `diseases` object.")
    return traits, diseases


def _locus_effect(locus_def: dict) -> float:
    """The locus's weight in its trait. Registries spell this `effect` or `effect_size`."""
    for key in ("effect", "effect_size", "weight"):
        if key in locus_def:
            return float(locus_def[key])
    return 1.0


# --------------------------------------------------------------------------- #
# Meiosis
# --------------------------------------------------------------------------- #


def inherit_allele(parent_locus: dict, rng: random.Random) -> str:
    """One allele out of a diploid parent genotype, each with probability 1/2."""
    alleles = parent_locus.get("alleles")
    if not isinstance(alleles, list) or len(alleles) != 2:
        raise RecombinatorError(
            f"A parent genotype is not diploid: {alleles!r}. Every locus needs two alleles."
        )
    return rng.choice(alleles)


def mutate_allele(allele: str, locus_id: str, locus_def: dict, category: str,
                  rng: random.Random, config: dict = MUTATION_CONFIG) -> tuple:
    """Possibly flip one transmitted allele. Returns (allele, mutation record or None).

    The record says which locus, which way and from which parent. It carries no "disease_risk" or
    "protective" label: the Genomebook engine rolled such a label independently of the allele and
    of the disease registry, so a mutation labelled "disease_risk" changed no risk at all and a
    "protective" one protected against nothing. Risk here comes from the genotype, as it should.
    """
    rate = config["rate_per_allele_per_locus"]
    if category in config["hotspot_categories"]:
        rate *= config["hotspot_multiplier"]
    if rng.random() > rate:
        return allele, None
    ref, alt = locus_def.get("ref"), locus_def.get("alt")
    if ref is None or alt is None:
        return allele, None
    new_allele = alt if allele == ref else ref
    return new_allele, {
        "locus": locus_id,
        "from": allele,
        "to": new_allele,
        "category": category,
        "rate_used": round(rate, 6),
    }


def infer_traits(loci: dict, trait_registry: dict) -> dict:
    """Map an offspring genotype back to trait scores, weighted by each locus's effect.

    A trait none of whose loci the offspring carries gets None, not 0.5: the Genomebook engine
    returned 0.5 for it, so a trait that was never genotyped looked like an average measurement.
    """
    scores: dict[str, Optional[float]] = {}
    for trait, definition in trait_registry["traits"].items():
        total = weight_sum = 0.0
        for locus_def in definition.get("loci", []):
            locus_id = locus_def.get("id")
            if locus_id not in loci:
                continue
            alt_count = loci[locus_id]["alleles"].count(locus_def.get("alt"))
            dominance = locus_def.get("dominance", "additive")
            if dominance == "dominant":
                locus_score = 1.0 if alt_count >= 1 else 0.0
            elif dominance == "recessive":
                locus_score = 1.0 if alt_count == 2 else 0.0
            else:
                locus_score = alt_count * 0.5
            effect = _locus_effect(locus_def)
            total += locus_score * effect
            weight_sum += effect
        scores[trait] = round(total / weight_sum, 4) if weight_sum > 0 else None
    return scores


def evaluate_clinical(loci: dict, disease_registry: dict, generation: int,
                      rng: random.Random) -> dict:
    """Check the offspring genotype against the registry.

    Returns the conditions that manifested, those whose genotype is present but which did not
    manifest (penetrance or onset), and the registry entries this skill does not model. The
    Genomebook engine returned only the first list, so a child homozygous for a disease allele that
    failed its penetrance roll was reported as having no condition at all — the genotype vanished.
    """
    manifested, unmanifested, unmodelled = [], [], []

    for name, definition in disease_registry.get("diseases", {}).items():
        inheritance = definition.get("inheritance", "unspecified")
        if inheritance not in MODELLED_INHERITANCE:
            unmodelled.append({"name": name, "inheritance": inheritance,
                               "why": "this skill models autosomal inheritance only"})
            continue
        required = definition.get("required_genotype", {}) or {}
        missing = [locus_id for locus_id in required if locus_id not in loci]
        if missing:
            unmodelled.append({"name": name, "inheritance": inheritance,
                               "why": f"the offspring is not genotyped at {', '.join(sorted(missing))}"})
            continue

        genotype_met = True
        for locus_id, required_genotype in required.items():
            alt_count = loci[locus_id]["alleles"].count(loci[locus_id].get("alt"))
            if required_genotype == "alt/alt" and alt_count != 2:
                genotype_met = False
            elif required_genotype in ("alt/?", "ref/alt") and alt_count < 1:
                genotype_met = False
            elif required_genotype == "ref/ref" and alt_count != 0:
                genotype_met = False
            if not genotype_met:
                break
        if not genotype_met:
            continue

        penetrance = float(definition.get("penetrance", 1.0))
        onset = float(definition.get("onset_probability_per_gen", 1.0))
        record = {
            "name": name,
            "onset_generation": generation,
            "severity": definition.get("severity", "unknown"),
            "inheritance": inheritance,
            "penetrance": penetrance,
            "fitness_cost": definition.get("fitness_cost", 0),
            "longevity_modifier": definition.get("longevity_modifier", 0),
        }
        if rng.random() > penetrance:
            unmanifested.append({**record, "why": f"genotype present; penetrance {penetrance}"})
            continue
        if rng.random() > onset:
            unmanifested.append({**record, "why": f"genotype present; onset probability {onset}"})
            continue
        manifested.append(record)

    return {"manifested": manifested, "unmanifested": unmanifested, "unmodelled": unmodelled}


def health_score(conditions: list) -> float:
    """1.0 minus the size of each manifested condition's fitness cost, floored at 0.

    The Genomebook engine computed `1.0 + Σ fitness_cost` and clamped to [0, 1]. A registry that
    writes its costs as positive numbers — the natural reading of the word "cost" — therefore gave
    a severely affected offspring a perfect health score of 1.0. The magnitude is used here, so
    either sign convention is a penalty.
    """
    return round(max(0.0, min(1.0, 1.0 - sum(abs(float(c.get("fitness_cost", 0) or 0))
                                             for c in conditions))), 4)


def recombine(father: dict, mother: dict, generation: int, offspring_index: int,
              trait_registry: dict, disease_registry: dict, rng: random.Random) -> dict:
    """One offspring from two parents: independent assortment, mutation, evaluation."""
    if father.get("sex") != "Male" or mother.get("sex") != "Female":
        raise RecombinatorError(
            f"The father genome must be Male and the mother Female; got "
            f"{father.get('sex')!r} and {mother.get('sex')!r}. Pass them the other way round if "
            "they were swapped."
        )

    sex = rng.choice(["Male", "Female"])
    digest = hashlib.md5(
        f"{father['id']}:{mother['id']}:{generation}:{offspring_index}".encode()
    ).hexdigest()[:6]

    locus_category, locus_defs = {}, {}
    for definition in trait_registry["traits"].values():
        for locus_def in definition.get("loci", []):
            locus_category[locus_def["id"]] = definition.get("category", "unknown")
            locus_defs[locus_def["id"]] = locus_def

    shared = sorted(set(father["loci"]) & set(mother["loci"]))
    if not shared:
        raise RecombinatorError(
            f"{father['id']} and {mother['id']} share no locus, so no offspring can be built."
        )
    only_one_parent = sorted(set(father["loci"]) ^ set(mother["loci"]))

    offspring_loci: dict[str, dict] = {}
    mutations = []
    for locus_id in shared:
        father_locus, mother_locus = father["loci"][locus_id], mother["loci"][locus_id]
        category = locus_category.get(locus_id, "unknown")
        definition = locus_defs.get(locus_id, father_locus)

        from_father = inherit_allele(father_locus, rng)
        from_mother = inherit_allele(mother_locus, rng)
        from_father, mutation_f = mutate_allele(from_father, locus_id, definition, category, rng)
        if mutation_f:
            mutations.append({**mutation_f, "parent": "father"})
        from_mother, mutation_m = mutate_allele(from_mother, locus_id, definition, category, rng)
        if mutation_m:
            mutations.append({**mutation_m, "parent": "mother"})

        offspring_loci[locus_id] = {
            "chromosome": father_locus.get("chromosome"),
            "position": father_locus.get("position"),
            "ref": father_locus.get("ref"),
            "alt": father_locus.get("alt"),
            "dominance": father_locus.get("dominance", definition.get("dominance", "additive")),
            "effect_size": father_locus.get("effect_size", _locus_effect(definition)),
            "alleles": [from_father, from_mother],
        }

    traits = infer_traits(offspring_loci, trait_registry)
    clinical = evaluate_clinical(offspring_loci, disease_registry, generation, rng)

    ancestry_a, ancestry_b = father.get("ancestry", "Unknown"), mother.get("ancestry", "Unknown")
    domain_a, domain_b = father.get("domain", ""), mother.get("domain", "")

    return {
        "id": f"g{generation}-{offspring_index:03d}-{digest}",
        "name": f"G{generation}-{offspring_index:03d} ({father.get('name', father['id'])} x "
                f"{mother.get('name', mother['id'])})",
        "sex": sex,
        "sex_chromosomes": "XY" if sex == "Male" else "XX",
        "ancestry": ancestry_a if ancestry_a == ancestry_b else f"{ancestry_a} / {ancestry_b}",
        "domain": domain_a if domain_a == domain_b else f"{domain_a} + {domain_b}".strip(" +"),
        "era": f"Generation {generation}",
        "generation": generation,
        "parents": [father["id"], mother["id"]],
        "simulated": True,
        "loci": offspring_loci,
        "loci_in_one_parent_only": only_one_parent,
        "trait_scores": traits,
        "mutations": mutations,
        "clinical_history": clinical["manifested"],
        "genotype_present_not_manifested": clinical["unmanifested"],
        "conditions_not_modelled": clinical["unmodelled"],
        "health_score": health_score(clinical["manifested"]),
    }


def breed_pair(father: dict, mother: dict, generation: int, num_offspring: int,
               trait_reg: dict, disease_reg: dict, rng: random.Random | None = None) -> list:
    """Several offspring from one pair, all drawn from the same random stream."""
    if num_offspring < 1:
        raise RecombinatorError("--offspring must be 1 or more.")
    if num_offspring > MAX_OFFSPRING:
        raise RecombinatorError(f"--offspring is capped at {MAX_OFFSPRING}.")
    rng = rng or random.Random()
    return [recombine(father, mother, generation, i + 1, trait_reg, disease_reg, rng)
            for i in range(num_offspring)]


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #


def format_offspring(child: dict) -> str:
    lines = ["=" * 60,
             f"ID:     {child['id']}",
             f"Name:   {child['name']}",
             f"Sex:    {child['sex']} ({child['sex_chromosomes']})",
             f"Health: {child['health_score']} (game score: 1 minus the fitness cost of the "
             f"conditions that manifested)",
             f"Mutations: {len(child['mutations'])}"]
    for mutation in child["mutations"]:
        lines.append(f"  - {mutation['locus']}: {mutation['from']}->{mutation['to']} "
                     f"(from {mutation['parent']}, {mutation['category']} locus)")
    lines.append(f"Conditions manifested: {len(child['clinical_history'])}")
    for condition in child["clinical_history"]:
        lines.append(f"  - {condition['name']} ({condition['severity']}, penetrance "
                     f"{condition['penetrance']}, fitness {condition['fitness_cost']})")
    if child["genotype_present_not_manifested"]:
        lines.append("Genotype present but not manifested:")
        for condition in child["genotype_present_not_manifested"]:
            lines.append(f"  - {condition['name']}: {condition['why']}")
    if child["conditions_not_modelled"]:
        lines.append("Registry entries not modelled:")
        for condition in child["conditions_not_modelled"]:
            lines.append(f"  - {condition['name']}: {condition['why']}")
    scored = {t: s for t, s in child["trait_scores"].items() if s is not None}
    if scored:
        lines.append("Top traits:")
        for trait, score in sorted(scored.items(), key=lambda kv: -kv[1])[:5]:
            lines.append(f"  - {trait}: {score}")
    ungenotyped = [t for t, s in child["trait_scores"].items() if s is None]
    if ungenotyped:
        lines.append(f"Traits with no genotyped locus (not scored): {', '.join(ungenotyped)}")
    return "\n".join(lines)


def write_report(output_dir: Path, children: list, father: dict, mother: dict, generation: int,
                 seed: int) -> Path:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Recombinator Report",
        "",
        f"**Date**: {now}  ",
        f"**Father**: {father.get('name', father['id'])} (`{father['id']}`)  ",
        f"**Mother**: {mother.get('name', mother['id'])} (`{mother['id']}`)  ",
        f"**Offspring**: {len(children)}, generation {generation}  ",
        f"**Random seed**: {seed} — rerunning with `--seed {seed}` reproduces these offspring  ",
        "",
        f"> {SIMULATION_NOTICE}",
        "",
        "## Offspring",
        "",
        "| ID | Sex | Health | Mutations | Conditions manifested | Genotype present, not manifested |",
        "|---|---|---:|---:|---|---|",
    ]
    for child in children:
        manifested = ", ".join(c["name"] for c in child["clinical_history"]) or "—"
        latent = ", ".join(c["name"] for c in child["genotype_present_not_manifested"]) or "—"
        lines.append(f"| `{child['id']}` | {child['sex']} | {child['health_score']} | "
                     f"{len(child['mutations'])} | {manifested} | {latent} |")
    lines.append("")

    for child in children:
        lines += [f"### `{child['id']}`", "", "```", format_offspring(child), "```", ""]

    unmodelled = {(c["name"], c["why"]) for child in children
                  for c in child["conditions_not_modelled"]}
    if unmodelled:
        lines += ["## Registry Entries Not Modelled", ""]
        for name, why in sorted(unmodelled):
            lines.append(f"- **{name}**: {why}")
        lines.append("")

    lines += [
        "## How The Numbers Are Made",
        "",
        "- **Segregation**: one allele is drawn from each parent at every locus both carry, each "
        "with probability 1/2. Loci are independent: there is no linkage and no crossover, because "
        "these invented loci share no haplotype.",
        "- **Mutation**: each transmitted allele flips with probability "
        f"{MUTATION_CONFIG['rate_per_allele_per_locus']}, times "
        f"{MUTATION_CONFIG['hotspot_multiplier']} at a cognitive, immune or metabolic locus. A "
        "mutation record says which allele changed; it carries no claim about the effect.",
        "- **Sex**: a coin flip, independent of the loci.",
        "- **Conditions**: the registry's genotype requirement, then its penetrance and onset "
        "rolls. A genotype that is present but did not manifest is reported too, so it is not "
        "mistaken for a clean genotype.",
        "- **Health score**: 1 minus the fitness cost of the conditions that manifested, floored "
        "at 0. It is a game number over invented conditions, not a prognosis.",
        "",
        f"*{DISCLAIMER}*",
        "",
    ]
    report_path = output_dir / "report.md"
    report_path.write_text("\n".join(lines))
    return report_path


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #


def run_breed(
    father_id: str,
    mother_id: str,
    num_offspring: int = 3,
    generation: int = 1,
    genomes_dir: Path | None = None,
    trait_registry: Path | None = None,
    disease_registry: Path | None = None,
    output_dir: Path | None = None,
    seed: int | None = None,
    demo: bool = False,
) -> dict:
    """Breed one pair and, with an output directory, write the offspring and the bundle."""
    if demo:
        genomes_dir = genomes_dir or DEMO_PARENTS_DIR
        trait_registry = trait_registry or DEMO_TRAIT_REGISTRY
        disease_registry = disease_registry or DEMO_DISEASE_REGISTRY
    resolved_genomes = Path(genomes_dir) if genomes_dir else GENOMEBOOK_GENOMES_DIR
    traits, diseases = load_registries(trait_registry, disease_registry)
    father = load_genome(father_id, resolved_genomes)
    mother = load_genome(mother_id, resolved_genomes)

    if seed is None:
        seed = random.randrange(2 ** 31)
    rng = random.Random(seed)

    print("=" * 70)
    print("RECOMBINATOR" + (" - DEMO MODE (synthetic parents)" if demo else ""))
    print("=" * 70)
    print(f"Father: {father.get('name', father_id)} ({father_id})")
    print(f"Mother: {mother.get('name', mother_id)} ({mother_id})")
    print(f"Offspring: {num_offspring}, generation: {generation}, seed: {seed}")
    print("")
    print(SIMULATION_NOTICE)

    children = breed_pair(father, mother, generation, num_offspring, traits, diseases, rng)
    for child in children:
        print("")
        print(format_offspring(child))

    result = {
        "seed": seed,
        "generation": generation,
        "father": father_id,
        "mother": mother_id,
        "offspring": children,
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        genome_dir = output_dir / "genomes"
        genome_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for child in children:
            path = genome_dir / f"{child['id']}.genome.json"
            path.write_text(json.dumps(child, indent=2) + "\n")
            written.append(path)
        report_path = write_report(output_dir, children, father, mother, generation, seed)
        write_result_json(
            output_dir=output_dir,
            skill="recombinator",
            version=VERSION,
            summary={
                "seed": seed,
                "generation": generation,
                "n_offspring": len(children),
                "n_with_a_condition": sum(1 for c in children if c["clinical_history"]),
                "n_mutations": sum(len(c["mutations"]) for c in children),
                "mean_health_score": round(
                    sum(c["health_score"] for c in children) / len(children), 4),
                "simulation": True,
            },
            data=result,
            input_checksum=sha256_hex(str(resolved_genomes / f"{father_id}.genome.json")),
        )
        # --demo and --father/--mother cannot both appear: main() refuses that combination, so a
        # demo bundle carrying both would fail the moment anyone replayed it.
        repro_args: list = ["--demo"] if demo else ["--father", father_id, "--mother", mother_id]
        repro_args += ["--offspring", str(num_offspring), "--generation", str(generation),
                       "--seed", str(seed)]
        if not demo:
            repro_args += [
                "--genomes-dir", ReproPath(resolved_genomes, anchor="auto"),
                "--trait-registry", ReproPath(Path(trait_registry) if trait_registry
                                              else GENOMEBOOK_TRAIT_REGISTRY, anchor="auto"),
                "--disease-registry", ReproPath(Path(disease_registry) if disease_registry
                                                else GENOMEBOOK_DISEASE_REGISTRY, anchor="auto"),
            ]
        repro_args += ["--output", ReproPath(output_dir / "replay", anchor="output_dir")]
        write_portable_commands_sh(
            output_dir,
            ReproCommand(script_path=Path("skills/recombinator/recombinator.py"),
                         args=repro_args, comment="Replay this brood (same seed, same offspring)"),
            repo_root=_PROJECT_ROOT,
        )
        env_path = write_environment_yml(output_dir, "clawbio-recombinator", [], [])
        write_checksums([report_path, output_dir / "result.json", env_path] + written,
                        output_dir, anchor=output_dir)
        result["output_dir"] = str(output_dir)
        print(f"\n  {len(written)} offspring genomes written to {genome_dir}")
        print(f"  Report at: {report_path}")

    print("")
    print(DISCLAIMER)
    return result


def run_demo(output_dir: Path | None = None, seed: int | None = 1,
             num_offspring: int = 3, generation: int = 1):
    """Breed the two bundled synthetic parents.

    --offspring and --generation are honoured here too; they used to be accepted on the command line
    and then silently replaced with 3 and 1.
    """
    return run_breed("sim-pa-g0", "sim-ma-g0", num_offspring=num_offspring, generation=generation,
                     output_dir=output_dir, seed=seed, demo=True)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Recombinator: produce offspring genomes for the Genomebook simulation. The parents "
            "are invented characters; nothing here describes a real pregnancy or person."
        )
    )
    parser.add_argument("--demo", action="store_true",
                        help="Breed the two bundled synthetic parents (seed 1)")
    parser.add_argument("--father", type=str, help="Father genome id, e.g. sim-pa-g0")
    parser.add_argument("--mother", type=str, help="Mother genome id, e.g. sim-ma-g0")
    parser.add_argument("--offspring", type=int, default=3, help="Number of offspring (default: 3)")
    parser.add_argument("--generation", type=int, default=1, help="Generation number (default: 1)")
    parser.add_argument("--genomes-dir", default=None,
                        help="Directory of *.genome.json parents (default: GENOMEBOOK/DATA/GENOMES)")
    parser.add_argument("--trait-registry", default=None, help="Trait registry JSON")
    parser.add_argument("--disease-registry", default=None, help="Disease registry JSON")
    parser.add_argument("--output", "-o", default=None,
                        help="Output directory for the offspring genomes, report and bundle")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed; recorded in the report either way so a brood can be redrawn")
    args = parser.parse_args()

    if args.demo and (args.father or args.mother or args.genomes_dir):
        parser.error(
            "--demo breeds the bundled synthetic parents, so --father, --mother and --genomes-dir "
            "would be ignored. Drop --demo to breed your own."
        )
    if not args.demo and not (args.father and args.mother):
        parser.error("Give both --father and --mother, or --demo.")

    try:
        if args.demo:
            run_demo(output_dir=Path(args.output) if args.output else None,
                     seed=args.seed if args.seed is not None else 1,
                     num_offspring=args.offspring, generation=args.generation)
        else:
            run_breed(
                args.father, args.mother,
                num_offspring=args.offspring,
                generation=args.generation,
                genomes_dir=Path(args.genomes_dir) if args.genomes_dir else None,
                trait_registry=Path(args.trait_registry) if args.trait_registry else None,
                disease_registry=Path(args.disease_registry) if args.disease_registry else None,
                output_dir=Path(args.output) if args.output else None,
                seed=args.seed,
            )
    except RecombinatorError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
