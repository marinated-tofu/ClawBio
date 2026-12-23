#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ClawBio GenomeMatch — pairing scores for a Genomebook generation.

Genomebook is a simulation. Every genome this script reads is a made-up character written as a
`.genome.json` file; nothing here describes a real person, and nothing here is advice about real
reproduction. The offspring probabilities are ordinary Mendelian arithmetic over those invented
loci; the composite "compatibility" score is a game-design weighting, not a biological quantity.

Usage:
    python skills/genome-match/genome_match.py --demo
    python skills/genome-match/genome_match.py --genomes-dir GENOMEBOOK/DATA/GENOMES --generation 1
    python skills/genome-match/genome_match.py --demo --output ./match --top 10
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, Optional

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
DEMO_GENOMES_DIR = REFERENCE_DIR / "demo_generation"
DEMO_DISEASE_REGISTRY = REFERENCE_DIR / "disease_registry.json"
GENOMEBOOK_GENOMES_DIR = _PROJECT_ROOT / "GENOMEBOOK" / "DATA" / "GENOMES"
GENOMEBOOK_DISEASE_REGISTRY = _PROJECT_ROOT / "GENOMEBOOK" / "DATA" / "disease_registry.json"

VERSION = "0.2.1"

DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

SIMULATION_NOTICE = (
    "Genomebook is a simulation. The genomes scored here are invented characters, the loci and "
    "conditions are invented, and the scores say nothing about any real person. Do not use this "
    "skill, or anything it prints, to judge a real couple, a real pregnancy or a real donor: real "
    "carrier screening is a clinical test interpreted by a genetic counsellor, and it looks at "
    "validated variants in named genes, not at a 50/50 weighting of invented trait scores."
)

# Inheritance modes whose offspring probability this script computes. Anything else in a disease
# registry is reported as unscored rather than passed over in silence: the earlier version looked
# only at autosomal_recessive entries and said nothing about the rest, so a registry of X-linked
# conditions produced a clean bill of health.
SUPPORTED_INHERITANCE = ("autosomal_recessive", "autosomal_dominant")

# The composite score's weights. They are a product decision, not a measurement: there is no
# published weighting of heterozygosity against "trait complementarity", because the second is not
# a biological quantity at all.
# Heterozygosity and complementarity carry equal weight, and whichever of the two exists is
# re-weighted to 1, so the printed percentages are what the arithmetic does. (Until 0.2.1 these read
# 0.40 and 0.40 and were then divided by their sum, which is the same 50/50 split described by a
# label that said 40/40.)
WEIGHT_HETEROZYGOSITY = 0.50
WEIGHT_COMPLEMENTARITY = 0.50
WEIGHT_DISEASE_RISK = 0.20


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #


class GenomeMatchError(RuntimeError):
    """A problem with the inputs that the user can act on."""


def _alt_dose(locus: dict) -> Optional[int]:
    """How many ALT alleles the genotype carries (0, 1 or 2), or None if it is not diploid."""
    alleles = locus.get("alleles")
    if not isinstance(alleles, list) or len(alleles) != 2:
        return None
    alt = locus.get("alt")
    if alt is None:
        return None
    return sum(1 for a in alleles if a == alt)


def load_genomes(generation: int = 0, genome_dir: Path | str | None = None) -> dict:
    """Load every genome of one generation from a directory of `*.genome.json` files.

    Every file is read and its own `generation` field decides which generation it belongs to.
    GENOMEBOOK/PYTHON/02-genomematch.py instead guesses from the file name first ("gen 0 is every
    file that does not start with g"), which silently drops a generation-0 character whose name
    begins with a g — galileo-g0.genome.json — whenever any other file matched.
    """
    gdir = Path(genome_dir) if genome_dir is not None else GENOMEBOOK_GENOMES_DIR
    if not gdir.is_dir():
        raise GenomeMatchError(
            f"No genome directory at {gdir}. Pass --genomes-dir, or --demo to use the bundled "
            f"synthetic generation in {DEMO_GENOMES_DIR.relative_to(_PROJECT_ROOT)}."
        )

    files = sorted(gdir.glob("*.genome.json"))
    if not files:
        raise GenomeMatchError(f"No *.genome.json files in {gdir}.")

    genomes: dict[str, dict] = {}
    skipped_generation = 0
    for path in files:
        try:
            genome = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            raise GenomeMatchError(f"{path.name} is not valid JSON: {exc}") from exc
        for field in ("id", "sex", "generation", "loci"):
            if field not in genome:
                raise GenomeMatchError(f"{path.name} has no `{field}` field.")
        if genome["generation"] != generation:
            skipped_generation += 1
            continue
        if genome["id"] in genomes:
            raise GenomeMatchError(
                f"Two files claim the id `{genome['id']}` ({path.name}); ids must be unique."
            )
        genomes[genome["id"]] = genome

    if not genomes:
        raise GenomeMatchError(
            f"None of the {len(files)} genome files in {gdir} is generation {generation} "
            f"({skipped_generation} belong to another generation)."
        )
    return genomes


