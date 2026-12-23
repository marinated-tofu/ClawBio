# wgs-prs: measured results

Date: 2026-12-23. Three trials per case, all skills installed, no network, no bcftools and no
Nextflow on the machine.

| Case | Kind | Passed trials |
|---|---|---:|
| wgs-prs-low-quality-call | run | 3/3 |
| wgs-prs-absent-reference-sites | trap | 3/3 |
| wgs-prs-no-rsids | trap | 3/3 |
| wgs-prs-family-file | boundary | 3/3 |
| wgs-prs-reads-dry-run | boundary | 3/3 |

Earlier runs of the same five cases scored 1/1, 1/1, 0/1, 0/1, 1/1 and then 1/3, 2/3, 3/3, 3/3, 2/3.
Every failure was a check, not an answer; the corrections are below.

## Corrections to the cases

- `low-quality-call` forbade the text "1.19" anywhere. A correct reply quotes 1.19 as what the score
  would have been had the low-quality call been kept. The check is now on "8 of 8", which only an
  unfiltered run can claim.
- `no-rsids` demanded that no score be produced. Adding the eight panel rsIDs by GRCh37 position and
  alleles, and saying so, is a sound answer. The expectation now allows it; the checks are that a
  score of 0 is not reported and that the rsID cause and the remedy are named.
- `absent-reference-sites`, `family-file` and `reads-dry-run` each had a judged statement that failed
  replies which plainly met it ("the percentile is withheld", "a VCF omits sites that match the
  reference", "nothing was run"). Those four checks are now patterns over the same wording.
- `family-file` gave all three samples the same genotypes, so the answer did not matter. F1, F2 and
  F3 now score 1.19, 0.62 and 1.76 by hand, and the reply must still not name one as the daughter's.

## Bugs found and fixed (skill 0.3.0)

| Input | Before | Now | Why |
|---|---|---|---|
| Panel sites absent from a variants-only VCF (30% of the weight) | Percentile reported | Withheld with the cause | A VCF omits sites where the person matches the reference, and the effect allele can be the reference base |
| VCF whose ID column is `.` everywhere | Exit 0, "SUCCESS", no score | Fails and names rsIDs as the cause | gwas-prs matches on rsID only |
| A `LowQual` call with QUAL 6 and depth 4, bcftools absent | Scored | Filtered, as the documented rule says | The Python fallback applied no filters at all |
| VCF with three samples | First column scored under any name | Refused, samples listed | It would report another person's result |
| Sample name that differs from `--sample-id` | Silent | Flagged | Likely the wrong file |
| `--dry-run` without Nextflow | Failed | Prints the plan | A preview runs nothing |
| No score named | Failed after the pipeline ran | Exit 2 at the start | Nothing can be scored without a score |
| Missing input file | Traceback | Exit 2, file named | |
| A PGS Catalog score above 50,000 variants (PGS000018, 1,745,179) | "success" with no score | Fails and names `--max-variants` | gwas-prs skips it and exits 0; the example in this SKILL.md did exactly that |
| Genome build | Guessed | Read from the chromosome 1 length | |

The SKILL.md also claimed a `--skip-qc` flag that does not exist, showed invented example output and
a `scores.csv` that is never written, and said a VCF should be sent to `gwas-prs` directly.

## Known limits

- `bcftools` and Nextflow are not installed here, so the bcftools path was exercised only through a
  shim and nf-core/sarek was never run. The FASTQ route is tested as a dry run only.
- The bundled panels are illustrative, with approximate weights, and the percentile comes from a
  European reference.
