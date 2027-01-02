# formal

Machine-checked proofs for ClawBio's clinical decision logic, in
[Lean 4](https://lean-lang.org/). Twenty-one skills are covered -- every one
the triage in `audits/what-is-worth-proving.md` found a decision worth proving
in -- over 120,736 decision rows, and the layout is meant for others to follow.
`tests/formal/test_lean_tree_is_described.py` fails if that row count, or any
model's theorem count, stops matching what is on disk.

`explainer/scrutiny.html` is a standalone page for a reader who is not going to
open any of this: what the proofs hold up to, the defects they found, what they
do not cover, and the questions they could not answer. Open it in a browser.
Two tests keep it honest -- `test_the_published_row_count_is_the_one_on_disk`
and `test_the_findings_page_lists_the_same_skills_as_the_generated_coverage`.

ClawBio is Python, and Lean cannot read Python, so each covered skill has three
pieces:

| Piece | What it is |
|---|---|
| `lean/ClawBio/<Skill>/<Model>.lean` | A Lean mirror of the decision function |
| `lean/ClawBio/<Skill>/Rules.lean` | The claims the code must keep, proved |
| `lean/ClawBio/<Skill>/Findings.lean` | The inputs that used to be miscalled, as regression theorems |

A mirror can drift from the code it mirrors, which is the usual way a
verification effort quietly stops meaning anything. So each model's whole input
space is written out to `<skill>/expected.generated.json`, and a pytest in
`tests/formal/` replays every row through the real Python and requires
identical output. Those tests need no Lean and run in the ordinary test suite.
The proofs build in their own CI job.

This split follows what teams who do this report: MongoDB generate tests from
TLC's state graph and run them as ordinary unit tests, and Microsoft's CCF
keeps the heavy exhaustive runs out of per-commit CI. The conformance test is
the part that catches drift on every PR; the model is the part that finds the
bug in the first place.

## Running it

Lean 4 is pinned by `lean/lean-toolchain`; `elan` installs that exact version.

```shell
cd formal/lean
lake build                             # every proof
lake build ClawBio.Pharmgx.Rules       # one skill
cd ../.. && uv run pytest tests/formal/ -q     # conformance, no Lean needed
```

Kernel time is real: `SampleQc.Rules` takes about 430 s, `Equity.Rules` 400 s,
`Crispr.Rules` 100 s,
`Pharmgx.Rules` 60 s, `Nutrigx.Rules` 35 s, `Cnv.Rules` 44 s. That is the cost
of exhaustive `decide` without trusting the compiler, and it is why the proofs
have a job of their own rather than running on every test invocation.

## Two rules of this directory

**Plain `decide`, never `native_decide`.** `native_decide` compiles the
decision procedure and trusts the compiler and the runtime, which puts both in
the trusted base of a clinical claim. Every theorem here is checked by Lean's
own kernel. It is slower by two orders of magnitude; for a 1,744-input space
that is a minute, which is affordable.

**No `sorry`, and no axiom beyond Lean's own three.** `lake build` only warns
on `sorry`, so a half-finished proof would sit in a green build claiming
something. `scripts/audit_axioms.lean` walks every `ClawBio.*` theorem and
fails if any rests on anything but `propext`, `Quot.sound` and
`Classical.choice`. It therefore also catches `native_decide`, which shows up
as `Lean.ofReduceBool`. CI runs it, and a `grep` for `sorry`, after the build.
Both guards were mutation-tested: adding `theorem canary : 1 = 1 := by sorry`
leaves `lake build` green and makes the auditor exit 1.

### Why the kernel cannot see strings

Lean's `String` functions (`splitOn`, `toUpper`, `isPrefixOf`,
`intercalate`, interpolation) and `List.mergeSort` are defined by well-founded
recursion and do not reduce in the kernel, so `decide` gets stuck on anything
that touches them. Every model here therefore answers with an inductive type,
and the exact strings the Python prints are produced by a separate `render`
used only by the JSON emitter. Where a sort was needed it is hand-rolled
(`twoSmallest` as a fold, `_median` as an insertion sort).

### How vacuity is ruled out

A model that never evaluates its rules passes forever. Each skill therefore
proves two extra theorems: `inputCount`, which pins the size of the enumerated
space to a literal, and `inputsComplete`, which restates that size as the
product of the listed value sets. Narrowing a space to make a rule pass breaks
`inputCount` first, in the same file.

## Regenerating

Most mirrors read the real tables, exported from Python, so an allele, SNP or
weight added to a skill reaches the models without being retyped. Several
export scripts read the shipped code by running it or by parsing its AST, so a
rename cannot leave a stale table behind.

cnv-acmg-classifier is the exception: its point values and thresholds are
typed into `Cnv/Combine.lean` by hand from the ClinGen/ACMG metric, because
they live in the Python as literals in a scoring function rather than in a
table a script can read. A change to one of those literals does not reach the
model on its own; what catches it is the conformance test, whose rows sit on
the boundaries those values set.

