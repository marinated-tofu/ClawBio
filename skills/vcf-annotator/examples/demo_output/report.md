# 🦖 ClawBio VCF Annotator Report

**Input**: demo_variants.vcf  
**Date**: 2026-12-23 11:39 UTC  
**Assembly**: GRCh38  
**Annotation source**: built-in demo data, read from ClinVar, gnomAD and VEP on 2026-12-23  
**Total variants**: 5 (5 annotated)  
**HIGH impact**: 1 | **MODERATE**: 4 | **LOW**: 0<br>
**ClinVar Pathogenic/Likely Pathogenic**: 3 | **Conflicting**: 2

## Read This First

- The file has no genotypes, so every listed variant is treated as carried.

## Variant Table

Sorted by predicted impact, then ClinVar, then frequency.

| # | Gene | Variant | Genotype | Consequence | Impact | ClinVar | gnomAD AF |
|---|------|---------|----------|-------------|--------|---------|-----------|
| 1 | BRCA2 | 13:32340300 GT>G | not given | frameshift_variant | **HIGH** | Pathogenic | 0.000291 |
| 2 | BRCA1 | 17:43063931 G>A | not given | missense_variant | **MODERATE** | Pathogenic | 2.39e-05 |
| 3 | CFTR | 7:117559590 ATCT>A | not given | inframe_deletion | **MODERATE** | Pathogenic | 0.00789 |
| 4 | APOE | 19:44908684 T>C | not given | missense_variant | **MODERATE** | Conflicting classifications of pathogenicity; other; risk factor | 0.157 |
| 5 | MTHFR | 1:11796321 G>A | not given | missense_variant | **MODERATE** | Conflicting classifications of pathogenicity; drug response | 0.315 |

## Detailed Annotations

### 1. BRCA2 — 13:32340300 GT>G

| Field | Value |
|-------|-------|
| **rsID** | rs80359550 |
| **HGVS** | ENST00000380152.8:c.5946del (p.Ser1982ArgfsTer22) |
| **Genotype** | not given |
| **Consequence** | frameshift_variant |
| **Impact** | HIGH |
| **SIFT** | N/A |
| **PolyPhen** | N/A |
| **ClinVar** | Pathogenic |
| **gnomAD AF (global)** | 0.000291 |
| **gnomAD AF (AFR)** | N/A |
| **gnomAD AF (NFE)** | N/A |

### 2. BRCA1 — 17:43063931 G>A

| Field | Value |
|-------|-------|
| **rsID** | rs55770810 |
| **HGVS** | NM_007294.4:c.5095C>T (p.Arg1699Trp) |
| **Genotype** | not given |
| **Consequence** | missense_variant |
| **Impact** | MODERATE |
| **SIFT** | deleterious |
| **PolyPhen** | possibly_damaging |
| **ClinVar** | Pathogenic |
| **gnomAD AF (global)** | 2.39e-05 |
| **gnomAD AF (AFR)** | N/A |
| **gnomAD AF (NFE)** | N/A |

### 3. CFTR — 7:117559590 ATCT>A

| Field | Value |
|-------|-------|
| **rsID** | rs113993960 |
| **HGVS** | NM_000492.4:c.1521_1523del (p.Phe508del) |
| **Genotype** | not given |
| **Consequence** | inframe_deletion |
| **Impact** | MODERATE |
| **SIFT** | N/A |
| **PolyPhen** | N/A |
| **ClinVar** | Pathogenic |
| **gnomAD AF (global)** | 0.00789 |
| **gnomAD AF (AFR)** | N/A |
| **gnomAD AF (NFE)** | N/A |

### 4. APOE — 19:44908684 T>C

| Field | Value |
|-------|-------|
| **rsID** | rs429358 |
| **HGVS** | NM_000041.4:c.388T>C (p.Cys130Arg) |
| **Genotype** | not given |
| **Consequence** | missense_variant |
| **Impact** | MODERATE |
| **SIFT** | N/A |
| **PolyPhen** | N/A |
| **ClinVar** | Conflicting classifications of pathogenicity; other; risk factor |
| **gnomAD AF (global)** | 0.157 |
| **gnomAD AF (AFR)** | N/A |
| **gnomAD AF (NFE)** | N/A |

### 5. MTHFR — 1:11796321 G>A

| Field | Value |
|-------|-------|
| **rsID** | rs1801133 |
| **HGVS** | NM_005957.5:c.665C>T (p.Ala222Val) |
| **Genotype** | not given |
| **Consequence** | missense_variant |
| **Impact** | MODERATE |
| **SIFT** | N/A |
| **PolyPhen** | N/A |
| **ClinVar** | Conflicting classifications of pathogenicity; drug response |
| **gnomAD AF (global)** | 0.315 |
| **gnomAD AF (AFR)** | N/A |
| **gnomAD AF (NFE)** | N/A |

## What These Fields Mean

- ClinVar terms are for this exact allele, without review stars. One old submission reads the same as an expert panel.
- Impact is VEP's class of consequence, not harm. A HIGH variant can be benign and a MODERATE one disease-causing.
- gnomAD AF is the higher of the exome and genome frequencies. N/A means no record, not zero.
- A variant that is not in the file was not looked at.

---
*ClawBio VCF Annotator is a research tool. Not a clinical diagnostic device. Always consult a qualified geneticist for clinical decisions.*
