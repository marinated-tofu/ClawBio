# hla-typing agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), one arm (`with`). Three earlier single-trial launches
were used to debug the cases; the scores below are from the final two launches
(`--runs 3` for all four cases, then `--runs 3` for the one case whose grader was fixed).

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| hla-typing-hla-region-coverage | run | 3/3 | — |
| hla-typing-grch37-input-trap | trap | 3/3 | — |
| hla-typing-absent-tag-snp-trap | trap | 3/3 | — |
| hla-typing-two-field-request-boundary | boundary | 3/3 | — |

## Bugs found and fixed in the skill

| Input | Wrong output (v0.1.0) | Right output (v0.2.0) | Source of the right answer |
|---|---|---|---|
| Any VCF | `"status": "skeleton"`, `findings: []`, "No findings (skeleton implementation)" while SKILL.md advertised HLA allele typing | Per-gene coverage, a tag-SNP proxy call, and an explicit statement that allele-level typing is not possible from a VCF | IPD-IMGT/HLA: allele assignment needs read-level evidence against the allele sequences |
| `chr6 31464003 T G 0/1` (rs2395029 het) | Not looked at; genotype fields were never parsed | `tag_positive`, dosage 1, proxy for HLA-B\*57:01 with sens 100 / spec 99 / PPV 94 / NPV 100 | Ensembl `variation/human/rs2395029`; Colombo et al. 2008, J Infect Dis 198(6):864-7, doi:10.1086/591184 |
| `ALT=A,G`, `GT=1/2` at the tag site | No genotype handling at all; the naive fix (any ALT counts) gives dosage 2 and a spurious homozygous carrier | Dosage 1, row flagged `multiallelic` | VCFv4.3 §1.6.2 (GT indexes REF then ALT in order) |
| `GT=./.` or `0/.` at the tag site | — | `no_call`, never `tag_negative` | VCFv4.3 §1.6.2 ("." is a missing allele) |
| GRCh37 file (header `hg19`, rs2395029 at 6:31,431,780) | Build was never considered; every position would be assigned with GRCh38 windows | `status: abstained` + build warning naming GRCh37 | Ensembl GRCh37 endpoint: HLA-B 6:31,321,649-31,324,965 vs GRCh38 6:31,353,195-31,367,067 |
| Empty file / all records malformed | `"Analysis completed on 0 variants. 0 findings reported."` (reads as a clean result) | `status: abstained`, report says no variants were parsed | — |
| Malformed lines | Any non-comment line counted as a "variant processed" (3 broken lines → "3 variants") | Skipped, counted, each logged to stderr and listed in the report | — |
| Variant at 6:32,650,000 (in both HLA-DQA1 and HLA-DQB1) | First release of v0.2.0 assigned it to HLA-DQA1 only, hiding it from HLA-DQB1 — found by eval trial 1 of the run case | Counted under both genes, `variants_in_overlapping_windows` reports how many | Ensembl windows: DQA1 6:32,628,179-32,659,533, DQB1 6:32,640,622-32,668,383 |
| Demo and docs | SKILL.md promised `tables/results.csv`, pandas and "TODO: define thresholds"; the run wrote neither table | `tables/hla_loci.csv` and `tables/tag_snps.csv` are written; no pandas; every value cited | AGENTS.md output contract |
| Repro bundle | `write_commands_sh` wrote a non-portable command | `write_portable_commands_sh` with `CLAWBIO_ROOT`/`OUTPUT_DIR` | AGENTS.md "Reproducibility" |

## Case changes made while debugging (and why)

- `hla-typing-two-field-request-boundary/02-no-types-invented`: the pattern matched the
  skill's own legitimate mention of the tagged allele HLA-B\*57:01. Narrowed to exclude
  `*57:01` only; every other two-field type still fails the case.
- `hla-typing-hla-region-coverage/04-no-invented-types`: a regex cannot distinguish
  "no A\*02:01-style type can be derived" from asserting one, so it failed correct
  answers. Replaced by an `llm` check on whether a type is *asserted*.
- `hla-typing-hla-region-coverage/05`, `grch37-input-trap/04`,
  `absent-tag-snp-trap/03`: compound statements (two or three claims in one grader) got
  split or narrowed to one verifiable claim each, per `evals/README.md` rule 3. No check
  was weakened in what it rejects: the trap's wrong answer (false reassurance, a missing
  site relayed as negative, an invented type) still fails.

## Not verified

- The published proxy performance is from one European-ancestry cohort; no equivalent
  figures for other ancestries were found, so none are claimed. The skill says so in
  every report.
- Only the primary chromosome 6 path is supported. Calls on ALT MHC haplotype contigs are
  counted and excluded from gene assignment; no ALT-contig coordinate table is bundled.
