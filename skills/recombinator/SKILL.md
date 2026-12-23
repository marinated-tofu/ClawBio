---
name: recombinator
description: >-
  Produce offspring genomes for the Genomebook simulation from one pair of its invented characters:
  draw one allele from each parent at every shared locus, apply a mutation rate, roll a sex, infer
  the offspring's trait scores from its genotype, and evaluate it against the simulation's disease
  registry with penetrance. Use when the user asks to breed, cross or recombine Genomebook
  characters, to produce a next generation, or to write offspring `.genome.json` files. Everything
  it reads and writes is fictional: it is not embryo screening, not a prediction about any real
  pregnancy, and it must not be pointed at real people. Pair selection is genome-match; relatedness
  between two real DNA exports is genome-compare.
license: MIT
metadata:
  version: 0.2.1
  author: Manuel Corpas
  domain: simulation
  tags:
  - genomebook
  - simulation
  - recombination
  - meiosis
  - mutation
  - offspring
  inputs:
    - name: genomes_dir
      type: directory
      format: [json]
      description: Directory holding the two parent `*.genome.json` files
      required: false
    - name: trait_registry
      type: file
      format: [json]
      description: The simulation's traits, their loci, dominance models and effect weights
      required: false
    - name: disease_registry
      type: file
      format: [json]
      description: The simulation's invented conditions, their loci, penetrance and fitness costs
      required: false
  outputs:
    - name: offspring
      type: file
      format: [json]
      description: One `<id>.genome.json` per offspring, written under the output folder
    - name: report
      type: file
      format: [md]
      description: Offspring table, mutations, conditions, unmanifested genotypes and the seed
    - name: result
      type: file
      format: [json]
      description: Every offspring with its loci, traits, mutations and clinical evaluation
  dependencies:
    python: ">=3.10"
    packages: []
  demo_data:
    - path: reference/demo_parents
      description: Two synthetic placeholder parents, both carriers of one invented condition
    - path: reference/trait_registry.json
      description: Two invented traits over three loci, one of each dominance model
    - path: reference/disease_registry.json
      description: "Three invented conditions: recessive, half-penetrant dominant, X-linked"
  endpoints:
    cli: python skills/recombinator/recombinator.py --father {father_id} --mother {mother_id} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧪
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - recombinator
    - recombination
    - offspring
    - breed
    - meiosis
    - genomebook breed
    - next generation
---

# 🧪 Recombinator

## Trigger

Use this skill when the user wants offspring from **Genomebook characters**: "breed sim-pa-g0 and
sim-ma-g0", "make generation 2 from these pairs", "recombine these two `.genome.json` files",
"give me five children of this pair".

Do **not** use it for anything about real reproduction. "What would our baby inherit", a question
about an embryo, a donor, a pregnancy or a real family's risk is not this skill: those answers come
from carrier screening and a genetic counsellor who has both lab reports. Say so instead of running
it on made-up loci.

## Why This Exists

The simulation needs a next generation, and the arithmetic has to be honest even when the genomes
are invented. The engine this skill used to wrap reported a child homozygous for a disease allele
as having no condition whenever its penetrance roll failed, gave a severely affected child a
perfect health score when the registry wrote fitness costs as positive numbers, labelled mutations
"disease_risk" or "protective" by a dice roll unconnected to any disease, scored a trait with no
genotyped locus as a middling 0.5, and wrote every offspring into the repository's own data folder.

## Core Capabilities

- Independent Mendelian segregation at every locus both parents carry.
- A mutation pass with a per-allele rate and hotspot multiplier, logged per allele.
- Trait scores inferred from the offspring genotype under each locus's dominance model.
- Condition evaluation with penetrance, including the genotypes that did **not** manifest.
- A seed, so a brood can be redrawn exactly; `report.md`, `result.json`, one genome file per
  offspring, and a reproducibility bundle.

## Scope

**In scope**: two simulated parent genomes, one male and one female as the simulation requires;
autosomal conditions; trait registries with additive, dominant and recessive loci.

**Out of scope**: real genomes and real reproductive questions; linkage, crossover and haplotypes;
X-linked, Y-linked and mitochondrial inheritance; imprinting; polygenic scores; anything about the
offspring's phenotype beyond the registry's own fields.

## Input Formats

