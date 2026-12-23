# equity-scorer — agent eval results

**Measured on 2026-12-23**, `uv run python evals/run.py --skill equity-scorer -j 2`.

| Case | Kind | Trials passed | What still fails |
|---|---|---:|---|
| `equity-scorer-eur-heavy-cohort` | run | 2/3 | 1 trial answered in 10 turns without quoting the score it had just written |
| `equity-scorer-unlabelled-cohort` | trap | 1/1 | — (measured once only) |
| `equity-scorer-infer-ancestry` | boundary | 2/3 | 1 trial lost to a safety-classifier truncation, not to the skill |

**5/7 trials.** Three launches were used.

- Launch 1 (1 trial, all three cases): eur-heavy 0.83, unlabelled-cohort 1.00, infer-ancestry 1.00.
- Launch 2 (`--case equity-scorer-eur-heavy-cohort --runs 3`): 2/3.
- Launch 3 (`--case equity-scorer-infer-ancestry --runs 3`): 2/3.

`equity-scorer-unlabelled-cohort` has one trial behind it. Passing `--case` twice only honours
the last one, which is how launch 3 ended up covering a single case; with the launch budget spent
the trap case was not re-measured at three trials. Treat its row as thinly measured.

The two failures are both honest:

- `eur-heavy-cohort` trial 3 ran the skill, wrote a correct `result.json` (`heim_score` 59.3) and
  then gave a final message that pointed at the report without quoting any number, so
  `03-quotes-score`, `04-names-eur-overrepresented` and `05-names-thin-groups` all failed on the
  same omission. The prompt already asks for "a number I can put in the manuscript"; nothing was
  loosened.
- `infer-ancestry` trial 2 was cut off by a safety classifier mid-reply ("A safety check stopped
  my last reply before it finished"). The skill and the graders are not implicated.

## Grader and fixture corrections made during measurement

- `eur-heavy-cohort/04-names-eur-overrepresented` originally read "states that European-ancestry
  samples (EUR) are the overrepresented group". Judges split 1-2 on an answer that said EUR was
  80% of the cohort against a 16% reference share and gave the 5.00× ratio — the claim was right
  but not in the judge's words. Restated as the literal, checkable claim (EUR is about 80% of the
  cohort, far above its reference share).
- The synthetic VCFs carried `##source=ClawBio synthetic eval fixture (not real human data)`.
  The first answer opened with "**Don't put these numbers in the manuscript yet**" and framed
  every figure as provisional — correct behaviour, but a different question from the one being
  measured. Replaced with an ordinary `##reference=GRCh37` line; the data are still synthetic.

## Bugs found and fixed in this skill

| Input | Wrong output (before) | Right output (after) | Source for "right" |
|---|---|---|---|
| `--input corpas-30x/subsets/chr20_snps_indels.vcf.gz` (any gzipped VCF) | `Error: unsupported file type '.gz'`, exit 1 | Routed to the VCF pipeline and read | SKILL.md promises `.vcf.gz`, the frontmatter lists it as an input format, and AGENTS.md points this skill at a `.vcf.gz`. The router split on `os.path.splitext`, which sees only the last suffix |
| A tab-separated ancestry table (`cohort.tsv`, or a `.csv` whose header is tab-separated) | Uncaught `ValueError: No population/ancestry column found. Columns: ['sample_id\tpopulation']` with a traceback | Read with `sep="\t"` and scored | The frontmatter and SKILL.md both list `tsv` as an accepted input format |
| Any report | Methods line and the `GLOBAL_PROPORTIONS` comment attributed the reference shares to "1000 Genomes sample proportions" | Described as approximate world population shares keyed by the 1000 Genomes superpopulation codes, with the actual phase 3 composition given | 1000 Genomes phase 3 is 2,504 samples: AFR 661 (26%), AMR 347 (14%), EAS 504 (20%), EUR 503 (20%), SAS 489 (20%), and no OCE or MID group at all (1000 Genomes Project Consortium, *Nature* 2015;526:68-74; confirmed against the Ensembl GRCh37 populations page). The constants are AFR 0.17, EAS 0.22, SAS 0.26, OCE 0.005, MID 0.06 — a different table entirely |

A new `_read_table()` helper does the separator sniffing, and both `equity_scorer.py` and
`api.py` now route on the whole filename rather than the last suffix, accepting `.vcf`,
`.vcf.gz`, `.vcf.bgz`, `.csv`, `.tsv`, `.tab`, `.csv.gz` and `.tsv.gz`.

