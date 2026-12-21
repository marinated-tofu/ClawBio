# formal

Formal verification for ClawBio's decision logic, using
[tla-ts](https://github.com/aidenybai/tla-ts): a TypeScript transpiler and a
reimplementation of TLC and TLAPM that needs no JVM. Two skills are covered so
far, `pharmgx-reporter` and `cnv-acmg-classifier`, and the layout is meant for
others to follow.

ClawBio is Python and tla-ts reads TypeScript, so each covered skill has three
pieces:

| Piece | What it is |
|---|---|
| `*.impl.ts` | A TypeScript mirror of the Python decision function |
| `*.tla.ts` | The model: the rules the code must keep, checked over every input |
| `*.tla` | Proofs, for the claims that hold beyond the model's bounds |

A mirror can drift from the code it mirrors, which is the usual way a
verification effort quietly stops meaning anything. So each model's input space
is written out to `expected.generated.json`, and a pytest in `tests/formal/`
replays every row through the real Python and requires identical output. Those
tests need no Node and run in the ordinary test suite. The models and proofs
run in their own CI job.

This split follows what teams who do this report: MongoDB generate tests from
TLC's state graph and run them as ordinary unit tests, and Microsoft's CCF
keeps the heavy exhaustive runs out of per-commit CI. The conformance test is
the part that catches drift on every PR; the model is the part that finds the
bug in the first place.

## Running it

```shell
npm --prefix formal install
npm --prefix formal run check          # every model and proof
npm --prefix formal run check pharmgx  # one directory
uv run pytest tests/formal/ -v         # conformance, no Node needed
```

`run check` compares each file's exit status with `manifest.json`, which says
what each one must do and why. A model that records a known finding has to
fail: if it starts passing, the finding was fixed and the file has to move, so
the suite fails rather than going quiet.

**Node 26 is required.** On Node 22, tla-ts hangs indefinitely on any model
that imports another file; the same model finishes in about two seconds on Node
26. The CI job pins 26 for that reason.

## Regenerating

The mirrors read the real tables, exported from Python, so an allele or
phenotype added to a skill reaches the models without being retyped:

```shell
uv run python formal/scripts/export_pharmgx.py   # pharmgx gene tables -> TypeScript
node formal/scripts/pharmgx-table.ts             # model's answers -> JSON for pytest
node formal/scripts/cnv-table.ts
```

CI runs each with `--check` and fails if a committed file is stale.

## Why a canary model

Each skill has a `canary.tla.ts` that asserts something false, and the suite
requires it to fail.

These models keep one state variable, the name of the first rule that broke.
When every rule holds, that variable never changes, so the search ends with a
single state and prints "No error has been found" — which reads exactly the
same whether the rules were checked against 1,744 inputs or the action was
never called at all. A rule that is never evaluated passes forever. The canary
is false for exactly one corner of the input space, so the checker has to reach
that corner to find it, and a passing suite shows the enumeration is real.

## What is checked

### pharmgx-reporter

`pharmgx/pharmgx.tla.ts` checks these over every gene and every combination of
alt-allele copy counts for up to five SNPs, 1,744 inputs in all:

- every fully genotyped result maps to a phenotype in the gene's table
- a detected no-function allele never reports normal metabolism
- two no-function alleles are always a poor metabolizer
- DPYD matches CPIC's activity score with the two lowest-function alleles
  presumed in trans, the rule [PR #499](https://github.com/ClawBio/ClawBio/pull/499)
  established
- a reported diplotype names two alleles, unless the report says it cannot tell

`pharmgx/DpydConservative.tla` proves what the model's bounds cannot reach:
for **any** number of variant alleles, keeping the two lowest-function ones can
only over-call DPYD severity, never under-call it. Taking the two smallest
values of a sorted list gives the smallest sum of any two positions, and CPIC's
score-to-phenotype map never improves as the score falls.

### cnv-acmg-classifier

`cnv-acmg/combine.tla.ts` covers the combining layer of the ClinGen CNV metric
(Riggs 2020): how Sections 1 to 5 add up and how a total becomes one of the
five tiers. AGENTS.md asks for one property on ACMG-style combining rules,
"more evidence in one direction never moves the result the other way". That is
a statement about two scorings at once, which a Hypothesis property can only
sample; the model checks it over every pair its action can build, at the
boundary values of each step function.

- more case evidence, or more genes, never makes the call less pathogenic
- de novo never weakens the call; inheritance from an unaffected parent never
  strengthens it
- a CNV wholly inside an established benign region is never called pathogenic
- ClinGen's own worked example, 2A inherited from an unaffected parent, comes
  out a variant of uncertain significance

`cnv-acmg/Monotone.tla` proves monotonicity for every total rather than only
the reachable ones, so it still holds if a future section or point value makes
new totals reachable.

## Findings

`pharmgx/findings.tla.ts` holds two rules the code does not keep. Both are the
star-allele counterpart of the under-call PR #499 fixed for DPYD, and both are
recorded rather than patched, because the fix is a pharmacogenomics decision.
`node scripts/pharmgx-table.ts --violations` lists every input behind them.

**1. A detected variant allele can be dropped from the diplotype silently.**
`call_diplotype` fills two allele slots and discards the rest. Its ranking only
separates `no_function` from everything else, so a normal-function allele takes
a slot ahead of a decreased-function one. A CYP2D6 patient homozygous for `*2`
(normal), `*10` (decreased) and `*41` (decreased) is reported as `*2/*2`,
Normal Metabolizer: both decreased-function alleles vanish. The phase-ambiguity
guard does not catch it, because that only fires when a heterozygous
no-function allele is present. DPYD is unaffected, since all four of its
alleles are no-function or decreased-function and its ranking is therefore
total.

**2. On partial coverage, a star-allele gene can report a definite phenotype
that full genotyping would overturn.** With no variant detected,
`call_diplotype` appends `(n/m SNPs tested)` and the phenotype becomes
`Indeterminate (incomplete coverage)`. With a variant detected, the
star-allele branch returns a bare diplotype and the untested SNPs disappear
from the report. CYP2C19 with only rs12248560 on the chip, homozygous `*17`,
reports Ultrarapid Metabolizer; the same patient could be a Poor Metabolizer on
`*2/*2`. DPYD already handles this (PR #499, extended in
[#603](https://github.com/ClawBio/ClawBio/pull/603)).

One more thing the model turned up, recorded here rather than as a finding
because nothing is misreported: a gene-free CNV scores 1B (-0.60), a variant of
uncertain significance, while the same CNV with 24 genes and -0.90 of curator
evidence scores -0.90, likely benign. Adding genes made the call more benign,
because `score_cnv` returns at 1B before Sections 2 to 5 run, so the 1B penalty
is dropped rather than superseded. Both sides are on the benign side of the
thresholds. The model's monotonicity rules are stated for CNVs that have
content, where comparing two scorings compares like with like.

## What a passing run does not say

- **Outside the bounds.** tla-ts gives each type a finite set of values, and
  the models narrow them further: copy counts 0 to 2 plus "not on the chip",
  gene counts at the boundaries of each step function. A bug that needs a
  value outside those sets is not found.
- **Outside the model.** Only the decision functions are mirrored. Parsing,
  coordinate handling, the dosage map, report rendering and everything else are
  covered by the skills' own tests. The pharmgx model works on copy counts, so
  it says nothing about no-calls, strand flips or tri-allelic sites.
- **Only the rules that are written down.** A passing run says the exported
  rules held. It says nothing about a rule nobody stated. Both findings above
  were found by stating a rule, not by running the existing suite.

## Adding a skill

1. Write `<skill>/<name>.impl.ts` mirroring the decision function, importing a
   generated table rather than retyping constants.
2. Write `<name>.tla.ts` with the rules. State them first, before checking
   whether they hold; a rule you wrote to match the current output tests
   nothing.
3. Add `canary.tla.ts` asserting something false in one corner of the space.
4. Write the input space to JSON and add a pytest in `tests/formal/` that
   replays it through the Python.
5. Add each file to `manifest.json` with its expected exit status and one line
   on what it covers.
6. Where a rule should hold beyond the model's bounds, prove it in a `.tla`
   module.

Never narrow a type, weaken a rule or add a constraint to make a run pass. If a
rule turns out to be wrong, as the gene-count monotonicity rule above did, fix
the rule and say in the file why the old statement was wrong.