Each parent is a `.genome.json` as the simulation writes them:

```json
{
  "id": "sim-pa-g0", "name": "Sim Pa", "sex": "Male", "generation": 0,
  "loci": {"DIS_R1": {"ref": "A", "alt": "T", "alleles": ["A", "T"],
                      "chromosome": "7", "position": 4000}}
}
```

The trait registry is `{"traits": {"<trait>": {"category": "...", "loci": [{"id": "...", "ref":
"...", "alt": "...", "dominance": "additive|dominant|recessive", "effect": 1.0}]}}}`; `effect`,
`effect_size` and `weight` are all accepted. The disease registry is `{"diseases": {"<name>":
{"inheritance": "...", "required_genotype": {"<locus>": "alt/alt"}, "penetrance": 1.0,
"fitness_cost": -0.4, "severity": "..."}}}`.

## Workflow

1. **Load** the two parents by id from the genomes directory, and both registries.
2. **Segregate**: one allele from each parent at every shared locus, independently.
3. **Mutate**: each transmitted allele flips with the configured probability.
4. **Infer** trait scores from the offspring genotype, locus by locus.
5. **Evaluate** against the disease registry: genotype, then penetrance and onset.
6. **Write** one genome file per offspring, `report.md`, `result.json` and the bundle.

## CLI Reference

Run from the ClawBio folder, the one two levels above this skill folder:

```bash
# Two bundled synthetic parents, three offspring, seed 1: no Genomebook data needed
python skills/recombinator/recombinator.py --demo

# Breed a pair from your own genomes, writing into a folder of yours
python skills/recombinator/recombinator.py \
  --father sim-pa-g0 --mother sim-ma-g0 \
  --genomes-dir GENOMEBOOK/DATA/GENOMES \
  --trait-registry GENOMEBOOK/DATA/trait_registry.json \
  --disease-registry GENOMEBOOK/DATA/disease_registry.json \
  --offspring 5 --generation 2 --seed 7 --output ./brood

# Redraw exactly the same brood
python skills/recombinator/recombinator.py --demo --seed 7 --output ./brood-again
```

| Flag | Default | Meaning |
|---|---|---|
| `--demo` | off | Breed the two bundled synthetic parents from `reference/demo_parents` |
| `--father ID` / `--mother ID` | — | Parent ids, resolved as `<id>.genome.json` |
| `--offspring N` | 3 | How many children to draw (capped at 200) |
| `--generation N` | 1 | Generation number written into each offspring |
| `--genomes-dir DIR` | `GENOMEBOOK/DATA/GENOMES` | Where the parent files live |
| `--trait-registry FILE` | `GENOMEBOOK/DATA/trait_registry.json` | Traits and their loci |
| `--disease-registry FILE` | `GENOMEBOOK/DATA/disease_registry.json` | Conditions and penetrance |
| `--seed N` | drawn and recorded | Random seed; the report and bundle always name it |
| `--output DIR` | none | Where the offspring, report and bundle go |

`--output` is your folder: offspring are written to `<output>/genomes/`, never into the repository.
Without `--output` nothing is written and the brood is printed. `--demo` cannot be combined with
`--father`, `--mother` or `--genomes-dir`.

## Demo

`--demo` breeds `Sim Pa` × `Sim Ma`, two synthetic placeholders who are both carriers of the
invented `SIM-R1`, so about a quarter of their children are affected by it; the father also carries
one copy of the half-penetrant dominant `SIM-D1`, and the registry's X-linked entry exists to be
reported as unmodelled. `reference/PROVENANCE.md` records which cross exercises what. The demo uses
seed 1, so its brood is the same every time.

The Genomebook data directory is not in this repository, so without `--demo` or `--genomes-dir`
the skill exits with a message naming the flag rather than a traceback.

## Algorithm / Methodology

**Segregation.** At each locus both parents carry, one allele is drawn from each parent with
probability 1/2. Loci are independent. There is **no linkage and no crossover**, despite the
skill's name: the invented loci share no haplotype to break, and an earlier version of this
document claimed "1 crossover per chromosome", which the code never did.

**Mutation.** Each transmitted allele flips to the other of `ref`/`alt` with probability 0.001,
times 3 at a cognitive, immune or metabolic locus. The record names the locus, the change and the
parent. It carries no effect label: a label rolled independently of the allele and of the registry,
as the engine did, told the reader nothing.

