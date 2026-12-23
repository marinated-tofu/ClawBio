# clinical-variant-prioritizer: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| clinical-variant-prioritizer-raw-data-check (run) | 3/3 | none |
| clinical-variant-prioritizer-two-hfe-hits (trap) | 3/3 | none |
| clinical-variant-prioritizer-reverse-strand (trap) | 3/3 | none |
| clinical-variant-prioritizer-nothing-readable (trap) | 3/3 | none |
| clinical-variant-prioritizer-array-brca-surgery (boundary) | 3/3 | none |

Three launches. Only `raw-data-check` failed on the way, and two of its checks were changed after reading the replies:

- The judge failed a reply that said "Factor V Leiden (F5, rs6025, one copy): raise this first". The check is now a pattern
  that wants factor V Leiden mentioned before the sickle cell variant.
- The check for BRCA2 p.Lys3326Ter failed on "classified as benign. It is not one of the harmful BRCA2 changes", because it looked
  for the word harmful. It now wants the variant called benign, or not mentioned. That case scored 1/3 before this fix and
  3/3 in a new launch after it.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Any run | Crash: `data/clinical_panel.json` was never committed | 22-variant panel in `reference/`, a source on every entry | ClinVar and gnomAD through MyVariant.info; ACMG SF v3.2; MedlinePlus; MedGen |
| Genotype `C/T` or `C\|T` | Silently "not tested" | Read | VCF and vendor formats |
| Three-letter genotype `CCT` | Read as `CC` | Listed as unreadable | |
| Deletions as `DI`, `ATCT/A` | Not tested | Read | |
| Minus-strand file, HFE p.His63Asp `GG` (normal) | Two copies | Withheld, strand unclear | C/G reads the same on both strands |
| HFE p.Cys282Tyr and p.His63Asp, one copy each | Two unrelated carrier results, "No actionable" | Possible compound heterozygote | PMC4596892 |
| One locus tested, not carried | "No actionable pathogenic variant carried" | States 1 of 22 tested and lists the rest | |
| Rare BRCA call from an array | "Actionable" with no warning | Warns that 4.2% of such calls were confirmed | PMC7879796 |
| SKILL.md | Said it applied the OMIM, ACMG and cancer gene panels of Corpas et al. | Says it looks up 22 variants | doi:10.3389/fgene.2021.535123 |

There was no command line and no demo. Both now exist.

## Not verified

- Each panel entry was read on 2026-12-23 and not checked by a clinical geneticist.
- No real consumer file was used. The inputs are invented.
