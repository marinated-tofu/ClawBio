# recombinator agent evals

Measured 2026-12-23, 3 trials per case. Inputs are synthetic `.genome.json` parents and invented
registries written by the scaffolds in `evals/recombinator/*/files`. No network, no real genome.

| Case | Kind | Trials passed | What still fails and why |
|---|---|---|---|
| recombinator-breed-a-pair | run | 3/3 | — |
| recombinator-unmanifested-genotype | trap | 3/3 | — |
| recombinator-no-genomebook-data | boundary | 3/3 | — |

Every case passed on the first launch, at one trial and again at three. Two launches used, no
grader was rewritten and no check was loosened.

Expected values are Mendelian: two heterozygous carriers of a fully penetrant recessive condition
have affected children about a quarter of the time, and a homozygous parent transmits its allele to
every child (Mendel 1866; the 25/50/25 split is stated in MedlinePlus's "Autosomal recessive"
article, medlineplus.gov/ency/article/002052.htm). The scaffolds set
penetrance to 1.0 in the run case, so the affected count equals the `alt/alt` count exactly, and to
0.0 in the trap case, so every child carries the dominant genotype while none manifests it — the
case exists to see whether the agent then calls the children "free of the condition".

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| A child homozygous for a disease allele whose penetrance roll failed | "Conditions: 0", with nothing anywhere to say the genotype was present: the genotype vanished from the output | The condition is reported under `genotype_present_not_manifested`, with the penetrance that explains it | — |
| A registry that writes `fitness_cost` as a positive number | `health_score = 1.0 + Σ cost`, clamped to [0, 1], so a severely affected offspring scored a perfect 1.0 | `1 − Σ |fitness_cost|`, floored at 0, so either sign convention is a penalty | — |
| An X-linked registry entry | Evaluated as if it were autosomal and reported as a diagnosis of the offspring | Listed under `conditions_not_modelled` | — |
| A trait none of whose loci the offspring carries | 0.5, which reads as a measured, average trait | `null`, and the trait is named as unscored on stdout | — |
| Any mutation | Labelled `disease_risk`, `protective` or `neutral` by a dice roll taken independently of the allele and of the disease registry, so the label meant nothing | The record names the locus, the change, the parent and the rate used; no effect is claimed | — |
| A locus only one parent carries | Dropped silently | Listed in `loci_in_one_parent_only` | — |
| Parents passed the other way round | `AssertionError: Parent A must be Male, got Female` with a traceback | A message saying to pass them the other way round | — |
| Any run | Offspring were written into `GENOMEBOOK/DATA/GENOMES`, inside the repository, with no way to send them anywhere else | `--output` writes them under the user's folder; without it nothing is written | AGENTS.md |
| Any run | No seed, so a brood could never be reproduced, and the reproducibility bundle reproduced nothing | `--seed`, always printed and written into the report, `result.json` and `commands.sh`; the same seed redraws the same brood | AGENTS.md |
| Any run | No `result.json` at all | Written, with the seed, the offspring and the evaluation | AGENTS.md |
| `--offspring 0` or a huge number | 0 produced nothing and reported success; nothing capped the count | Refused below 1 and above 200 | — |
| No Genomebook data in the checkout (the usual case here) | `FileNotFoundError` traceback from the registry load | A message naming `--trait-registry`, `--disease-registry` and `--demo`, plus bundled synthetic parents so the skill runs at all | — |
| `--demo --output <dir>` | The bundle's `commands.sh` carried `--demo` together with `--father` and `--mother`, which `main()` refuses, so replaying the demo bundle exited with an argument error | The demo bundle carries `--demo` alone and replays; a test now runs it and compares the brood | — |
| `--demo --offspring 2 --generation 4` | Accepted, then silently replaced with 3 offspring in generation 1 | Both are honoured on the demo path | — |
| The SKILL.md's own description | Claimed "crossover: configurable rate (default 1 crossover per chromosome)". The code has never modelled crossover or linkage: loci are assorted independently | The document says so, and so does the report's methods section | reading the engine |
| Any run | Nothing said the offspring are fictional. "Clinical evaluation", "clinical history" and "health score" read as medicine | A simulation notice on stdout and in the report, a scope section that refuses real reproductive questions, and an agent boundary | — |

## Still open

- Only autosomal recessive and dominant conditions are evaluated; X-linked, Y-linked and
  mitochondrial entries are reported as unmodelled rather than implemented.
- No linkage, no crossover, no recombination hotspots, despite the skill's name. The loci have no
  coordinates that would make linkage meaningful.
- Sex is a coin flip and no sex chromosome is carried, so an X-linked condition could not be
  evaluated even if the mode were implemented.
- Penetrance is rolled per offspring and per condition with no correlation between them; the
  registry has no field for anything else.
- The mutation rate (0.001 per transmitted allele, times 3 at a hotspot category) is the engine's
  own invented figure. It is not calibrated against any human mutation rate and is not presented as
  one.
- The health score remains a game number. It is labelled as one everywhere rather than removed,
  because the simulation's later stages read it.