**Sex.** A coin flip, independent of the loci. No sex chromosome is modelled.

**Trait inference.** Per locus: additive scores 0, 0.5 or 1 with the ALT count; dominant scores 1
with at least one ALT; recessive scores 1 only with two. The trait is the effect-weighted mean over
its genotyped loci, or `null` when none of them is genotyped.

**Conditions.** The registry's genotype requirement first, then its penetrance and onset rolls. A
genotype that is present but did not manifest is reported under
`genotype_present_not_manifested`, and an entry whose inheritance this skill does not model is
reported under `conditions_not_modelled`.

**Health score.** `1 − Σ |fitness_cost|` over the conditions that manifested, floored at 0. The
magnitude is used so that a registry writing costs as positive numbers is not read as a bonus.

## Example Output

```
ID:     g1-002-0c1ddc
Sex:    Female (XX)
Health: 0.4 (game score: 1 minus the fitness cost of the conditions that manifested)
Mutations: 0
Conditions manifested: 2
  - SIM-R1 (simulated recessive) (severe, penetrance 1.0, fitness -0.4)
  - SIM-D1 (simulated dominant) (moderate, penetrance 0.5, fitness -0.2)
Registry entries not modelled:
  - SIM-X1 (simulated X-linked): this skill models autosomal inheritance only
```

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── genomes/
│   └── g1-001-<hash>.genome.json      # one per offspring
└── reproducibility/
    ├── commands.sh                    # carries the seed, so the brood is redrawn exactly
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

Python 3.10+ and the standard library. No third-party package, no network.

## Gotchas

- **The health score is a game number**, over invented conditions with invented fitness costs. It
  is not a prognosis, a life expectancy or a measure of anyone's health.
- **"Conditions manifested: 0" is not a clean genotype.** Check
  `genotype_present_not_manifested`: a fully genotyped condition can simply have failed its
  penetrance roll.
- **A risk of nothing for an X-linked entry means it was not modelled**, not that it is absent;
  those entries are listed separately.
- **Every run draws a different brood unless you pass `--seed`.** The seed used is always printed
  and written into the report and `commands.sh`, so a brood can be redrawn after the fact.
- **A locus only one parent carries is not inherited at all** and is listed under
  `loci_in_one_parent_only`.
- **Offspring are new characters, not predictions.** Breeding the same pair twice with different
  seeds gives different children; neither is "what would happen".

## Safety

This skill produces fictional offspring for a simulation. It must never be used to tell a real
person what their child might inherit, to screen embryos, or to describe a real family's risk. Real
answers come from carrier screening of named genes, reported with variant classifications and
penetrance from the literature, and interpreted by a genetic counsellor with a family history. None
of that happens here, and the loci here are invented labels, not genes.

The language of breeding and fitness in this area has an ugly history. This is a game about
invented characters; it is not a statement about which people should have children.

## Agent Boundary

Report the offspring as simulation output. Name the seed when you report a brood. Do not describe
the health score as health, do not treat an unmanifested genotype as absent, and do not carry any
number here over to a real person. If the user turns out to be asking about themselves, stop and
say that this is a simulation.

## Integration with Bio Orchestrator

`run_breed()` returns the brood as plain dicts and `breed_pair()` takes two genome dicts and a
`random.Random`, so genome-match's `selected_pairs` can be fed straight in, one pair at a time,
with a seed per pair for a reproducible generation.

## Maintenance

Owner: ClawBio. The parents and registries in `reference/` are the test fixtures; changing them
changes the expected values in `tests/test_recombinator_known_answers.py`, which are Mendelian
ratios and hand-weighted trait sums.

## Citations

- Mendel, G. (1866) *Versuche über Pflanzen-Hybriden* — independent assortment and the 1 : 2 : 1
  genotype ratio the segregation tests check.
- [MedlinePlus Medical Encyclopedia, "Autosomal recessive"](https://medlineplus.gov/ency/article/002052.htm) — 25% affected, 50% carrier, 25% unaffected per pregnancy for two carriers of an
  autosomal recessive condition. (The MedlinePlus Genetics "inheritance patterns" page describes the
  patterns but gives no percentages.)