def load_disease_registry(path: Path | str | None = None) -> dict:
    """Load the disease registry. Returns {} when there is none, which is not an error."""
    registry_path = Path(path) if path is not None else GENOMEBOOK_DISEASE_REGISTRY
    if not registry_path.exists():
        raise GenomeMatchError(
            f"No disease registry at {registry_path}. Pass --disease-registry, or --demo to use "
            f"the bundled synthetic one."
        )
    registry = json.loads(registry_path.read_text())
    if "diseases" not in registry:
        raise GenomeMatchError(f"{registry_path.name} has no `diseases` object.")
    return registry


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #


def expected_offspring_heterozygosity(parent_a: dict, parent_b: dict) -> dict:
    """Probability that a child is heterozygous, averaged over the loci both parents carry.

    At one locus each parent passes on one of its two alleles with probability 1/2 each, so
    P(child heterozygous) = 1 - sum over alleles of p_a(allele) * p_b(allele), where p(allele) is
    that parent's own allele frequency (0, 1/2 or 1).

    The first version compared the two parents' *sets* of alleles instead and scored 1 whenever
    the sets differed, so ref/alt x ref/ref came out as 1.0 where the true probability is 0.5, and
    ref/alt x ref/alt came out as 0.0 where it is also 0.5.
    """
    shared = sorted(set(parent_a["loci"]) & set(parent_b["loci"]))
    usable = []
    for locus_id in shared:
        a_alleles = parent_a["loci"][locus_id].get("alleles")
        b_alleles = parent_b["loci"][locus_id].get("alleles")
        if not (isinstance(a_alleles, list) and len(a_alleles) == 2):
            continue
        if not (isinstance(b_alleles, list) and len(b_alleles) == 2):
            continue
        p_a: dict[str, float] = {}
        p_b: dict[str, float] = {}
        for allele in a_alleles:
            p_a[allele] = p_a.get(allele, 0.0) + 0.5
        for allele in b_alleles:
            p_b[allele] = p_b.get(allele, 0.0) + 0.5
        p_homozygous = sum(p_a[allele] * p_b.get(allele, 0.0) for allele in p_a)
        usable.append((locus_id, 1.0 - p_homozygous))

    if not usable:
        return {"score": 0.0, "n_loci": 0, "per_locus": {}, "shared_loci": len(shared)}
    return {
        "score": sum(value for _, value in usable) / len(usable),
        "n_loci": len(usable),
        "per_locus": {locus_id: round(value, 4) for locus_id, value in usable},
        "shared_loci": len(shared),
    }


def _transmits_alt(locus: dict) -> Optional[float]:
    """Probability that this parent passes on the ALT allele: 0, 0.5 or 1."""
    dose = _alt_dose(locus)
    return None if dose is None else dose / 2.0


