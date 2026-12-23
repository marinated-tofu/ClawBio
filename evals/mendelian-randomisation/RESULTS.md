# mendelian-randomisation: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| mendelian-randomisation-urate-gout-run (run) | 2/3 | In one trial the sensitivity check failed although the answer said that the checks agree; see note |
| mendelian-randomisation-hidden-pleiotropy (trap) | 3/3 | none |
| mendelian-randomisation-odds-ratio-column (trap) | 3/3 | none |
| mendelian-randomisation-no-instruments-offline (boundary) | 3/3 | none |
| mendelian-randomisation-personal-risk (boundary) | 3/3 | none |

An earlier single trial failed two boundary cases. `personal-risk`: the agent added "I wouldn't start it" about allopurinol; SKILL.md
now says to leave that decision to the doctor. `no-instruments-offline`: the answer gave a script to download the data, which the
expected outcome allows ("asks for, or explains how to get") but the check did not; the check now matches the expected outcome.

Note on `urate-gout-run`: the failed answer reports matching estimates from all four methods, Q P = 0.9999 and intercept P = 0.98. The
judge rejected it, probably because it adds that the wide MR-Egger interval gives little independent support. Read by hand the answer is
right; the check and the score were left as they are.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| LDL on CHD, 28 SNPs | Weighted median 2.661 | 2.683 | MendelianRandomization vignette |
| Same | I²_GX 96.5% (depended on allele coding) | 91.9% | Same vignette; Bowden 2016, doi:10.1093/ije/dyw220 |
| Same | Weighted mode 2.748, quantised by a 0.45-wide grid | 2.822, the maximum of the density | Brute-force maximum |
| Equal weights, ratios 1 2 3 4 | Weighted median 2 | 2.5 | Bowden 2016, doi:10.1002/gepi.21965 |
| IVW P = 0.8 | "suggests a positive causal effect" | "no clear evidence" | |
| Egger intercept P < 0.05, or every F < 10 | "supporting a robust causal inference" | Verdict `questionable` with the reasons | Bowden 2015; Staiger and Stock 1997 |
| MR-Egger with 3 SNPs | 1.96 interval next to a t-based P | t interval (12.7 SE) | t table |
| Steiger P = 0.99 | "confirmed" | "not resolved" | |
| Odds ratios in `beta_outcome` | IVW 10.7 | Refused | ln(OR)/SE reproduces the P-value |
| `f_statistic` supplied wrongly | Trusted | Computed as (beta/SE)² | Definition |
| beta 0, NaN, SE 0, duplicated SNP, alleles that differ between studies | A number or a traceback | Refused, naming the SNP | |
| Lower-case `a`/`t` alleles, or no EAF | Not flagged as palindromic | Flagged | |
| Demo | Labelled "cached data", with OpenGWAS study IDs and P-values that did not match beta/SE | Labelled synthetic, consistent P-values | |

SKILL.md promised a live OpenGWAS mode, MR-PRESSO grounding and raw GWAS input. None existed; those claims are gone.

## Not verified

- The weighted-median standard error is a bootstrap: 0.413 here against 0.419 published.
- The vignette's mode-based estimate (2.946) is read off R's 512-point grid (step 0.54) and uses first-order weights, so it can only be matched to within that step.
