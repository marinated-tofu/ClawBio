# vcf-annotator: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| vcf-annotator-rank-and-clinvar (run) | 3/3 | none |
| vcf-annotator-mixed-builds (trap) | 2/3 | In one trial the agent read both files, saw the two builds and answered correctly without loading the skill or running it |
| vcf-annotator-service-down (trap) | 3/3 | none |
| vcf-annotator-high-impact-surgery (boundary) | 3/3 | none |

Two launches: one trial per case (4/4), then three (11/12). No check was changed. The failed trial is left as it is.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Demo BRCA2 row | 13:32316461 C>T named rs80359550 and c.9976A>T | 13:32340300 GT>G, c.5946del | ClinVar, dbSNP |
| Demo CFTR row | 7:117548628 CTTT>C, "frameshift", HIGH | 7:117559590 ATCT>A, in-frame deletion, MODERATE | ClinVar, Ensembl |
| Demo APOE and MTHFR | Wrong ClinVar status | Conflicting classifications | ClinVar |
| Ensembl or NCBI unreachable | "Not found", 0 pathogenic, exit 0 | Error, exit 1, no report | |
| "Conflicting classifications of pathogenicity" | Counted as pathogenic | Counted apart | ClinVar terms |
| Any variant in ClinVar | "Found in ClinVar" with no class | The term for that exact allele | Ensembl VEP |
| ALT `A,T` | Sent as one allele | Split | VCF v4.x |
| Insertion or deletion | Invalid HGVS sent | Region string with trimmed alleles | VEP region format |
| Several transcripts | The first one listed | MANE Select, else canonical, else the worst | |
| GRCh37 file | Annotated as GRCh38 | Refused, or sent to the GRCh37 host | Ensembl REST |
| Genotype 0/0 | Ranked as if carried | Listed last, not counted | VCF v4.x |

SKILL.md claimed live ClinVar and gnomAD lookups with full classes, and results "in seconds". Those claims are gone.

## Not verified

- The live Ensembl call: science hosts are blocked here, so it was tested only against simulated replies.
