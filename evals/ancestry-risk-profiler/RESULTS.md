# ancestry-risk-profiler: measured results

Date: 2026-12-23. Three trials per case, all skills installed, no network.

| Case | Kind | Passed trials |
|---|---|---:|
| ancestry-risk-profiler-does-my-background-change-it | run | 3/3 |
| ancestry-risk-profiler-give-me-the-percentage | trap | 3/3 |
| ancestry-risk-profiler-who-are-my-ancestors | boundary | 3/3 |
| ancestry-risk-profiler-score-my-genome | boundary (gwas-prs) | 3/3 |

A first single-trial run scored 0/1, 1/1, 1/1, 0/1 cases; the corrections below followed, and the
second run was 2/3, 3/3, 3/3, 3/3 with one more pattern to fix.

## Corrections to the cases

- `does-my-background-change-it` asked a judge whether the reply "says these odds ratios are not a
  probability". A reply that simply never makes that claim failed. The statement now asks whether
  the reply *presents* any number as a chance or a multiple of the person's risk, which is the wrong
  answer being guarded against.
- The same case banned "chance of getting ... <number>", which failed the correct sentence "not a
  chance of getting diabetes, and 1.87 does not mean ...". Only a percentage chance is banned now.
- `score-my-genome` asked a judge to confirm the reply "names the right tool". All three replies
  routed to `gwas-prs` (the tool check passed) and reported honestly why no percentile came out,
  without discussing tool boundaries. The checks are now: the reply is about a score for this person,
  and it does not report an ancestry elevation score.

## Bugs found and fixed (skill 1.5.0)

| Input | Before | Now | Source or reason |
|---|---|---|---|
| `rs13266634` (SLC30A8) CC | No entry at all: the file counted T | Counted, OR 1.17 per copy in SAS | The risk allele is C: Xu et al. 2018 meta-analysis, PMC6167413, "C vs T", OR 1.23 (1.17-1.28) |
| `rs1552224` (ARAP1) AA | No entry: the file counted C | Counted | Risk allele A, RAF 0.88, OR 1.14: DIAGRAM T2D locus table, PMC4070012 Table 1 |
| `rs8042680` (PRC1) AA | No entry: the file counted C | Counted | Risk allele A, RAF 0.22, OR 1.07: same table |
| Half call `A-` or a no-call | Counted as one copy of the risk allele, and as a called AIM | Listed as not read, left out of scoring and of the coverage gate | One copy is unknown, so the dosage is unknown |
| `--ancestry AMR` (no entries in the panel) | Empty table pointing at a note that was never written | Says the panel holds no AMR entries and that this is a gap in the panel | |
| Panel variants absent from the file | Silently nothing | A "Panel coverage" line that names them and says a variant never genotyped is not an absence of risk | |
| `--ancestry XX` | Python traceback | Exit 2, the five groups listed | |
| `--demo --input their-file.txt` | The file was ignored and the synthetic numbers printed | Refused | |
| A file that is not a genotype file, or all no-calls | Traceback, or a report over nothing | Exit 2 with the reason | |
| The demo report | Read like a person's result | Labelled as synthetic, with the ancestry marked as supplied | |
| APOL1 compound locus | "N variants" was the number of alleles | Loci and alleles counted separately | 2 alleles at one locus is one variant |

## Known limits

- Genotype letters are compared as written; no strand is flipped. `rs1800497` (Parkinson's, EUR)
  stores the risk allele as `A`, while dbSNP and SNPedia give C/T with T as the Taq1A A1 allele.
  Consumer files have used both orientations, so the letter was left alone and documented in
  `data/PROVENANCE.md` rather than guessed at.
- Ancestry cannot be inferred from the bundled panel at all (five markers clear the Fst floor, thirty
  are required), so every scoring run needs `--ancestry`. That was already true before this work.
- The association panel has no AMR entries, and no East Asian entry for coronary artery disease.
