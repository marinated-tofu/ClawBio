# Reference data provenance

Everything in this folder was written by hand for this skill's demo and tests. **Nothing here comes
from a real person, a real genome or a real disease database**, and nothing is modelled on anyone.

## `demo_parents/*.genome.json`

Two synthetic placeholders, `Sim Pa` (male) and `Sim Ma` (female), generation 0, with six invented
loci each. Their genotypes were chosen so the demo exercises each branch:

| Locus | Sim Pa | Sim Ma | What it tests |
|---|---|---|---|
| `DIS_R1` | ref/alt | ref/alt | two carriers of a recessive condition: about 1/4 of children affected |
| `DIS_D1` | ref/alt | ref/ref | a half-penetrant dominant condition: about half inherit the allele, and of those about half manifest |
| `DIS_X1` | ref/ref | ref/ref | an X-linked entry, which must be reported as not modelled |
| `LOC_F1` | alt/alt | ref/ref | a homozygous parent transmits its allele to every child |
| `LOC_F2` | ref/alt | ref/ref | a dominant trait locus |
| `LOC_V1` | ref/alt | ref/alt | a recessive trait locus, scored only with two copies |

## `trait_registry.json`

Two invented traits. `sim_focus` has an additive locus (`LOC_F1`, effect 1.0) and a dominant one
(`LOC_F2`, effect 0.5), so a hand-weighted score can be checked; `sim_vigour` has one recessive
locus. The categories (`cognitive`, `metabolic`) are the ones the mutation hotspot multiplier looks
for, so the demo exercises that too.

## `disease_registry.json`

`SIM-R1`, `SIM-D1` and `SIM-X1` are invented names in the shape of the Genomebook registry. The
"SIM-" prefix is deliberate: they are not real conditions, they carry no real gene, variant,
penetrance or frequency, and no number here should be quoted about a real condition. `SIM-R1` is
fully penetrant so the recessive test is deterministic; `SIM-D1` has penetrance 0.5 so that the
"genotype present, did not manifest" branch is reachable; `SIM-X1` is X-linked precisely because
this skill does not model that mode and must say so. Fitness costs are negative, matching the
Genomebook convention; the health score uses their magnitude, so a registry writing them positive
is read as a penalty too.

The probabilities the tests expect come from Mendelian segregation (Mendel 1866; MedlinePlus
Genetics, "Inheritance patterns"), not from this code.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical
diagnoses. Consult a healthcare professional before making any medical decisions.