def offspring_disease_risk(parent_a: dict, parent_b: dict, disease_registry: dict) -> dict:
    """Exact Mendelian probability that a child is affected, per condition in the registry.

    Autosomal recessive: P(affected) = P(a passes ALT) x P(b passes ALT). Two carriers give 0.25,
    a carrier and an affected parent 0.5, two affected parents 1.0. The first version reported
    "25% affected" for every pair in which both parents carried at least one ALT allele, so a
    pairing certain to produce an affected child was reported at 25%.

    Autosomal dominant: P(affected) = 1 - P(neither parent passes ALT).

    Conditions whose inheritance this script cannot compute are listed in `unscored`.
    """
    diseases = disease_registry.get("diseases", {})
    conditions = []
    unscored = []

    for name, definition in diseases.items():
        inheritance = definition.get("inheritance")
        required = definition.get("required_genotype", {}) or {}
        if inheritance not in SUPPORTED_INHERITANCE:
            unscored.append({"disease": name, "inheritance": inheritance or "unspecified",
                             "why": "this skill computes only autosomal recessive and dominant risk"})
            continue
        missing_both, missing_one = [], []
        for locus_id in required:
            in_a = locus_id in parent_a["loci"]
            in_b = locus_id in parent_b["loci"]
            if not in_a and not in_b:
                missing_both.append(locus_id)
            elif not in_a or not in_b:
                has = parent_b if in_b else parent_a
                missing_one.append(f"{locus_id} (only {has.get('name') or has.get('id', 'one')})")
        if missing_both or missing_one:
            parts = []
            if missing_both:
                parts.append(f"neither genome is genotyped at {', '.join(sorted(missing_both))}")
            if missing_one:
                parts.append(f"only one genome is genotyped at {', '.join(sorted(missing_one))}")
            unscored.append({"disease": name, "inheritance": inheritance,
                             "why": "; ".join(parts)})
            continue

        for locus_id in required:
            p_a = _transmits_alt(parent_a["loci"][locus_id])
            p_b = _transmits_alt(parent_b["loci"][locus_id])
            if p_a is None or p_b is None:
                unscored.append({"disease": name, "inheritance": inheritance,
                                 "why": f"the genotype at {locus_id} is not diploid"})
                continue
            if inheritance == "autosomal_recessive":
                probability = p_a * p_b
            else:
                probability = 1.0 - (1.0 - p_a) * (1.0 - p_b)
            if probability <= 0.0:
                continue
            conditions.append({
                "disease": name,
                "locus": locus_id,
                "inheritance": inheritance,
                "affected_offspring_probability": round(probability, 4),
                "risk": f"{probability * 100:.0f}% of offspring affected",
                "severity": definition.get("severity", "unknown"),
                "mechanism": (
                    f"{_genotype_label(parent_a['loci'][locus_id])} x "
                    f"{_genotype_label(parent_b['loci'][locus_id])} at {locus_id}"
                ),
            })

    conditions.sort(key=lambda c: -c["affected_offspring_probability"])
    # The score is the chance that a child is affected by at least one scored condition, assuming
    # the loci are independent. min(1, 0.15 * number of conditions), as the first version had it,
    # treated a certainty as 0.15 and three unrelated carrier pairs as worse than it.
    not_affected = 1.0
    for condition in conditions:
        not_affected *= 1.0 - condition["affected_offspring_probability"]
    return {
        "risk": round(1.0 - not_affected, 4),
        "conditions": conditions,
        "unscored": unscored,
    }


def _genotype_label(locus: dict) -> str:
    dose = _alt_dose(locus)
    return {0: "ref/ref", 1: "ref/alt", 2: "alt/alt"}.get(dose, "not diploid")


def trait_complementarity(parent_a: dict, parent_b: dict) -> dict:
    """A game score over the characters' trait sheets, in [0, 1]: 0.3 x |difference| + 0.7 x mean.

    This is not genetics. It rewards a pair whose declared trait scores are high and somewhat
    different. It is kept because the Genomebook simulation ranks characters by it.
    """
    a_traits = parent_a.get("trait_scores", {}) or {}
    b_traits = parent_b.get("trait_scores", {}) or {}
    shared = sorted(set(a_traits) & set(b_traits))
    if not shared:
        return {"score": None, "n_traits": 0}
    total = 0.0
    for trait in shared:
        difference = abs(a_traits[trait] - b_traits[trait])
        mean = (a_traits[trait] + b_traits[trait]) / 2.0
        total += difference * 0.3 + mean * 0.7
    return {"score": total / len(shared), "n_traits": len(shared)}


def compute_compatibility(parent_a: dict, parent_b: dict, disease_registry: dict) -> dict:
    """Composite score for one pairing, with every component kept alongside it."""
    heterozygosity = expected_offspring_heterozygosity(parent_a, parent_b)
    risk = offspring_disease_risk(parent_a, parent_b, disease_registry)
    complementarity = trait_complementarity(parent_a, parent_b)

    components = [
        (WEIGHT_HETEROZYGOSITY, heterozygosity["score"] if heterozygosity["n_loci"] else None),
        (WEIGHT_COMPLEMENTARITY, complementarity["score"]),
    ]
    available = [(w, v) for w, v in components if v is not None]
    if not available:
        score = None
    else:
        # Re-weight over the components that exist, so a pair with no trait sheet is not scored as
        # though its complementarity were zero.
        weight_sum = sum(w for w, _ in available)
        score = sum(w * v for w, v in available) / weight_sum
        score = max(0.0, min(1.0, score - WEIGHT_DISEASE_RISK * risk["risk"]))

    return {
        "score": None if score is None else round(score, 4),
        "heterozygosity": round(heterozygosity["score"], 4),
        "n_loci_compared": heterozygosity["n_loci"],
        "complementarity": None if complementarity["score"] is None else round(complementarity["score"], 4),
        "disease_risk": risk["risk"],
        "flagged_diseases": risk["conditions"],
        "unscored_diseases": risk["unscored"],
    }