```shell
uv run python formal/scripts/export_pharmgx.py          # tables -> Lean
cd formal/lean
lake exe tables                                         # pharmgx + cnv rows -> JSON
lake env lean --run ../scripts/marker_table.lean        # one per later skill
```

CI runs every one of them with `--check` and fails if a committed file is
stale.

## What is proved

Counts below are theorems, and "all inputs" marks a claim proved for every
value of its type rather than over the enumerated space.

### pharmgx-reporter — 26 theorems, 1,744 inputs

Every gene, every combination of alt-allele copy counts for up to five SNPs,
plus "not on the chip" for each.

- every fully genotyped result maps to a phenotype in the gene's table
- a detected no-function allele never reports normal metabolism
- two no-function alleles are always a poor metabolizer
- DPYD matches CPIC's activity score with the two lowest-function alleles
  presumed in trans, the rule
  [PR #499](https://github.com/ClawBio/ClawBio/pull/499) established
- a reported diplotype names two alleles unless the report says it cannot tell
- no detected variant allele is dropped in silence: either the pair names every
  one, or the diplotype carries a `(+n more variant alleles)` count
- a dropped copy never has less function than a kept one, and the pair printed
  is that ranked pair — the second half matters, because the ranking could
  otherwise be computed and then ignored
- a confident call cannot be overturned by a SNP that was not genotyped, and
  the rule is not blanket caution: a partial panel that settles the tier still
  gets a definite phenotype
- *(all inputs)* keeping the two lowest-function alleles can only over-call
  DPYD severity, never under-call it, for **any** number of variant alleles:
  the two smallest values of a list give the smallest sum of any two, and
  CPIC's score-to-phenotype map never improves as the score falls

The last three were findings before they were rules. The coverage rule makes
the kernel enumerate every genotype the ungenotyped SNPs could have had, per
input, which is why `Pharmgx/Rules.lean` uses `decide +kernel`: that skips the
elaborator's own duplicate evaluation, and the check that counts is still the
kernel's.

### cnv-acmg-classifier — 14 theorems, 1,470 inputs

The combining layer of the ClinGen CNV metric (Riggs 2020): how Sections 1 to
5 add up and how a total becomes one of the five tiers. AGENTS.md asks for
"more evidence in one direction never moves the result the other way", which is
a statement about two scorings at once that a Hypothesis property can only
sample.

- more case evidence, or more genes, never makes the call less pathogenic
- de novo never weakens the call; inheritance from an unaffected parent never
  strengthens it
- a CNV wholly inside an established benign region is never called pathogenic
- ClinGen's own worked example, 2A inherited from an unaffected parent, comes
  out a variant of uncertain significance
- *(all inputs)* the tier is monotone in the total, so monotonicity still holds
  if a future section or point value makes new totals reachable

### marker-dominance-mapper — 35 theorems, 1,296 inputs

Not genotypes: this is a spatial-transcriptomics tool that turns four marker
counts per spot into a tissue region by `argmax`. Levels are modelled on `Int`,
one unit per UMI, with `none` for a NaN or infinite cell.

- *(all inputs)* every spot gets a region; two spots with different dominant
  markers never get the same region; a spot's label depends on that row alone;
  reordering rows reorders the labels and changes nothing else
- *(all inputs)* a hotspot is only ever EPCAM- or MKI67-dominant, as the report
  claims; distinct regions never share a summary sort key, so the summary order
  needs no sort-stability assumption
- the winning marker really is at least every other; exchanging two markers'
  levels exchanges their labels, with **no exclusions** now that ties are
  reported and bad levels refused
- *(all inputs)* a tied spot is unassigned, is never a hotspot, and carries a
  reason; a refused spot is never a hotspot
- *(all inputs)* the label names a marker strictly above every other, and at
  most one marker can be: together those say the label is a function of the
  levels and of nothing else, which is the general content of the swap
  symmetry that the enumeration checks pair by pair

### gwas-prs — 50 theorems, 767 inputs

Weights in millionths of a log-odds unit, percentiles in tenths of a percent.
Four spaces: 425 variants (five weights by 85 genotypes) in each of two allele
spellings, 216 orderings of a six-variant panel, 112 coverage patterns, and 14
percentiles either side of each cutoff.

- *(all inputs)* a dosage is 0, 1 or 2; a hemizygous call never reports two
  copies; swapping which allele is the effect allele twice is the identity, and
  one swap gives `2 - dosage` for a well-formed diploid call in the variant's
  own two alleles
- *(all inputs)* the score is the sum of its contributions, an absent variant
  and a zero weight contribute nothing, and the score is the same for **any two
  permutations** of any variant list, proved by induction on the permutation
  derivation (core Lean has `List.Perm` but not `sum_eq_of_perm`, so that is
  proved here too)
- *(all inputs)* `variants_used + variants_missing = total`, so
  `overlap_fraction` cannot overstate coverage; risk bands are monotone in the
  percentile for every `Int` percentile, not only the boundary values
- a percentile exactly on a cutoff lands in the lower band: 25.0 is Low, 95.0
  is Elevated
- *(all inputs)* a genotype is scored only if it decodes as one or two whole
  alleles from the variant's own pair; anything else is `unscorable`, which
  contributes nothing **and does not count as coverage**. Every variant has
  exactly one of the three statuses
- *(all inputs)* a curated reference distribution is used only when every panel
  variant was scored, and a frequency-based null covers exactly the scored
  variants — the two rules that together stop a score over part of a panel
  being placed against a reference built for all of it
- *(all inputs)* nothing scored means no percentile, rather than a default
  band

`estimate_percentile`'s arithmetic is **not** modelled: it needs `erf` and
`sqrt`, which have no exact integer counterpart. What the model states is which
distribution the percentile is entitled to be computed against, which is where
both findings were. The band-off-the-unrounded-value finding rests on live
Python evidence alone, and its witness had to be constructed by inverting the
CDF: random scores land within 0.05 of a cutoff too rarely for a property to
find one.

### nutrigx — 34 theorems, 1,256 inputs

476 call inputs (28 panel SNPs × 17 genotypes) and 780 scoring inputs, with
weights in hundredths and the score in hundredths of a point.

- a homozygous reference call never carries a risk allele (the FTO rs9939609
  flip bug stays fixed); homozygous risk scores 2 and heterozygous 1, for every
  SNP
- a non-palindromic SNP reported on the minus strand gets the same counts as on
  the plus strand, and the strand conversion round-trips
- a scored genotype's bases all belong to **one** strand reading of the site,
  and every reading the site can produce is still scored — the second half is
  the guard against over-correcting the first
- a tier is named only when the untested SNPs of that domain cannot change it,
  and full coverage is never indeterminate
- the score lies inside the range the report prints beside it, and neither the
  score nor the tier depends on panel row order
- a failed call is distinguished from an untyped SNP and is never scored; a
  domain is `Unknown` exactly when nothing in it was scored; the coverage counts
  account for every SNP in the domain
- more copies of a risk allele never lower the score and never soften the
  category, over all 2,073 single-SNP-increase pairs
- a protective heterozygote is never counted as risk (`dominant_protective` at
  rs4988235)
- *(all inputs)* rounding and the category map are monotone in the weighted
  numerator, so the monotonicity rule survives new SNPs and weights

### crispr-screen-triage — 37 theorems, 1,340 inputs

The skill has no statistics by design (`SKILL.md`: "not a canonical statistical
screen caller"), so there is no p-value or FDR to check. What exists is a
score-and-threshold pipeline, mirrored in full. Log2 fold changes are in
thousandths, which is the grid the Python itself works on
(`round(log2fc, 3)`), and the median is carried doubled so an even guide count
averages exactly.

- *(all inputs)* a higher score never gives a weaker label; more depletion,
  more essentiality and more druggability never weaken a call
- *(all inputs)* an enrichment contributes nothing and is never a stronger call
  than the depletion of the same magnitude; a `high` call always has median
  ≤ −1.0; annotations alone top out at 0.45 and stay `watch`
- both cutoffs are inclusive, as documented, and one half-thousandth under
  either is not `high`; `top_hits` is exactly the non-`watch` genes
- *(all inputs)* a gene with fewer than two guides above the low-count
  threshold is `watch` whatever its score, the gate is a step exactly at two
  covered guides, and the score itself ignores coverage — so the gate withholds
  the call without moving the number it withholds
- *(all inputs)* every top hit has a negative median, which only became
  provable once annotations were held to 0–1: before that, an annotation of
  3.25 on an enriched gene reached a medium top hit

`export_crispr.py` derives the three weights from the Python's own source and
refuses to emit a file if a new weight stops being a whole number of
millionths, rather than silently rounding a proof.

### equity-scorer — 16 theorems, 1,584 inputs

Components in ten-thousandths of their 0–1 range, the composite in hundredths
of a point. Cohorts are boundary-chosen: empty, one sample, single-population
for each label, exactly half vs just over half UNKNOWN, and one matching
`GLOBAL_PROPORTIONS` to the integer. The rules are spread over `Rules.lean`,
`Monotone.lean`, `Order.lean` and `Fixed.lean`, because one module holding all
sixteen was killed for memory three times on this machine; each builds alone.

- the score never leaves 0–100 and each component stays within 0–1
- a cohort measured as more heterozygous never scores lower; computing another
  pairwise FST never lowers the score
- reversing the population order never changes the score
- a higher score never gets a worse rating, at every one of the 10,001 integer
  scores
- a component with weight 0 cannot move the score, and all the weight on one
  component makes the score that component
- a cohort with no valid calls anywhere has no heterozygosity balance at all,
  rather than a balance of 0 — the AGENTS.md defect, and the six findings of
  this skill, are now rules 9–14 rather than counterexamples
- the letter case of an ancestry label never changes the score, over all 1,584
  inputs; the unknown-ancestry guard fires whatever the case
- a label in no reference table never outscores a reference label, and losing a
  label never raises the representation index
- a cohort with no samples is not scored

Infinity, an out-of-range heterozygosity and a negative count have no `Int`
counterpart, so those rules are carried by Hypothesis against the real Python
alone.

### sample-qc-triage — 32 theorems, 31,104 inputs

Every metric in hundredths of its natural unit, the read-depth score in tenths.
The space is each of the eight thresholds' exact value plus one step either
side: every test in `analyze_records` is one comparison against one constant,
so a metric enters only through a step function of itself and cannot change
behaviour between neighbouring boundaries. That argument is written into
`Triage.lean` rather than left implicit.

- *(all inputs)* worsening one metric never removes an issue from the list:
  `issues` is the fixed priority order filtered by the six rules, each rule is
  monotone in its own metrics, and the two compose. This replaces an
  enumeration-bound claim with one that holds for every `Int`
- `mapping_drop` is reported whenever the mapping rate is below the limit, and
  never displaces a higher-priority finding — it used to be appended only when
  nothing else had fired, so any other issue hid it
- three reads short of a 10-million-read cohort median is not a read-depth
  outlier, while a collapse to half the cohort depth still is: the Poisson
  floor, proved in integer arithmetic against a generated table of nine cohort
  depths because the divisor needs a square root the kernel will not reduce
- a sample worse on one metric and identical on the rest is never triaged as
  healthier, one theorem per metric (a single combined theorem was OOM-killed)
- all eight tests are strict, so a metric exactly on its threshold raises
  nothing and one step past it raises exactly the governed issue; at
  `mapped_pct` exactly 80.00% the issue changes from `batch_shift` to
  `mapping_drop` rather than vanishing
- the reported dominant issue is always the highest-priority one present, and
  the issues list is never built out of order
- nothing is passed while one of the six tests fired, and there is no status
  without a reason beside it
- a missing fingerprint never raises `identity_mismatch`, so a pass there means
  "nothing found", not "identity confirmed"

*Worsening a metric never removes an issue from the list* was stated, found
false, and left stated with its negation proved, because the rule was right and
the code was wrong: `mapping_drop` was appended only when nothing else had
fired. It is now proved, for every `Int`, which is stronger than the
enumeration that refuted it. One statement was corrected rather than weakened:
"one read short is already an outlier" was refuted by `decide` — one read is
z = 1.0 — so it now reads "three reads short", with a comment saying why.

## The later rounds: the refusal layer and thirteen more skills

The eight above are the skills that compute something. The thirteen that follow
are the ones that decide whether it may be said at all, plus the clinical
callers a triage of the whole library put at the top of the risk order. Every space below is pinned
by `inputCount` and `inputsComplete`, and every conditional rule carries a
witness theorem showing its hypothesis is satisfied by some input.

### prs-applicability-gate — 37 theorems, 29,376 inputs

Twelve gates, each pass, fail or not applicable, with an effect of ABSTAIN or
RAW_ONLY, and the worst failed effect deciding the status. The safety property
is the lattice, not any one gate.

- a failing ABSTAIN gate is never overridden by a gate that passes, on the
  28,360 inputs where a later gate does pass
- the percentile is released only when every gate passed or was not
  applicable: 6 inputs of 29,376 release it
- no failed rule is ever reported with an empty code list, which is what
  `primary["codes"][0]` indexes into; every reported code was carried by a rule
  that failed, and every code a failed rule carries is reported
- the primary reason is the first failure of the deciding severity, not the
  first failure of any severity — 28,518 inputs mix the two
- an unresolved genome build silences the four gates downstream of it and is
  itself always a failure, rather than passing in silence
- no sex on record never becomes a sex-population mismatch
- the trace is always twelve rows in gate order, and only failed rows carry an
  effect

One combination the code cannot reach was found while modelling: with no sex on
record, G10's other-sex-only branch is unreachable, because the branch tests
`sex and not n_unknown`. The model encodes the dependency rather than
enumerating states the code cannot enter, which is why the space is 29,376 and
not 25,344.

### prs-abstain — 55 theorems, 1,520 inputs

`decide` returns REPORT, REFUSE_UNDETERMINABLE or REFUSE_DISTANT in a fixed
gate order, and `gate_scores` applies four tiers, first failure deciding. The
order is the property.

- marker sufficiency is checked before ancestry distance: on 288 inputs the
  distance is inside the threshold and would have been reported had the order
  been the other way
- a missing principal component is never the origin. On 48 inputs the origin
  *would* have been reported, so treating an absent coordinate as zero would
  have changed the answer
- a non-finite distance is never inside the threshold, and names its own gate
- the threshold is inclusive, and one step past it refuses
- a distance is reported only when it was computed
- a score is released only when every tier passed: 3 inputs of 240
- the reasons are in tier order with the earliest failing tier first

Euclidean distance and the `mean + k·sd` threshold are compared over abstract
`Int` in hundredths of a PC unit; the real arithmetic is outside the model, as
`Decide.lean`'s header says.

Neither of these two skills needed a fix. The conformance tests agreed with the
models on all 30,896 inputs on the first run. That is worth as much as a
defect: it rules out a silent failure in the part of the library whose job is
to say nothing.

### clinical-variant-reporter — 36 theorems, 18,960 inputs

`classify` turns the seven ACMG strength counts into one of five classes by
Richards 2015 Table 5, over 2,160 tallies, with `evaluate_criteria` firing the
twelve automatable criteria beneath it over 16,800 evidence inputs. gnomAD
frequency in millionths, CADD in tenths, SpliceAI in hundredths.

- *(all tallies)* adding a pathogenic criterion never moves the call toward
  benign, and adding a benign one never moves it toward pathogenic. These are
  the load-bearing claims and they hold for every tally, not only the
  enumerated ones, by abstracting the tally to the seven Booleans `classify`
  branches on and deciding monotonicity over every combination of those, under
  four structural side-conditions that are themselves proved. Without the
  side-conditions the flag-level claim is false, and the module says so
- BA1 overrides everything beneath it, on 1,080 tallies
- a ClinVar record whose submitters disagree fires no ClinVar-backed criterion,
  and alone lands in Uncertain Significance
- every tally maps to one of the five classes, and all five are reached
- *(all `Int` frequencies)* a commoner variant is never called more pathogenic

Two gaps are recorded rather than patched. `_eval_pm2` returns moderate
strength while its own evidence text, which the report prints, says it is
applied conservatively as supporting; that difference is Likely Pathogenic
versus Uncertain Significance for an absent `stop_gained`, and it is a choice
between Richards 2015 and ClinGen SVI. And `gnomad_af_popmax` is parsed, stored
and rendered but read by no criterion, so a variant common in one ancestry
group and rare overall is not flagged.

### variant-annotation — 23 theorems, 4,320 inputs

`compute_priority` scores a variant, tiers it 1 to 4 and lists review reasons;
`classify_clinvar_bucket` is an ordered first match.

- a conflicting ClinVar record never buckets as pathogenic and never reaches
  Tier 1, and the review reasons never contradict each other
- Tier 1 is reachable only through `is_clinically_relevant`, and Tier 1 implies
  rare and pathogenic
- *(all `Int` frequencies)* a globally common variant is never called rare, and
  an absent frequency is not rarity
- a worse consequence is never triaged lower, over all 4,320 inputs and five
  impacts
- nothing falls through: all four tiers and all six buckets are reached

### claw-methylation-cycle — 42 theorems, 3,481 inputs

Risk-allele counts to an MTHFR combined activity, a net methylation capacity
and the band a person supplements on. All integer arithmetic: whole
percentages, weights in hundredths.

- a figure is published only when the SNPs behind it were measured, over the
  1,924 inputs where some are not
- nothing measured means no capacity, rather than 100
- withholding is not blanket caution: on 624 inputs every value the untyped
  SNPs could take agrees, and the band is published
- a genotype is never credited with an allele the site does not carry, and a
  call on neither strand reading is refused rather than counted as wildtype —
  **for the four of nine panel SNPs that declare their plus-strand alleles.**
  The other five declare none, so strand cannot be resolved for them and a
  genotype the site cannot produce still scores as wildtype. The rule names
  the 80 of 153 inputs it does not reach, and filling the five in would be
  inventing science, so it is filed as broken rather than patched
- non-diploid calls are refused
- exact halves round to even, so the published figure does not depend on the
  panel's row order

*More risk alleles never raise the capacity* is false for one pair and true
everywhere else. A compound heterozygote is 15 per cent and C677T het with
A1298C homozygous is 20, both from van der Put 1998 as the function's own
sources say. The monotone rule excludes that pair and
`theMthfrTableIsNotMonotoneInA1298c` proves it is the only non-monotone step;
whether the two are the right way round is a clinical question, filed as
broken.

### clinical-variant-prioritizer — 37 theorems, 3,344 inputs

- a reference genotype is never actionable, and a benign allele never is
- a heterozygote for a recessive condition is never affected
- an uncertain label is never acted on, over 360 of 480 classifications
- an unresolved genotype is never scored, and non-diploid calls are refused
- the printed order is the ranked order, sorting keeps every finding, and
  actionable findings come first

*A strand flip round-trips* is false at a palindromic site: `AA` at an A/T
locus is reference and its complement `TT` is homozygous.
`aPalindromicSiteCannotBeStrandResolved` proves those eight inputs are the
whole of it. `data/clinical_panel.json` is gitignored and absent, so `api.run()`
cannot be tested end to end; the conformance test drives the pure functions and
the screen over a panel it builds itself, and the gap is on the record.

### genome-compare — 46 theorems, 1,084 inputs

Allele sharing per site, an IBS fraction, and a *family relationship* read off a
descending reference table — a claim a person acts on.

- no overlap names no relationship, rather than the bottom of the table
- allele sharing is symmetric in its two genotypes and never exceeds 2
- a relationship is never named from fewer sites than the skill's own minimum,
  and the minimum still names relationships on 55 inputs
- a genotype is never credited with an allele the site does not carry, and a
  palindromic site is never resolved by complement
- mixed ploidy is not comparable, over 128 inputs
- a reference value is inclusive, and one ten-thousandth under it moves the row

The EM admixture estimate in `estimate_ancestry` is float and iterative, so it
is outside the model; its own open defect stays recorded as broken in the
ledger rather than covered by silence.

### rare-high-impact-variants — 29 theorems, 850 inputs

- absence of a frequency annotation is never evidence of rarity, on 40 inputs
- *(all cutoffs)* both cutoffs are strict, and the grid straddles each
- the headline count never exceeds the annotated, carried records, over all 450
  variant lists
- a record with no consequence annotation is never counted, and an input where
  no record carries one is refused
- the refusal is not the whole space: 369 of 450 inputs are still reported

This skill needed no fix either. Every rule proved as first stated.

### gwas-sumstats-harmonize — 39 theorems, 3,861 inputs

- a quadruple is never resolved two ways at once, on 156 definite cases
- a palindromic site is never resolved by complement alone; 343 of 2,401
  quadruples are reverse-complement pairs
- the frequency band is strict and closed at both edges, and the shipped edges
  are unresolvable, on 845 inputs inside the band
- every dropped row names a reason, over 160 alignments
- the effect's sign turns over exactly when the two frequencies disagree, on 104
  inputs, and a strand flip alone never touches it

**Found:** `is_palindromic` recognised only single-base palindromes, so a
multi-base pair that is its own reverse complement — AG/CT, AC/GT — was
classified by allele matching and had BETA negated on no frequency evidence.
Reverting the fix fails six tests.

### igv-validator — 44 theorems, 6,972 inputs

- no coverage is never the answer that contradicted coverage gets; 156 of 2,184
  base inputs have depth 0
- one more clean supporting read never lowers the rank, and one more
  contradicting read never raises it, over all 2,184 inputs
- a supporting read that lands all on one strand lowers the rank on exactly 8
  inputs, which is stated as the rule rather than waved away
- a depth below the minimum is never `supported`, on 468 inputs
- caller disagreement only ever adds a flag, on 336 caller inputs

**Found:** zero tumour coverage returned `insufficient` with `low_support,
low_depth` — the same verdict, rendered as weak evidence, as 50 reads where one
supports the call. "We did not look" and "we looked and it is not there" are
different answers.

### target-validation-scorer — 40 theorems, 3,397 inputs

The five integer step functions, the safety penalty and the four-band tier.
Scored over 251 per-dimension inputs, 3,125 whole-evidence profiles (five levels
in each of five dimensions) and 21 penalty lists.

- a dimension that was not measured is never scored as zero evidence: 99 of the
  251 dimension inputs are unscored, and the score is `none` rather than `0`
- the tier is over the dimensions actually present, with that denominator
  stated, or there is no tier: 2,882 of the 3,125 profiles withhold the tier,
  2,640 of them with a raw score above zero and 4 with a raw score of 75 or more
- more evidence in one dimension never lowers the score, for each of the five
  step functions, over all `Int` inputs rather than only the grid
- the safety penalty can only lower a score: 6 of the 21 penalty inputs are
  refused outright, 9 lower it strictly and 3 clamp at zero

Two defects, both reproduced by running the shipped code. A positive
`safety_signals.penalty` was *added* to the score and pushed a 91-point target to
116 and into GO; it is now refused by name. A reported resolution of exactly
0.0 A was read as absent by `(resolution or 99)`, so a co-crystal structure at
0.0 A scored 10 where the same structure at 1.0 A scored 20. A third finding is
recorded as `broken` rather than patched: the reachable maximum raw score is 91,
not the 100 the rubric's four bands assume, and which of the two is wrong is the
owner's call.

### snp-phewas — 42 theorems, 1,907 inputs

`cell_signal`, `verdict`, `three_way`, `classify_pairs`, `orient`/`apply` and the
block of `_row` that puts a source record on the Open Targets effect allele. Six
spaces: 313 cells, 81 signal pairs, 729 signal triples, 256 allele quadruples,
520 oriented rows and 8 sample-overlap patterns.

- two results are compared only when the datasets are comparable: an overlapping
  pair gets no verdict at all rather than a verdict of "no comparison"
- a missing cell is never read as agreement, in the pair view (45 of 81) or the
  three-way one (513 of 729), and the reason is never swapped for another
- the verdict is symmetric in its two cells, for the whole type; the three-way
  *class* is permutation-invariant but the pair it names follows the datasets,
  and the theorem states which way round it goes
- effect directions are compared on the same allele: an allele mismatch is never
  compared (136 of 520), a swapped order flips the sign (8 of 520) and a swapped
  strand-ambiguous pair withholds the direction rather than guessing (40 of 520)

*(abstract units)* Significance is modelled as `neglog10_p > t` on `Int`
hundredths for an abstract threshold, because `10 ** -p < alpha` has no exact
fixed-unit counterpart; the Bonferroni arithmetic that produces `alpha` is
outside the model and stays with the skill's own tests. No defect was found in
this skill: every rule proved as first stated.

### ancestry-risk-profiler — 28 theorems, 1,504 inputs

The gating layer only: the coverage gate, the confidence band read off the gap
between the top two likelihoods, and the abstention. 480 gate inputs and 1,024
five-population log-likelihood tuples.

- a confidence band is never published below the coverage gate: 120 of the 480
  inputs are below it and refuse outright, and a maximal posterior one marker
  short is still refused
- a gap at exactly a band boundary lands on the documented side: 15 units is
  medium and 50 units is medium, with one hundredth either side falling the
  other way
- two populations within the gap are never one confident call: 539 of the 1,024
  tuples have a rival within 15 units, 534 of them an outright tie, and every
  one is low confidence
- a low-confidence call below a top posterior of 0.35 scores nothing at all (12
  of 480), and nothing but a low-confidence call ever abstains

One defect: `confidence_band` read `elif gap > 15`, so a gap of exactly 15 units
was low confidence while SKILL.md documented low as `LL gap < 15 units` — and a
low band is what sends a call into the posterior abstention. The band is now a
named function with the documented boundary, and SKILL.md states both boundaries.

*(abstract units)* A log-likelihood is a whole number of hundredths of a unit on
`Int`; the per-marker Hardy-Weinberg likelihood, the softmax and the Wright Fst
that picks informative markers are arithmetic the decision reads, not decisions,
and are outside the model.

## What was found, and what was fixed

Thirty-seven findings, every one reproduced by running the shipped code rather
than by reading it. **All of them are now fixed**, along with fourteen more
defects found while fixing them, in the second adversarial pass over each
skill, or reported by the skill-evals work. What each `Findings.lean` holds is
no longer a counterexample but the same input as a regression theorem about the
corrected behaviour, so the historical bug has a named test rather than only a
general rule to violate.

The findings fell into six patterns, and every skill showed at least three:

| # | Pattern | A case of it |
|---|---|---|
| 1 | A confident result from input that cannot support one | `min(1.0, nan)` is `1.0`, so a population with no calls scored as perfect heterozygosity balance |
| 2 | A confident result from partial data | One nutrigx SNP out of four reported 10.0/10 Elevated, with the advice that goes with it |
| 3 | The published figure depends on an order nobody chose | A tied marker broken by whichever column came first in the CSV header |
| 4 | Evidence for one thing read off another | A genotype matched base by base, so `AC` counted a copy of an allele the site does not carry |
| 5 | A traceback where a named error belongs | A negative control count raised `ZeroDivisionError` out of crispr-screen-triage |
| 6 | Output that is not valid JSON | `result.json` carrying bare `NaN`, which no strict reader will accept |

Pattern 2 is the one worth dwelling on, because it is the one a test suite
almost never catches: the code is correct on the data it has, and wrong about
how much that data can tell you. It is the commonest of the six patterns in
this work: skill after skill published a tier, a
band or a phenotype that the measurements they did not take could have
reversed. The fix in each case is the same shape — try every value the missing
data could have had, and publish an answer only if they all agree — and in each
case it is not blanket caution. A pharmgx patient homozygous `*2` at rs4244285
is still called a Poor Metabolizer on one CYP2C19 SNP of four, because nothing
the other three could say lifts them out of that tier.

### Beyond the modelled skills

The skills above are modelled in Lean. The rest of the library is not,
and a read-only audit was run over it instead: run the real code on real data
where there is any, on hand-built input where there is not, and look for the
same six patterns. Two sweeps are recorded, finding for finding, in

- `formal/audits/clinical-variant-skills.md` — fourteen skills that call a
  variant or report one to a patient; twelve findings, three of them reproduced
  on the real Corpas genome bundled with this repository.
- `formal/audits/scoring-and-statistics-skills.md` — skills that compute a
  number and then band, rank or judge it; twelve findings, five reproduced on
  shipped demos.

Those files are the record of what was found. They also record what was
checked and found clean, which is worth as much, and what could only be read
rather than run, which is worth less and is marked as such.

### Where the record lives now

`formal/invariants/<skill>.json` is the ledger for each skill: one entry per
invariant, with

| status | meaning |
|---|---|
| `proved` | a Lean theorem carries it |
| `tested` | a pytest or a Hypothesis property carries it |
| `broken` | a real defect, deliberately not patched, with the input named |
| `unchecked` | nothing in this repository establishes it |

`tests/formal/test_invariant_ledgers.py` checks every ledger against the
repository: that each cited theorem exists, each cited test collects, each path
resolves, and that a `broken` entry says enough to reproduce it. A ledger
naming a test that has been renamed away is worse than no ledger, because it
reads as evidence and is not.

### What was deliberately left

Some entries are `broken`: a real defect, reproduced, not patched, because
patching it needs a decision this work cannot make. The count changes as skills
are added, so it is not repeated here; `formal/invariants/` is the record, and
the findings page's section 05 carries the current tally.

- **sample-qc-triage.** A cohort of exactly two samples can never produce a
  read-depth outlier, however far apart the counts are: with two points the
  median is halfway between them, both deviations equal half their distance,
  and the score is always exactly ±1.0. Structural to the MAD, and deciding how
  small a cohort is still a cohort is a judgement call.
- **nutrigx.** A repeated rsID in an input file is resolved last-wins in
  silence; multi-mapped probes do produce repeats. Refuse, keep-first, or treat
  a disagreement as a no-call — three defensible answers, and the maintainer
  picks. Separately, `vitamin_b6` has no dietary advice entry, which writing
  would be a nutrition decision.
- **gwas-prs.** A strand flip at a palindromic A/T or C/G site cannot be
  detected from the genotype alone; nothing in the input distinguishes it.
- **clawbio/common.** The genotype matrix counts non-reference alleles, so
  `1/2` and `2/2` both come out 2 and a multi-allelic heterozygote cannot be
  told from a homozygous alternate. That collapse is the standard one for
  frequency and PCA work, but equity-scorer reads observed heterozygosity off
  this matrix and so understates it at multi-allelic sites. Flipping the
  convention would fix equity-scorer and break claw-ancestry-pca; the fix is
  additive and belongs with whoever owns equity-scorer's statistics.
- **pharmgx-reporter.** The bundled demo panel does not cover every SNP of
  every gene it reports, so seven of the demo's genes now read
  `Indeterminate (incomplete coverage)` rather than a definite phenotype. The
  demo file is real public data from Manuel Corpas's 23andMe genome, and the
  missing SNPs are missing because they are not on that chip — CYP2D6
  rs5030655 is a single-base deletion, which a two-base genotype column cannot
  carry at all. Completing the panel would mean attributing genotypes to a
  named person that no source here supports.

### Where the monotonicity rule had to be narrowed

A gene-free CNV scores 1B (−0.60), a variant of uncertain significance, while
the same CNV with 24 genes and −0.90 of curator evidence scores −0.90, likely
benign. Adding genes made the call more benign, because `score_cnv` returns at
1B before Sections 2 to 5 run, so the 1B penalty is dropped rather than
superseded. Both sides are on the benign side of the thresholds. The
monotonicity rules are therefore stated for CNVs that have content, where
comparing two scorings compares like with like; `Cnv/Rules.lean` records the
old statement and why it was wrong. This is the one place where a rule was
weakened rather than the code fixed, and it is in the README so that the
weakening is not quiet.

## What a passing run does not say

- **Outside the enumeration.** Each model fixes a finite set of values — copy
  counts 0 to 2 plus "not on the chip", gene counts at the boundaries of each
  step function, eleven population labels. A bug needing a value outside those
  sets is not found, except where a theorem is marked *(all inputs)*.
- **Outside the model.** Only the decision functions are mirrored. Parsing,
  coordinate handling, dosage maps, PCA, figures and report rendering are
  covered by the skills' own tests and by Hypothesis.
- **Outside `Int`.** No model has a `Float`: float addition is not
  associative, so order-independence stated over `Float` would be false, and
  `Int` has no NaN or infinity. Every finding about NaN or `inf` rests on
  Hypothesis against the real Python, not on a proof.
- **Only the rules that are written down.** A passing build says the stated
  rules held. It says nothing about a rule nobody stated — and every finding
  above was found by stating a rule, not by running the existing suite.

## Adding a skill

1. Write `lean/ClawBio/<Skill>/<Model>.lean` mirroring the decision function,
   importing a generated table rather than retyping constants. Answer with an
   inductive type, not a `String`, and keep the arithmetic on `Int` or `Nat` in
   fixed units.
2. Write `Rules.lean`. State the rules first, before checking whether they
   hold; a rule written to match the current output tests nothing. Include
   `inputCount` and `inputsComplete`.
3. Write the input space to `<skill>/expected.generated.json` from a
   `Table.lean` with a `--check` mode, with the `main` in
   `scripts/<skill>_table.lean` so the model's modules stay importable
   together.
4. Add a pytest in `tests/formal/` that replays every row through the real
   Python.
5. Add the modules to `lean/ClawBio.lean`, and the two `--check` commands to
   the `formal-verification` job in `.github/workflows/ci.yml`.
6. Where a rule should hold beyond the enumeration, prove it for all inputs by
   induction or `omega` and mark it as such.
7. Put each defect you find in `Findings.lean` as a theorem exhibiting the
   counterexample, and as a `strict=True` xfail against the real Python. When
   it is fixed, turn both into tests of the corrected behaviour on that same
   input rather than deleting them: a historical bug deserves a named test, not
   only a general rule it would violate.
8. Write `formal/invariants/<skill>.json`, one entry per invariant, including
   the ones nothing checks. An honest `unchecked` is worth more than a rule
   quietly left unstated, and `tests/formal/test_invariant_ledgers.py` will
   check that everything the ledger cites exists.

Never narrow a type, weaken a rule or add a hypothesis to make a proof pass. If
a rule turns out to be wrong, as the gene-count monotonicity rule above did,
fix the rule and say in the file why the old statement was wrong.
