# Reference data provenance

## `demo_generation/*.genome.json` — six synthetic placeholder characters

Written by hand for this skill's demo and tests. **Not modelled on any real person**, living or
dead, and not derived from any genetic dataset: the ids are `sim-001-g0` to `sim-006-g0`, the names
are `Sim Alpha` to `Sim Foxtrot`, the loci (`LOC_A1`, `DIS_CF1`, …) are invented labels, and the
trait scores are made up. Three are male and three female, all generation 0, so every male-female
pairing is scored.

The genotypes were chosen so that the demo exercises each branch of the arithmetic:

| Cross in the demo | What it tests | Expected offspring risk |
|---|---|---|
| sim-001 x sim-004, both `ref/alt` at `DIS_CF1` | two carriers of a recessive condition | 25% affected |
| sim-002 (`alt/alt`) x sim-005 (`ref/alt`) at `DIS_PKU1` | affected parent x carrier | 50% affected |
| sim-003 (`ref/alt`) x anyone `ref/ref` at `DIS_HD1` | one parent with a dominant condition | 50% affected |
| sim-001 x sim-005, no shared ALT | no scored condition | 0% |

`LOC_A1`/`LOC_A2`/`LOC_B1`/`LOC_B2` cover the heterozygosity cases: `ref/ref` x `alt/alt` (1.0),
`ref/alt` x `ref/alt` (0.5), `ref/alt` x `ref/ref` (0.5) and `alt/alt` x `alt/alt` (0.0).

## `disease_registry.json` — four invented conditions

`SIM-CF`, `SIM-PKU`, `SIM-HD` and `SIM-XL` are invented names in the shape of the Genomebook
registry. The "SIM-" prefix is deliberate: they are not cystic fibrosis, phenylketonuria or
Huntington disease, they carry none of those conditions' real genes, variants or frequencies, and no
number here should be quoted about a real condition. `SIM-XL` is declared `x_linked_recessive`
precisely because this skill cannot score that mode: it must appear in the report's "conditions not
scored" list rather than vanish.

The probabilities the tests expect come from Mendelian segregation (Mendel 1866; MedlinePlus
Genetics, "Inheritance patterns"), not from this code.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical
diagnoses. Consult a healthcare professional before making any medical decisions.