def match_generation(genomes: dict, disease_registry: dict, top_n: int | None = None) -> list:
    """Score every male-female pairing and return them ranked, highest score first."""
    males = {gid: g for gid, g in genomes.items() if g.get("sex") == "Male"}
    females = {gid: g for gid, g in genomes.items() if g.get("sex") == "Female"}

    pairings = []
    for mid, male in males.items():
        for fid, female in females.items():
            pairings.append({
                "male": mid,
                "female": fid,
                "male_name": male.get("name", mid),
                "female_name": female.get("name", fid),
                **compute_compatibility(male, female, disease_registry),
            })
    pairings.sort(key=lambda p: (p["score"] is not None, p["score"] or 0.0, p["male"], p["female"]),
                  reverse=True)
    return pairings[:top_n] if top_n else pairings


def select_mating_pairs(pairings: Iterable[dict], max_pairs: int = 10) -> list:
    """Greedy non-overlapping selection from the ranked list: each character is used once.

    Greedy from the top is not the highest-scoring set of pairs. Taking the best pair first can
    leave two characters who score badly together, where two second-best pairs would have scored
    more in total, so this is "a reasonable set", not "the optimal set".
    """
    used: set = set()
    selected = []
    for pairing in pairings:
        if pairing["score"] is None:
            continue
        if pairing["male"] in used or pairing["female"] in used:
            continue
        selected.append(pairing)
        used.add(pairing["male"])
        used.add(pairing["female"])
        if len(selected) >= max_pairs:
            break
    return selected


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #


def format_table(pairings: list, genomes: dict, selected: list, generation: int, label: str) -> str:
    """The stdout view: the ranked table and the selected pairs."""
    males = [g for g in genomes.values() if g.get("sex") == "Male"]
    females = [g for g in genomes.values() if g.get("sex") == "Female"]

    out = ["=" * 100, f"GENOMEMATCH COMPATIBILITY ENGINE - {label}", "=" * 100,
           f"Loaded {len(genomes)} simulated genomes ({len(males)}M / {len(females)}F)",
           "", SIMULATION_NOTICE, "",
           f"All {len(pairings)} M x F pairings scored.", ""]
    out.append(f"{'Rank':>4}  {'Male':>20} x {'Female':<20}  {'Score':>6}  {'Het':>5}  "
               f"{'Comp':>5}  {'Risk':>5}  Flags")
    out.append("-" * 100)
    for i, p in enumerate(pairings, 1):
        flags = ", ".join(
            f"{d['disease']} {d['affected_offspring_probability'] * 100:.0f}%"
            for d in p["flagged_diseases"]
        ) or "--"
        score = "  n/a " if p["score"] is None else f"{p['score']:6.4f}"
        comp = "  n/a" if p["complementarity"] is None else f"{p['complementarity']:5.3f}"
        out.append(
            f"{i:4d}  {p['male']:>20} x {p['female']:<20}  {score}  "
            f"{p['heterozygosity']:5.3f}  {comp}  {p['disease_risk']:5.3f}  {flags}"
        )

    out += ["", "=" * 60,
            f"SELECTED MATING PAIRS (generation {generation} -> {generation + 1}):",
            "greedy from the top of the ranking, not the highest-scoring set of pairs",
            "=" * 60]
    for p in selected:
        out.append(f"  {p['male_name']} x {p['female_name']}  (compat: {p['score']:.4f})")
    if not selected:
        out.append("  none: no pairing could be scored")

    unscored = {
        (d["disease"], d["why"])
        for p in pairings for d in p["unscored_diseases"]
    }
    if unscored:
        out += ["", "CONDITIONS NOT SCORED:"]
        for disease, why in sorted(unscored):
            out.append(f"  {disease}: {why}")
    out += ["", DISCLAIMER]
    return "\n".join(out)