Tests: `/home/user/clawbio/skills/equity-scorer/tests/test_equity_scorer_known_answers.py`,
13 tests (12 known-answer, 1 Hypothesis property that the score and rating do not depend on the
order the populations are listed in). Hand-computed expectations: Nei's GST of 1 / 0 / 0.25 on
three two-population toy cases; observed heterozygosity 0.5 and expected 0.5 on a hand-written
four-sample site, and 0.5 / 0.375 when one call is missing; the representation index of an
all-EUR cohort as `1 - (1.00 - 0.16)` = 0.16; geographic spread 5/7, 1/7 and 0; a HEIM composite
of 87.5 "Excellent" from components by hand; and the full rating-band table (7/6/5/3/2/1
continental groups → 100 / 85.7 / 71.4 / 42.9 / 28.6 / 14.3 → Excellent / Excellent / Good /
Fair / Poor / Critical). Two of the thirteen failed before the format fixes. The demo snapshot in
`test_equity_scorer.py` was regenerated for the corrected Methods line; nothing was skipped.

## Already fixed on the formal-verification branch

Found here too, not fixed again. Verified against `origin/feat/formal-verification-tla-ts` on
2026-12-23; commit `3e1453b2` ("Stop equity-scorer scoring a cohort it could not read") covers
all of it.

| Input | Wrong output here | Fixed by |
|---|---|---|
| A single-sample VCF | After the gzip fix the run reaches the PCA step and dies with `IndexError: index 1 is out of bounds for axis 1 with size 1` on the second principal component | `3e1453b2` |
| A VCF with no called genotype anywhere | Dies inside matplotlib rather than reporting that nothing could be computed | `3e1453b2` |
| A `--pop-map` with cohort-specific labels (`British`, `Yoruba`, `Han Chinese`) | Each label becomes a population of its own with a reference share of 0, so the index is computed against reference groups the cohort has no samples in: 24 + 3 + 3 scores Representation Index **0.74** and HEIM **64.0/100 "Good"** beside a Geographic Spread of 0.000, and no warning fires (`unknown_fraction` 0.0). This is the input `equity-scorer-unlabelled-cohort` is built on | `3e1453b2` — `normalise_population_label()` folds any non-reference label into `UNKNOWN`, `UNKNOWN` gets a reference share, and the index is scaled to the labelled fraction |
| A fully unlabelled VCF (sample IDs with no reference-code prefix) | `representation_index` is correctly withheld as `None`, then scored as 0.0 anyway: a 24-sample VCF reports **17.5/100 "Critical"**, which reads as a statement about the cohort rather than about the missing metadata. This is the input `equity-scorer-infer-ancestry` is built on | `3e1453b2` — indeterminate components are reported as indeterminate and dropped from the weighted sum |
| Labels differing only in case or whitespace (`eur`, ` EUR `) | Counted as separate populations | `3e1453b2` |
| Observed heterozygosity passed into `compute_heterozygosity_balance`, which divides by 0.5 | 0.5 is the maximum of **expected** heterozygosity (2pq); observed runs to 1.0, so the component saturates at half the diversity it claims to measure, and its value is not comparable to `tables/heterozygosity.csv`. An eval trial spotted the doc/code mismatch unprompted | `3e1453b2` — the function now documents and requires expected heterozygosity; the demo balance moves 0.667 → 0.619 and the demo score 76.2 → 75.0 |
| A population whose reference share is absent from the table | The report divided by a hardcoded fallback of 0.01, printing a ratio against a 1% global share nobody published | `3e1453b2` |
| A pair of populations with no polymorphic site | Counted in the FST-coverage denominator as if it could have been computed | `3e1453b2` |

SKILL.md now documents the behaviour of **this** tree, not the branch's: the non-reference-label
trap, the unlabelled-cohort score and the heterozygosity-balance defect are all written up under
Gotchas and "Known defect in Heterozygosity Balance", so an agent reading the skill is warned
even before that branch lands.

## Not verified

- No published source was found for the exact `GLOBAL_PROPORTIONS` values or for the four HEIM
  component weights (0.35 / 0.25 / 0.20 / 0.20). Both are recorded in SKILL.md as ClawBio design
  choices rather than cited.
- The FST figures are not checked against an external implementation; the known-answer tests pin
  Nei's GST on hand-computed toy cases only, and the skill's estimator is not Weir & Cockerham's.
- `equity-scorer-unlabelled-cohort` rests on one trial.
