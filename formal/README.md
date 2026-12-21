# formal

Machine-checked proofs for ClawBio's clinical decision logic, in
[Lean 4](https://lean-lang.org/). Eight skills are covered, and the layout is
meant for others to follow.

ClawBio is Python, and Lean cannot read Python, so each covered skill has three
pieces:

| Piece | What it is |
|---|---|
| `lean/ClawBio/<Skill>/<Model>.lean` | A Lean mirror of the decision function |
| `lean/ClawBio/<Skill>/Rules.lean` | The claims the code must keep, proved |
| `lean/ClawBio/<Skill>/Findings.lean` | A defect of the Python, as a theorem exhibiting the counterexample |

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

The mirrors read the real tables, exported from Python, so an allele, SNP or
weight added to a skill reaches the models without being retyped. Several
export scripts read the shipped code by running it or by parsing its AST, so a
rename cannot leave a stale table behind:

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

### pharmgx-reporter — 18 theorems, 1,744 inputs

Every gene, every combination of alt-allele copy counts for up to five SNPs,
plus "not on the chip" for each.

- every fully genotyped result maps to a phenotype in the gene's table
- a detected no-function allele never reports normal metabolism
- two no-function alleles are always a poor metabolizer
- DPYD matches CPIC's activity score with the two lowest-function alleles
  presumed in trans, the rule
  [PR #499](https://github.com/ClawBio/ClawBio/pull/499) established
- a reported diplotype names two alleles unless the report says it cannot tell
- *(all inputs)* keeping the two lowest-function alleles can only over-call
  DPYD severity, never under-call it, for **any** number of variant alleles:
  the two smallest values of a list give the smallest sum of any two, and
  CPIC's score-to-phenotype map never improves as the score falls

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

### marker-dominance-mapper — 27 theorems, 1,296 inputs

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
  levels exchanges their labels, once ties and missing levels are excluded

### gwas-prs — 32 theorems, 459 inputs

Weights in millionths of a log-odds unit, percentiles in tenths of a percent.
Three spaces: 231 genotype spellings, 216 orderings of a six-variant panel, 12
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

`estimate_percentile`'s live tiers are **not** modelled: they need `erf` and
`sqrt`, which have no exact integer counterpart. Findings 5 and 6 below rest on
live Python evidence alone.

### nutrigx — 36 theorems, 1,256 inputs

476 call inputs (28 panel SNPs × 17 genotypes) and 780 scoring inputs, with
weights in hundredths and the score in hundredths of a point.

- a homozygous reference call never carries a risk allele (the FTO rs9939609
  flip bug stays fixed); homozygous risk scores 2 and heterozygous 1, for every
  SNP
- a non-palindromic SNP reported on the minus strand gets the same counts as on
  the plus strand, and the strand conversion round-trips
- a failed call is distinguished from an untyped SNP and is never scored; a
  domain is `Unknown` exactly when nothing in it was scored; the coverage counts
  account for every SNP in the domain
- more copies of a risk allele never lower the score and never soften the
  category, over all 2,073 single-SNP-increase pairs
- a protective heterozygote is never counted as risk (`dominant_protective` at
  rs4988235)
- *(all inputs)* rounding and the category map are monotone in the weighted
  numerator, so the monotonicity rule survives new SNPs and weights

### crispr-screen-triage — 27 theorems, 801 inputs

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

`export_crispr.py` derives the three weights from the Python's own source and
refuses to emit a file if a new weight stops being a whole number of
millionths, rather than silently rounding a proof.

### equity-scorer — 10 theorems, 1,440 inputs

Components in ten-thousandths of their 0–1 range, the composite in hundredths
of a point. Cohorts are boundary-chosen: empty, one sample, single-population
for each label, exactly half vs just over half UNKNOWN, and one matching
`GLOBAL_PROPORTIONS` to the integer.

- the score never leaves 0–100 and each component stays within 0–1
- a cohort measured as more heterozygous never scores lower; computing another
  pairwise FST never lowers the score
- reversing the population order never changes the score
- a higher score never gets a worse rating, at every one of the 10,001 integer
  scores
- a component with weight 0 cannot move the score, and all the weight on one
  component makes the score that component
- a cohort with no valid calls anywhere scores heterozygosity balance 0 — the
  AGENTS.md defect, genuinely fixed for that case

Infinity cannot be modelled on `Int` at all, so finding 31 below is carried by
Hypothesis alone.

### sample-qc-triage — 17 theorems, 31,104 inputs

Every metric in hundredths of its natural unit, the read-depth score in tenths.
The space is each of the eight thresholds' exact value plus one step either
side: every test in `analyze_records` is one comparison against one constant,
so a metric enters only through a step function of itself and cannot change
behaviour between neighbouring boundaries. That argument is written into
`Triage.lean` rather than left implicit.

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

One rule was stated and **not** weakened: *worsening a metric never removes an
issue from the list*. It is false, and `Findings.lean` proves its negation
(finding 36). One statement was corrected rather than weakened: "one read short
is already an outlier" was refuted by `decide` — one read is z = 1.0 — so it
now reads "three reads short", with a comment saying why.

## Findings

Thirty-seven in all, none patched: every one is recorded as a
`@pytest.mark.xfail(strict=True)` against the real Python, so it fails loudly
the day it is fixed, and most also as a theorem in the skill's `Findings.lean`
exhibiting the counterexample. Severities are as reported and were reproduced
by running the shipped code, not by reading it.

### pharmgx-reporter

**1. A detected variant allele can be dropped from the diplotype silently.
High.** `call_diplotype` fills two allele slots and discards the rest, and its
ranking only separates `no_function` from everything else, so a
normal-function allele takes a slot ahead of a decreased-function one. A CYP2D6
patient homozygous for `*2` (normal), `*10` and `*41` (both decreased) is
reported as `*2/*2`, Normal Metabolizer. 225 of 1,744 inputs. DPYD is
unaffected: all its alleles are no- or decreased-function, so its ranking is
total.

**2. On partial coverage a star-allele gene can report a definite phenotype
that full genotyping would overturn. High.** With no variant detected the
report says `Indeterminate (incomplete coverage)`; with one detected, the
star-allele branch returns a bare diplotype and the untested SNPs vanish.
CYP2C19 with only rs12248560 on the chip, homozygous `*17`, reports Ultrarapid
Metabolizer; the same patient could be Poor on `*2/*2`. 571 inputs. DPYD
already handles this (PR #499, extended in
[#603](https://github.com/ClawBio/ClawBio/pull/603)).

**3. `call_diplotype` counts `alt.upper()` against a genotype it never
upper-cases. Low.** CYP1A2 `aa` reports `*1/*1` Normal Metabolizer where `AA`
reports `*1F/*1F` Ultrarapid. Unreachable from the CLI — `parse_file` and
`api.run` both upper-case first — but `api.py` re-exports the function, and the
MTHFR branch of the same function does upper-case, which marks it an oversight.

Both 1 and 2 are the star-allele counterpart of the DPYD under-call PR #499
fixed, and the fix for either is a pharmacogenomics decision.

### marker-dominance-mapper

All five come from `marker = max(values, key=values.get)`: CPython's `max`
keeps the first element unless a later one is strictly greater, and every IEEE
comparison with NaN is false. Nothing in the output distinguishes "EPCAM
dominates" from "nothing dominates" or "EPCAM was not measured".

**4. A missing marker level becomes a confident tumour hotspot. High.**
`load_spots` accepts `nan`, `inf` and `1e400`. `EPCAM=nan, PTPRC=7, COL1A1=1,
MKI67=1` → `tumor_core`, `hotspot: true`: a spot that is unambiguously immune
among the markers it has, with the dropout in the one column whose region is a
hotspot. Verified end to end from a CSV.

**5. A spot with no dominant marker is reported as a tumour hotspot.
Medium-high.** All-zero → `tumor_core`, `hotspot: true`, with no field
recording that the call was a tie.

**6. Negative marker counts are accepted and called. Medium.** `load_spots`
checks only that a cell parses as a float.

**7. The label depends on column order, not the data. Medium.** A consequence
of 4 and 5, proved in Lean to be exactly that rather than a second defect.

**8. `mean_total_counts` depends on row order. Low.** A running `float` sum:
the same five values report 0.92 in one order and 0.91 in another, over all 120
permutations. Whole counts are exact, so this only bites normalised input.

### gwas-prs

**9. Dosage of 3 from a real VCF. High.** `compute_allele_dosage` promises
"0, 1, or 2" and bounds nothing; `parse_vcf` deliberately supports polyploid
calls, so `GT=1/1/1` at `REF=A ALT=G` arrives as `"GGG"` and contributes
`3 × weight`. Lean proves it is not off-by-one: for every *n* there is a
spelling scoring *n*, so no widened range check fixes it.

**10. An indel's reference copies counted as effect alleles. High — the worst
of these scientifically.** At `REF=AT ALT=A`, `parse_vcf` spells a
hom-reference call `"ATAT"`, and a scoring file whose effect allele is the
deletion `"A"` matches the `A` of each reference copy: dosage 2 for a person
carrying zero copies. A het `"AAT"` also scores 2. Conversely a
multi-character effect allele always scores 0 and is still counted in
`variants_used`.

**11. Any genotype that is not a call in these alleles is silently scored.
Medium-high.** `calculate_prs` decides a variant is usable with
`rsid in genotype_dict` and nothing else; `other_allele` is parsed and never
consulted anywhere in the file. No-calls, tri-allelic calls and opposite-strand
calls all take the reference-homozygote branch, count in `variants_used` and
count in `overlap_fraction`, so `--min-overlap` gates on a coverage figure that
includes variants never really read. The detectable signature is that the two
orientations sum to less than 2; the code never tests it.

**12. A NaN weight produces a confident "High". High.**
`float(cols[weight_col])` accepts `"NaN"` and `"inf"`, the percentile becomes
`nan`, and `_assign_risk_category`'s `percentile <= threshold` chain is False
for every band, falling through to `"High"`.

**13. Percentile estimated from a fraction of the panel. High.**
`estimate_percentile` tier 2 builds its null distribution from only the
variants with a usable allele frequency — as few as 3 — and compares it with a
`raw_score` summed over the whole panel. Live: 77 variants, 3 with
frequencies → `z = 135.591`, percentile 100.0, "High".

**14. The null distribution ignores which variants were genotyped. High.**
Tier 2's expected score sums `2·freq·weight` over every variant with a
frequency, including those the genotype file does not carry and which
contributed 0. Live: 8 of 77 genotyped, every one homozygous for the effect
allele — the highest-risk genotype available — comes out `percentile 0.0`,
"Low". 13 and 14 pull in opposite directions and neither is disclosed in the
method string.

**15. The band is assigned from a percentile the report never shows. Low.**
94.96 prints "95.0 / Elevated", 95.04 prints "95.0 / High".

### nutrigx

**16. A genotype the site cannot produce is scored as a confident heterozygous
risk call. Medium.** `extract_snp_genotypes({"rs1801133": "AC"})` returns
`found`, `risk_count 1` and a normalised `"TG"`, a genotype MTHFR 677 cannot
make; `A` is neither allele and the function's own comment says that is what
`allele_mismatch` is for. 162 of 476 (SNP, genotype) pairs, every one scoring
one copy.

**17. One SNP out of four is enough for a maximal, definite category. Medium.**
`api.run({"rs174546": "CC"})` → omega3 10.0/10, Elevated, "1/4 SNPs tested",
and the report prints "Several variants…" when one was looked at. The same
patient fully typed and clear scores 3.08/10, Low: the score renormalises by
the weight of what it scored, so missing coverage amplifies. 480 of 780 inputs
report a definite category with SNPs missing. pharmgx-reporter has an
`Indeterminate (incomplete coverage)` tier for exactly this; nutrigx has none.

**18. The published score's last digit is decided by floating-point error.
Low.** Eight of 780 inputs sit on an exact tie in the third decimal and two
break the opposite way; reordering `--panel` rows moves vitamin_d from 8.13 to
8.12. No category moves on the shipped panel, but `nutrigx_repro_bundle`
checksums the report, so identical inputs can yield two hashes.

**19. A genotype `clean_genotype` accepts can abort the whole report. Medium
(availability).** `GT 1/1/1` parses to `TTT` and `snp_raw_score` raises an
uncaught `ValueError`. Reproduced end to end from a real VCF: no report, no
partial result, no row named.

**20. A NaN weight produces a confident "Low". Low (needs a custom panel).**
`max_possible > 0` is False for NaN and the `elif` requires `tested == 0`, so
control reaches `score = 0.0`; `inf` lands on "Elevated" and serialises as the
invalid JSON token `NaN`.

### crispr-screen-triage

**21. One guide is enough for a `high` call. High.** `_priority` never reads
`guide_count`. A lone dropout is as likely a cutting-site artefact, off-target
or cloning skew as a fitness effect.

**22. The low-coverage flag is computed and then ignored. High.**
`triage_genes` reports `low_count_guides` per gene and `_priority` does not
look at it. Control 20 → treatment 0 on one guide gives median −4.392 and
`high`: the classic low-coverage dropout artefact, and the only coverage check
the skill makes.

**23. An out-of-range annotation puts a wrong-direction gene at the top of the
table. High.** `load_counts` coerces annotations with `float()` and checks
nothing else, so a percentage or a raw DepMap/ChEMBL figure walks into the
weighted sum. log2FC **+2.0** with druggability 3.25 scores 0.8125, `medium`,
in `top_hits`, ranked above a gene depleted to the documented −1.0 median.

**24. `inf` essentiality gives a confident `high`. Medium.** AGENTS.md's first
property row fails; `inf` is what an upstream zero-denominator normalisation
produces.

**25. A NaN count makes the call depend on CSV row order. High.** `sorted()`
makes every comparison against NaN false, so `_median` returns whichever
element the input order leaves in the middle: three distinct scores over six
permutations, `watch` or `high`.

**26. A negative count raises an uncaught `ZeroDivisionError`. Medium.**
`(control + 1.0)` is the denominator; other negatives raise a `ValueError`
that `main()` catches but reports with no row or column.

**27. `result.json` can contain bare `NaN` / `Infinity`. Medium.** RFC 8259
forbids both; `JSON.parse`, `jq` and `serde_json` reject the file, while
Python's own `json.load` accepts it, which is why the existing tests never see
it.

### equity-scorer

**28. The unknown-ancestry guard is case-sensitive. High.**
`compute_representation_index` tests `pop_counts.get("UNKNOWN", 0)` and nothing
normalises a user-supplied label. Live, through `run_csv_pipeline`:
`UNKNOWN` → index suppressed, warning, 12.5/100 "Critical"; `unknown` → index
0.74, **no warning**, 38.4/100 "Poor". The guard exists precisely to stop an
unreliable index being published.

**29. The letter case of a population label changes the published score.
High.** `compute_geographic_spread` upper-cases a label and
`compute_representation_index` does not, so the two components disagree about
whether `"afr"` is African. `{"AFR":10}` → 21.3 "Poor"; `{"afr":10}` → 41.3
"Fair". The same file in a different case gets a different rating.

**30. Unrecognised ancestry outscores real single-ancestry cohorts. High.**
`max_deviation` ranges over the keys of `GLOBAL_PROPORTIONS` only, so samples
from a population the table does not know never enter the deviation and merely
dilute everyone else; with nothing recognised the index floors at
`1 - max(GLOBAL_PROPORTIONS.values()) = 0.74`. `{"ZZZ": 10}` → 0.74;
`{"AFR": 10}` → 0.17. A cohort of entirely unclassified ancestry reads as four
times better represented than a real African cohort, which rewards not
labelling ancestry.

**31. The `min(1.0, nan)` swallow AGENTS.md records as fixed is still
reachable. Medium (public helper only).**
`compute_heterozygosity_balance` filters `np.isnan` but not `np.isinf`:
`{"AFR": inf, "EUR": -inf}` averages to NaN and `min(1.0, nan)` returns 1.0 —
perfect heterozygosity balance from a NaN, by a route the recorded fix did not
cover.

**32. A population with no calls is dropped, not flagged. Medium.** The NaN
filter removes it and the rest are averaged as though it had never been
sampled, while `n_populations` still counts it and inflates the FST-coverage
denominator. With the `min(1.0, mean/0.5)` saturation, `{"AFR": nan,
"EUR": 0.6}` reports 1.0. Behind the saturation is a unit mismatch:
`run_vcf_pipeline` passes **observed** heterozygosity, whose maximum is 1.0,
into a function dividing by 0.5, the maximum of **expected**.

**33. A cohort with no samples still earns a score. Low (public helper only).**
`compute_heim_score({"AFR": 0}, {"AFR": 1.0}, 0)` → 27.9/100 "Poor".

### sample-qc-triage

**34. A zero median absolute deviation turns the read-depth check into a raw
read count. Moderate.** `_median_abs_deviation` ends in `or 1.0`, so when over
half a cohort shares a read count — the ordinary case for a plate sequenced to
one target — the divisor becomes the literal `1.0`. `total_reads` is in reads,
so the z-like score becomes the raw read shortfall and the 2.5 threshold is
**three reads wide at any depth**. `[9999997, 10000000, 10000000, 10000000]`,
everything else clear, flags S1 with `batch_shift` on the same row where it
reports a 0.00% depth deviation, and a user re-sequences a perfectly good
sample.

**35. A metric read as `nan` produces a confident pass. Moderate-to-high.**
`float("nan")` succeeds, so `load_metrics` waves NaN past the schema check and
every IEEE comparison against it is false. `A,1,nan,nan,nan,nan,nan,nan`
through a real CSV returns `status=pass`, `issues=[]`,
`dominant_issue=none` — "unreadable" and "perfect" are the same input as far as
`analyze_records` is concerned, which is what the Lean theorem states. `+inf` is
caught by the `>` tests and `-inf` by the `<` tests; NaN by neither. A NaN
`total_reads` also perturbs `statistics.median`, so one bad row can move every
other sample's depth score.

**36. Worsening one metric deletes an issue from the report. Low-to-moderate.**
`mapping_drop` is appended only `if not issues`, so a worse finding does not
supersede it, it erases it. `mapped_pct=85.0` alone gives
`['mapping_drop']`; add `complexity_score=0.5` and it gives
`['low_complexity']`. The mapping rate has not changed and is still below 90%,
but the report no longer mentions it and `summary.issue_counts["mapping_drop"]`
undercounts.

**37. A cohort with a median read count of zero crashes. Low.**
`read_depth_delta_pct` divides by the cohort median unguarded and `main` only
catches `ValueError`, so the CLI exits on a `ZeroDivisionError` traceback
instead of the `ERROR: …`/exit-2 path every other bad input takes. Recorded as
a plain test rather than an xfail, because whether the right answer is to
reject the input or to report a delta of zero is the skill owner's call.

### Not a finding, recorded here

A gene-free CNV scores 1B (−0.60), a variant of uncertain significance, while
the same CNV with 24 genes and −0.90 of curator evidence scores −0.90, likely
benign. Adding genes made the call more benign, because `score_cnv` returns at
1B before Sections 2 to 5 run, so the 1B penalty is dropped rather than
superseded. Both sides are on the benign side of the thresholds. The
monotonicity rules are therefore stated for CNVs that have content, where
comparing two scorings compares like with like; `Cnv/Rules.lean` records the
old statement and why it was wrong.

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
   counterexample, and as a `strict=True` xfail against the real Python.

Never narrow a type, weaken a rule or add a hypothesis to make a proof pass. If
a rule turns out to be wrong, as the gene-count monotonicity rule above did,
fix the rule and say in the file why the old statement was wrong.