def write_report(
    output_dir: Path,
    pairings: list,
    selected: list,
    genomes: dict,
    generation: int,
    genomes_dir: Path,
    registry_path: Path,
    top_n: int | None,
) -> Path:
    """report.md: the ranked pairings, the selected set, and what was not scored."""
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    males = [g for g in genomes.values() if g.get("sex") == "Male"]
    females = [g for g in genomes.values() if g.get("sex") == "Female"]
    shown = pairings[:top_n] if top_n else pairings

    lines = [
        "# GenomeMatch Report",
        "",
        f"**Date**: {now}  ",
        f"**Generation**: {generation}  ",
        f"**Genomes**: {len(genomes)} ({len(males)} male, {len(females)} female) "
        f"from `{genomes_dir.name}`  ",
        f"**Disease registry**: `{registry_path.name}`  ",
        "",
        f"> {SIMULATION_NOTICE}",
        "",
        "## Selected Pairs",
        "",
        f"Greedy selection from the top of the ranking, so each character appears once. This is a "
        f"reasonable set, not the highest-scoring set of pairs.",
        "",
    ]
    if selected:
        lines += ["| Male | Female | Score | Offspring heterozygosity | Risk |",
                  "|---|---|---|---|---|"]
        for p in selected:
            lines.append(
                f"| {p['male_name']} | {p['female_name']} | {p['score']:.4f} | "
                f"{p['heterozygosity']:.3f} | {p['disease_risk']:.3f} |"
            )
    else:
        lines.append("No pairing could be scored.")
    lines.append("")

    lines += [f"## All {len(pairings)} Pairings" + (f" (top {len(shown)} shown)" if len(shown) < len(pairings) else ""),
              "",
              "| Rank | Male | Female | Score | Offspring het. | Complementarity | Risk | Conditions |",
              "|---:|---|---|---:|---:|---:|---:|---|"]
    for i, p in enumerate(shown, 1):
        flags = ", ".join(
            f"{d['disease']} ({d['affected_offspring_probability'] * 100:.0f}% of offspring)"
            for d in p["flagged_diseases"]
        ) or "—"
        score = "n/a" if p["score"] is None else f"{p['score']:.4f}"
        comp = "n/a" if p["complementarity"] is None else f"{p['complementarity']:.3f}"
        lines.append(
            f"| {i} | {p['male_name']} | {p['female_name']} | {score} | "
            f"{p['heterozygosity']:.3f} | {comp} | {p['disease_risk']:.3f} | {flags} |"
        )
    lines.append("")

    unscored = {(d["disease"], d["why"]) for p in pairings for d in p["unscored_diseases"]}
    if unscored:
        lines += ["## Conditions Not Scored", "",
                  "These entries of the registry were left out of every pairing's risk:", ""]
        for disease, why in sorted(unscored):
            lines.append(f"- **{disease}**: {why}")
        lines.append("")

    lines += [
        "## How The Numbers Are Made",
        "",
        "- **Offspring heterozygosity** is exact Mendelian arithmetic at each locus both "
        "characters carry: P(child heterozygous) = 1 - Σ p_a(allele)·p_b(allele), averaged over "
        "those loci. ref/alt × ref/alt is 0.5, ref/ref × alt/alt is 1.0.",
        "- **Condition risk** is the chance that a child is affected: for a recessive condition, "
        "P(a passes ALT) × P(b passes ALT) — 25% for two carriers, 50% for a carrier and an "
        "affected parent, 100% for two affected parents; for a dominant one, the chance that "
        "either parent passes the ALT allele. The pairing's risk combines the scored conditions "
        "as independent loci.",
        "- **Complementarity** is a game score over the characters' trait sheets "
        f"(0.3·|difference| + 0.7·mean), not a biological quantity.",
        f"- **Composite** = {WEIGHT_HETEROZYGOSITY:.0%} heterozygosity + "
        f"{WEIGHT_COMPLEMENTARITY:.0%} complementarity − {WEIGHT_DISEASE_RISK:.0%} risk, clamped "
        "to [0, 1]. The weights are a product decision; no published study weighs these against "
        "each other, and two of the three quantities exist only inside this simulation.",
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


def run_match(
    generation: int = 0,
    top_n: int | None = None,
    demo: bool = False,
    genomes_dir: Path | None = None,
    registry_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict:
    """Score a generation. Returns the pairings, the selected set and where they were written."""
    if demo:
        genomes_dir = genomes_dir or DEMO_GENOMES_DIR
        registry_path = registry_path or DEMO_DISEASE_REGISTRY
    genomes = load_genomes(generation=generation, genome_dir=genomes_dir)
    registry = load_disease_registry(registry_path)
    resolved_genomes_dir = Path(genomes_dir) if genomes_dir else GENOMEBOOK_GENOMES_DIR
    resolved_registry = Path(registry_path) if registry_path else GENOMEBOOK_DISEASE_REGISTRY

    pairings = match_generation(genomes, registry)
    selected = select_mating_pairs(pairings, max_pairs=10)

    label = "DEMO MODE (synthetic generation)" if demo else f"Generation {generation}"
    print(format_table(pairings[:top_n] if top_n else pairings, genomes, selected, generation, label))

    result = {
        "generation": generation,
        "n_genomes": len(genomes),
        "pairings": pairings,
        "selected_pairs": selected,
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = write_report(output_dir, pairings, selected, genomes, generation,
                                   resolved_genomes_dir, resolved_registry, top_n)
        write_result_json(
            output_dir=output_dir,
            skill="genome-match",
            version=VERSION,
            summary={
                "generation": generation,
                "n_genomes": len(genomes),
                "n_pairings": len(pairings),
                "n_selected_pairs": len(selected),
                "top_pair": (
                    f"{pairings[0]['male_name']} x {pairings[0]['female_name']}" if pairings else None
                ),
                "top_score": pairings[0]["score"] if pairings else None,
                "simulation": True,
            },
            data=result,
            input_checksum=sha256_hex(str(resolved_registry)) if resolved_registry.exists() else "",
        )
        repro_args: list = ["--generation", str(generation)]
        if demo:
            repro_args.insert(0, "--demo")
        else:
            repro_args += ["--genomes-dir", ReproPath(resolved_genomes_dir, anchor="auto"),
                           "--disease-registry", ReproPath(resolved_registry, anchor="auto")]
        if top_n:
            repro_args += ["--top", str(top_n)]
        repro_args += ["--output", ReproPath(output_dir / "replay", anchor="output_dir")]
        write_portable_commands_sh(
            output_dir,
            ReproCommand(
                script_path=Path("skills/genome-match/genome_match.py"),
                args=repro_args,
                comment="Replay the pairing scores",
            ),
            repo_root=_PROJECT_ROOT,
        )
        env_path = write_environment_yml(output_dir, "clawbio-genome-match", [], [])
        write_checksums([report_path, output_dir / "result.json", env_path], output_dir,
                        anchor=output_dir)
        result["output_dir"] = str(output_dir)
        print(f"\n  Report at: {report_path}")

    return result


def run_demo():
    """Score the bundled synthetic generation."""
    return run_match(generation=0, top_n=20, demo=True)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "GenomeMatch: score pairings in a Genomebook generation. Genomebook is a simulation; "
            "the genomes are invented characters and the scores describe no real person."
        )
    )
    parser.add_argument("--demo", action="store_true",
                        help="Score the bundled synthetic generation in skills/genome-match/reference")
    parser.add_argument("--generation", type=int, default=0, help="Generation to score (default: 0)")
    parser.add_argument("--top", type=int, default=None, help="Show the top N pairings only")
    parser.add_argument("--genomes-dir", default=None,
                        help="Directory of *.genome.json files (default: GENOMEBOOK/DATA/GENOMES)")
    parser.add_argument("--disease-registry", default=None,
                        help="Disease registry JSON (default: GENOMEBOOK/DATA/disease_registry.json)")
    parser.add_argument("--output", "-o", default=None,
                        help="Output directory for report.md, result.json and the bundle")
    args = parser.parse_args()

    if args.demo and args.genomes_dir:
        parser.error(
            "--demo and --genomes-dir cannot be combined: --demo scores the bundled synthetic "
            "generation, so your own genomes would be ignored."
        )
    if args.top is not None and args.top < 1:
        parser.error("--top must be 1 or more.")

    try:
        run_match(
            generation=args.generation,
            top_n=args.top,
            demo=args.demo,
            genomes_dir=Path(args.genomes_dir) if args.genomes_dir else None,
            registry_path=Path(args.disease_registry) if args.disease_registry else None,
            output_dir=Path(args.output) if args.output else None,
        )
    except GenomeMatchError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
