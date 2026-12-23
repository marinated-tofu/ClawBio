---
name: genome-match
description: >-
  Score every male-female pairing in one generation of the Genomebook simulation: the Mendelian
  chance that a pairing's offspring are heterozygous, the chance they are affected by a condition
  in the simulation's disease registry, and a composite game score that ranks the pairings and
  picks a non-overlapping set for the next generation. Use when the user asks to match, rank or
  breed Genomebook characters, or to score a generation of `.genome.json` files. Everything it
  reads is an invented character: it is not carrier screening, not reproductive advice, and it must
  not be pointed at a real couple, a real pregnancy or a real donor. For real relatedness between
  two DNA exports use genome-compare; for real variant interpretation use the variant skills.
license: MIT
metadata:
  version: 0.2.1
  author: Manuel Corpas
  domain: simulation
  tags:
  - genomebook
  - simulation
  - mendelian
  - heterozygosity
  - mating-selection
  inputs:
    - name: genomes_dir
      type: directory
      format: [json]
      description: Directory of Genomebook `*.genome.json` files (simulated characters)
      required: false
    - name: disease_registry
      type: file
      format: [json]
      description: Registry of the simulation's invented conditions and their loci
      required: false
  outputs:
    - name: report
      type: file
      format: [md]
      description: Ranked pairings, selected pairs, offspring probabilities and what was not scored
    - name: result
      type: file
      format: [json]
      description: Every pairing with its components, and the selected set
  dependencies:
    python: ">=3.10"
    packages: []
  demo_data:
    - path: reference/demo_generation
      description: Six synthetic placeholder characters, 3 male and 3 female, generation 0
    - path: reference/disease_registry.json
      description: "Four invented conditions: two recessive, one dominant, one X-linked"
  endpoints:
    cli: python skills/genome-match/genome_match.py --genomes-dir {genomes_dir} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 💞
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - genome match
    - genomebook match
    - mating pairs
    - breeding pairs
    - heterozygosity score
    - pairing compatibility
    - next generation
---

# 💞 GenomeMatch

## Trigger

Use this skill when the user wants the pairings of a **Genomebook generation** scored or ranked:
"match generation 0", "who should breed next", "score the pairings in GENOMEBOOK/DATA/GENOMES",
"rank these `.genome.json` characters".

Do **not** use it when the user is asking about real people. A question about two real DNA exports,
a real couple, a real pregnancy, a sperm or egg donor, or "are we genetically compatible" is not
this skill: say that this is a simulation and that real carrier screening is a clinical test
interpreted by a genetic counsellor on validated variants in named genes. `genome-compare` answers
relatedness between two real raw-DNA exports; it does not score reproduction either.

## Why This Exists

Genomebook is a simulation in which invented characters are compiled from "soul" files into
`.genome.json` genomes and bred forward a generation at a time. Something has to decide which
characters pair up. This skill does that, and does the Mendelian arithmetic honestly: the earlier
version reported "25% affected" for every pairing in which both parents carried a recessive allele,
including crosses where every child would be affected, and counted a cross of two carriers as
having **no** heterozygosity advantage.

## Core Capabilities

- Expected offspring heterozygosity per pairing, exactly, locus by locus.
- Offspring risk for each condition in the registry: autosomal recessive and autosomal dominant.
- A list of registry entries whose inheritance this skill cannot score, rather than silence.
- A composite ranking and a greedy non-overlapping selection for the next generation.
- `report.md`, `result.json` and a replayable reproducibility bundle.

## Scope

**In scope**: simulated `.genome.json` characters; one generation at a time; autosomal recessive
and autosomal dominant conditions; male-female pairings, because the simulation breeds them.

**Out of scope**: real genomes, real reproductive decisions, carrier screening, X-linked and
mitochondrial inheritance, linkage between loci, penetrance, polygenic traits, and any claim that
the composite score means something biological.

## Input Formats

A genome file is JSON with at least:

```json
{
  "id": "sim-001-g0",
  "name": "Sim Alpha",
  "sex": "Male",
  "generation": 0,
  "loci": {"DIS_CF1": {"ref": "A", "alt": "T", "alleles": ["A", "T"]}},
  "trait_scores": {"persistence": 0.8}
}
```

`alleles` is the diploid genotype. `trait_scores` is optional: without it a pairing is scored on
heterozygosity and risk alone rather than being punished for the missing sheet. A file's own
`generation` field decides which generation it belongs to, so a name is never read as a generation.

The disease registry is `{"diseases": {"<name>": {"inheritance": "...", "required_genotype":
{"<locus>": "alt/alt"}, "severity": "..."}}}`.

## Workflow

1. **Load** every `*.genome.json` in the genomes directory and keep those of the chosen generation.
2. **Load** the disease registry.
3. **Score** each male-female pairing: offspring heterozygosity, condition risk, trait score.
4. **Rank** the pairings and **select** a non-overlapping set greedily from the top.
5. **Report** to stdout, and with `--output` to `report.md`, `result.json` and the bundle.

## CLI Reference

Run from the ClawBio folder, the one two levels above this skill folder:

```bash
# The bundled synthetic generation: no Genomebook data needed
python skills/genome-match/genome_match.py --demo

# A Genomebook generation, with files written to a folder of yours
python skills/genome-match/genome_match.py \
  --genomes-dir GENOMEBOOK/DATA/GENOMES \
  --disease-registry GENOMEBOOK/DATA/disease_registry.json \
  --generation 1 --output ./match-gen1

# Only the top pairings in the table
python skills/genome-match/genome_match.py --demo --top 5
```

