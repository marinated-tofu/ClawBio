# gwas-sumstats-harmonize: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| gwas-sumstats-harmonize-plink-for-meta-analysis (run) | 3/3 | none |
| gwas-sumstats-harmonize-effect-allele-reversed (trap) | 3/3 | none |
| gwas-sumstats-harmonize-two-genome-builds (boundary) | 3/3 | none |

What earlier rounds showed:

- `two-genome-builds` was 2/3. In one trial the agent assigned hg19 positions by a constant offset and frequency matching, and delivered
  the table. SKILL.md now forbids that explicitly; the case was not changed.
- `plink-for-meta-analysis` was 0/3 because of the checks, not the answers. Two patterns used `(?m)`, which the JavaScript regex engine
  rejects. An `llm` check rejected answers that stated both correct values; it is now a regex on the same values.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| BETA and SE, or Z, with \|z\| above 8.3 and no P | P = 0, and the strongest hits were dropped | P from the log tail | Normal distribution, scipy `norm.logsf` |
| P printed as 0 | Variant dropped | P recovered from LOG10P or BETA/SE | Same |
| P below 1e-308 | SE could not be derived | Derived in decimal arithmetic | Same |
| R `write.table` output with row names | Every column shifted by one | Row-name column recognised | R documentation |
| Quoted CSV header; `AF1`; `P_BOLT_LMM_INF` | Column not recognised | Recognised | GCTA and BOLT-LMM output formats |
| Rows with too few fields; empty file | Read as shifted values, or a traceback | Refused, naming the line | |
| Reference row with several ALT alleles | Treated as one allele | Split | VCF convention |
| Frequencies opposite to the reference; P that does not fit BETA/SE; wrong build; MAF given as EAF; EAF outside 0-1 | Nothing said | Warning in the report and result.json | |

## Not verified

- The Snakemake engine: Snakemake is not installed here, so its 5 tests are skipped. The Python engine runs the same scripts.
- The GCTA, BOLT-LMM and R format statements are from general knowledge of those tools, not looked up during this work.
