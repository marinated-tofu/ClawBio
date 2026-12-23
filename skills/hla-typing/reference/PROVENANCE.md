# Reference data provenance — hla-typing

## hla_gene_windows.tsv

Gene start/end for seven classical HLA genes on the primary chromosome 6 path, for
both supported builds. Retrieved 2026-12-23 from the Ensembl REST API:

```
https://rest.ensembl.org/lookup/symbol/homo_sapiens/HLA-A?content-type=application/json
https://grch37.rest.ensembl.org/lookup/symbol/homo_sapiens/HLA-A?content-type=application/json
```

(and the same call for HLA-B, HLA-C, HLA-DRB1, HLA-DQA1, HLA-DQB1, HLA-DPB1).

Only the primary assembly path is listed. Variants called against an ALT MHC
haplotype contig (`HSCHR6_MHC_*`, `chr6_*_alt`) do not fall in these windows; the
skill counts them separately and never assigns them to a gene.

## tag_snps.tsv

rs2395029 (HCP5) is the only tag SNP in the table, because it is the only one whose
proxy performance for a clinically actionable HLA allele this skill could verify
against a primary source:

- Positions: Ensembl REST `variation/human/rs2395029` (GRCh38 6:31464003, GRCh37
  6:31431780; allele string T/G, minor allele G, MAF 0.034), retrieved 2026-12-23.
- Performance for HLA-B\*57:01 carriage: sensitivity 100% (95% CI 96–100), specificity
  99% (99–100), PPV 94% (88–98), NPV 100%, in 1,103 participants of the Swiss HIV
  Cohort Study — Colombo S, Rauch A, Rotger M, et al. *The HCP5 single-nucleotide
  polymorphism: a simple screening tool for prediction of hypersensitivity reaction
  to abacavir.* J Infect Dis 2008;198(6):864–7. doi:10.1086/591184.
- The same paper records six HLA-B\*57:01-negative / HCP5-positive individuals and
  notes that, in PREDICT-1, two HLA-B\*57:01-positive individuals lacked the SNP.
  Linkage disequilibrium is incomplete, and the published figures are from a
  European-ancestry cohort; they are not transferable to other ancestries.

No other tag SNP, threshold or allele frequency is bundled. Anything not in these two
files is not something this skill claims.