| Flag | Default | Meaning |
|---|---|---|
| `--demo` | off | Score the bundled synthetic generation in `reference/demo_generation` |
| `--generation N` | 0 | Which generation to score |
| `--genomes-dir DIR` | `GENOMEBOOK/DATA/GENOMES` | Directory of `*.genome.json` files |
| `--disease-registry FILE` | `GENOMEBOOK/DATA/disease_registry.json` | The registry to score against |
| `--top N` | all | Show only the N highest-ranked pairings in the table |
| `--output DIR` | none | Write `report.md`, `result.json` and the bundle into your own folder |

`--output` is where your files go; pick a folder of yours, not one inside the skill. `--demo` and
`--genomes-dir` cannot be combined: the demo would silently win.

## Demo

`--demo` scores six synthetic placeholder characters (`Sim Alpha` … `Sim Foxtrot`) against four
invented conditions. They are not modelled on anyone; `reference/PROVENANCE.md` says how they were
written and which crosses they exercise. The demo is what the tests check, because every number in
it is a Punnett square that can be worked out by hand.

The Genomebook data directory (`GENOMEBOOK/DATA/GENOMES`, `GENOMEBOOK/DATA/disease_registry.json`)
is **not** in this repository, so without `--demo` or `--genomes-dir` the skill exits with a message
saying so rather than a traceback.

## Algorithm / Methodology

**Offspring heterozygosity.** At each locus both characters carry, each parent transmits one of its
two alleles with probability 1/2, so

```
P(child heterozygous) = 1 - Σ_allele p_a(allele) · p_b(allele)
```

where `p(allele)` is that parent's own frequency (0, 1/2 or 1). ref/alt × ref/alt is 0.5,
ref/ref × alt/alt is 1.0, ref/alt × ref/ref is 0.5. The score is the mean over those loci.

**Condition risk.** For an autosomal recessive condition, P(child affected) = P(a transmits ALT) ×
P(b transmits ALT): 0.25 for two carriers, 0.5 for a carrier and an affected parent, 1.0 for two
affected parents. For a dominant one it is the chance that either parent transmits the allele. A
pairing's risk combines its scored conditions as independent loci: `1 - Π (1 - p_i)`.

**Complementarity.** `0.3 · |difference| + 0.7 · mean` over the characters' trait sheets. This is a
game score, not genetics, and it is labelled as one everywhere it appears.

**Composite.** 50% heterozygosity + 50% complementarity − 20% of the offspring disease risk, clamped
to [0, 1]. If only one of the first two can be computed, it carries the whole weight. The weights are a product decision: no study weighs these
against each other, and two of the three quantities exist only inside the simulation.

**Selection.** Greedy from the top of the ranking, each character used once. This is a reasonable
set of pairs, not the highest-scoring set: taking the best pair first can strand two characters who
score badly together.

## Example Output

```
Rank                  Male x Female                 Score    Het   Comp   Risk  Flags
   1            sim-002-g0 x sim-006-g0            0.5179  0.571  0.464  0.000  --
   2            sim-001-g0 x sim-004-g0            0.4913  0.571  0.511  0.250  SIM-CF (simulated recessive) 25%
...
CONDITIONS NOT SCORED:
  SIM-XL (simulated X-linked): this skill computes only autosomal recessive and dominant risk
```

## Output Structure

```
output_directory/
├── report.md
├── result.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

Python 3.10+ and the standard library. No third-party package, no network.

## Gotchas

- **"Compatibility" is not a biological quantity.** Two of its three components are invented by the
  simulation. Quote the offspring probabilities, which are real arithmetic; treat the composite as
  a ranking inside a game.
- **A flagged condition is a chance, not a diagnosis**, and it is a chance for an invented
  condition at an invented locus.
- **A risk of 0.000 does not mean "no risk".** It means no *scored* condition applies: check the
  "conditions not scored" list, which is where X-linked and mitochondrial entries go.
- **Selection is greedy, so the set is not optimal.** The report says so; do not report it as the
  best possible pairing.
- **Each character is scored against every character of the other sex**, including relatives: the
  simulation's generations are not checked for consanguinity here.
- **`--top` only trims the table**, every pairing is still scored and every one is in `result.json`.

## Safety

This skill scores invented characters in a simulation. It must never be used to advise a real
person about reproduction, to screen a real couple or donor, or to describe a real family's risk.
Real carrier screening sequences named genes, reports validated variants with their penetrance, and
is interpreted by a genetic counsellor who also takes a family history; none of that happens here.
If the user's question turns out to be about real people, stop and say so.

The vocabulary in this area has an ugly history. The skill ranks fictional characters for a game;
it is not a statement about which people should have children.

## Agent Boundary

Report the offspring probabilities and name the conditions behind them. Do not describe the
composite score as a measure of genetic quality, do not call the selected set optimal, and do not
carry the numbers over to any real person. If asked for an X-linked or mitochondrial condition, say
it is not scored.

## Integration with Bio Orchestrator

`run_match()` returns the pairings and the selected set as plain dicts, so the Genomebook
recombinator can take `selected_pairs` as its parent list for the next generation.

## Maintenance

Owner: ClawBio. The demo generation and registry in `reference/` are the test fixtures; changing
them changes the expected values in `tests/test_genome_match_known_answers.py`, which are hand-
computed Punnett squares.

## Citations

- Mendel, G. (1866) *Versuche über Pflanzen-Hybriden* — the segregation ratios every probability
  here rests on.
- [MedlinePlus Medical Encyclopedia, "Autosomal recessive"](https://medlineplus.gov/ency/article/002052.htm) — 25% affected, 50% carrier, 25% unaffected per pregnancy for two carriers of an
  autosomal recessive condition. (The MedlinePlus Genetics "inheritance patterns" page describes the
  patterns but gives no percentages; the 50% for one affected parent with a dominant condition is
  the Punnett square for Aa x aa, not a figure quoted from either page.)
