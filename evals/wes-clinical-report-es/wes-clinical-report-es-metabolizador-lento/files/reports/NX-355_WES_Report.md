# Whole Exome Sequencing Report: NX-355
> **Project** SYNTHETIC-NX-355 | **Platform** Illumina NovaSeq X | **Capture** Twist Exome 2.0 | **Reference** GRCh38/hg38

---

## 1. Exome Summary

| Metric | Count |
|--------|-------|
| Total SNP variants | 24,871 |
| Missense | 11,002 |
| Stopgain | 79 |
| Rare + computationally damaging | 1,318 |
| ClinVar Pathogenic / Likely Pathogenic | 2 |

The heterozygous to homozygous ratio is **1.62**.


## 2. Clinically Significant Variants

| Gene | Variant | Zygosity | Classification | Consequence | Associated Condition |
|---|---|---|---|---|---|
| MSH2 | c.942+3A>T | Het | Likely_pathogenic | splicing | Lynch syndrome 1 |
| CFTR | c.1521_1523delCTT | Het | Pathogenic | inframe deletion | Cystic fibrosis |
| APOB | c.10580G>A | Het | Conflicting_classifications_of_pathogenicity | missense SNV | Familial hypercholesterolaemia |


## 3. Pharmacogenomics

| Gene | Variant | Allele | Zygosity | Clinical Effect | Affected Medications |
|---|---|---|---|---|---|
| CYP2C19 | rs4244285 | *2 | Het | Slow metaboliser | clopidogrel, omeprazole |
| DPYD | rs3918290 | *2A | no call | - | fluorouracil, capecitabine |


## 4. Fitness and Nutrition Traits

None.

## 5. Prioritised Rare Damaging Variants

1,318 variants pass all filters. Top 2:

| Gene | Variant | Consequence | Zygosity | REVEL | CADD | gnomAD AF | OMIM Disease |
|------|---------|-------------|----------|-------|------|-----------|-------------|
| PKHD1 | c.4870C>T | missense SNV | Het | 0.91 | 31.0 | 0.0004 | Polycystic kidney disease 4 |
| ABCC6 | c.3940C>T | missense SNV | Het | 0.88 | 29.0 | 0.0007 | Pseudoxanthoma elasticum |


## 6. Disease and Pathway Context

None.

## 7. Methods

Synthetic data. Reads were aligned to GRCh38/hg38 with BWA-MEM2 and called with DeepVariant 1.6. Variants were annotated with ANNOVAR and ClinVar (2026-10).
