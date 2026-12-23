# ClawBio PharmGx Report

**Date**: 2026-12-23 11:46 UTC
**Input**: `demo_patient.txt`
**Format detected**: 23andme
**Checksum (SHA-256)**: `ffe44b340edfbb21abf648f00c2ce68715f5c9453a590caef753bc25e316c5cc`
**Total SNPs in file**: 23
**Pharmacogenomic SNPs found**: 23/33
**Genes profiled**: 13
**Drugs assessed**: 59

---

## DATA QUALITY WARNING

**7 gene(s) have unmapped diplotypes**: CYP2C19, CYP2D6, DPYD, TPMT, UGT1A1, CYP2B6, NUDT15. These diplotypes could not be matched to a known phenotype. Clinical pharmacogenomic testing is recommended.

**Gene-Specific Limitations:**

- CYP2D6: Copy number variation (gene deletion CYP2D6*5, duplication CYP2D6*1xN/*2xN, hybrid alleles CYP2D6*13/*36) cannot be detected from DTC genotyping data. Phenotype assignment may be incomplete. Clinical-grade CYP2D6 testing includes CNV analysis.
- CYP3A5: The CYP3A5*7 allele (rs41303343) is an insertion/deletion variant. DTC genotyping platforms use proxy SNP calls that may not accurately detect this allele.
- UGT1A1: The UGT1A1*28 allele (rs8175347) is a TA-repeat polymorphism that cannot be reliably genotyped by SNP arrays. If rs8175347 is present in the input, the reported genotype is a proxy SNP call and may not reflect true TA repeat count.

---

## Panel Limitations

This report uses **SNP-based genotyping only** from a panel of 33 pharmacogenomic variants. The following cannot be detected:

- **Copy number variants (CNVs)**: Gene deletions (e.g. CYP2D6\*5) and duplications (e.g. CYP2D6\*1xN, \*2xN)
- **Structural variants**: CYP2D6-CYP2D7 hybrid alleles (e.g. \*13, \*36)
- **Repeat polymorphisms**: UGT1A1\*28 (TA7 repeat in rs8175347)
- **HLA typing**: HLA-B\*57:01 (abacavir hypersensitivity)
- **Mitochondrial variants**: MT-RNR1 m.1555A>G (aminoglycoside ototoxicity)
- **G6PD deficiency**: G6PD A- and Mediterranean variants

For CYP2D6, a result of 'Normal Metabolizer' does NOT rule out gene deletions or duplications that alter metabolizer status. Clinical-grade CYP2D6 testing includes CNV analysis.

## Genes Not Assessed by This Panel

The following clinically relevant pharmacogenomic genes are **not included** in this panel. Consider targeted testing if indicated:

| Gene | Clinical Relevance | CPIC Guideline |
|------|-------------------|----------------|
| HLA-B\*57:01 | Abacavir hypersensitivity | CPIC Abacavir (2014, updated 2020) |
| HLA-B\*58:01 | Allopurinol hypersensitivity (SJS/TEN) | CPIC Allopurinol (Hershfield 2013, updated 2015) |
| G6PD | Rasburicase, chloroquine contraindication | CPIC G6PD (2014) |
| MT-RNR1 | Aminoglycoside ototoxicity | FDA label |
| HLA-A\*31:01 | Carbamazepine hypersensitivity | CPIC Carbamazepine (2017) |

---

## Drug Response Summary

| Category | Count |
|----------|-------|
| Standard dosing | 7 |
| Use with caution | 8 |
| Avoid / use alternative | 1 |
| Insufficient data | 43 |

### Actionable Alerts

**AVOID / USE ALTERNATIVE:**

- **Warfarin** (Coumadin) [CYP2C9+VKORC1]

**USE WITH CAUTION:**

- **Phenytoin** (Dilantin) [CYP2C9]
- **Celecoxib** (Celebrex) [CYP2C9]
- **Flurbiprofen** (Ansaid) [CYP2C9]
- **Piroxicam** (Feldene) [CYP2C9]
- **Meloxicam** (Mobic) [CYP2C9]
- **Methotrexate** (Rheumatrex / Trexall) [MTHFR]
- **Ibuprofen** (Advil / Motrin) [CYP2C9]
- **Naproxen** (Aleve / Naprosyn) [CYP2C9]

---

## Gene Profiles

| Gene | Full Name | Diplotype | Phenotype |
|------|-----------|-----------|-----------|
| CYP2C19 | Cytochrome P450 2C19 | Indeterminate (phase ambiguity: *2(rs4244285) + *17(rs12248560)) | Indeterminate (phase ambiguity: *2(rs4244285) + *17(rs12248560)) |
| CYP2D6 | Cytochrome P450 2D6 | *2/*41 (4/5 SNPs tested) | Indeterminate (incomplete coverage: 4/5 SNPs tested) |
| CYP2C9 | Cytochrome P450 2C9 | *1/*2 | Intermediate Metabolizer |
| VKORC1 | Vitamin K Epoxide Reductase | TT | High Warfarin Sensitivity |
| SLCO1B1 | Solute Carrier Organic Anion Transporter 1B1 | TT | Normal Function |
| DPYD | Dihydropyrimidine Dehydrogenase | Normal/Normal (2/4 SNPs tested) | Indeterminate (incomplete coverage: 2/4 SNPs tested) |
| TPMT | Thiopurine S-Methyltransferase | *1/*1 (2/3 SNPs tested) | Indeterminate (incomplete coverage: 2/3 SNPs tested) |
| UGT1A1 | UDP-Glucuronosyltransferase 1A1 | Indeterminate (rs8175347 not tested) | Indeterminate (rs8175347 not tested) |
| CYP3A5 | Cytochrome P450 3A5 | *3/*3 | CYP3A5 Non-expressor |
| CYP2B6 | Cytochrome P450 2B6 | *1/*9 (1/2 SNPs tested) | Indeterminate (incomplete coverage: 1/2 SNPs tested) |
| NUDT15 | Nudix Hydrolase 15 | *1/*1 (1/2 SNPs tested) | Indeterminate (incomplete coverage: 1/2 SNPs tested) |
| CYP1A2 | Cytochrome P450 1A2 | *1/*1F | Normal Metabolizer |
| MTHFR | Methylenetetrahydrofolate Reductase | 677CC/1298AC | Reduced MTHFR enzyme activity |
| HLA-B | HLA-B*57:01 | Not assessed | Indeterminate (not in panel) |
| MT-RNR1 | MT-RNR1 (mitochondrial) | Not assessed | Indeterminate (not in panel) |
| G6PD | Glucose-6-Phosphate Dehydrogenase | Not assessed | Indeterminate (not in panel) |
| HLA-A | HLA-A*31:01 | Not assessed | Indeterminate (not in panel) |

## Detected Variants

| rsID | Gene | Star Allele | Genotype | Effect |
|------|------|-------------|----------|--------|
| rs762551 | CYP1A2 | *1F | AC | increased_function |
| rs2069514 | CYP1A2 | *1C | GG | not carried |
| rs3745274 | CYP2B6 | *9 | GT | decreased_function |
| rs4244285 | CYP2C19 | *2 | AG | no_function |
| rs4986893 | CYP2C19 | *3 | GG | not carried |
| rs12248560 | CYP2C19 | *17 | CT | increased_function |
| rs1799853 | CYP2C9 | *2 | CT | decreased_function |
| rs1057910 | CYP2C9 | *3 | AA | not carried |
| rs3892097 | CYP2D6 | *4 | CC | not carried |
| rs16947 | CYP2D6 | *2 | AG | normal_function |
| rs1065852 | CYP2D6 | *10 | CC | not carried |
| rs28371725 | CYP2D6 | *41 | CT | decreased_function |
| rs776746 | CYP3A5 | *3 | GG | no_function |
| rs3918290 | DPYD | *2A | CC | not carried |
| rs67376798 | DPYD | D949V | TT | not carried |
| rs1801133 | MTHFR | 677T | GG | not carried |
| rs1801131 | MTHFR | 1298C | GT | decreased_function |
| rs116855232 | NUDT15 | *3 | CC | not carried |
| rs4149056 | SLCO1B1 | *5 | TT | not carried |
| rs1800460 | TPMT | *3B | CC | not carried |
| rs1142345 | TPMT | *3C | AA | not carried |
| rs4148323 | UGT1A1 | *6 | GG | not carried |
| rs9923231 | VKORC1 | -1639G>A | TT | decreased_expression |

---

## Complete Drug Recommendations

| Drug | Brand | Class | Gene | Status |
|------|-------|-------|------|--------|
| Warfarin | Coumadin | Anticoagulant | CYP2C9+VKORC1 | AVOID |
| Celecoxib | Celebrex | NSAID | CYP2C9 | CAUTION |
| Flurbiprofen | Ansaid | NSAID | CYP2C9 | CAUTION |
| Ibuprofen | Advil / Motrin | NSAID | CYP2C9 | CAUTION |
| Meloxicam | Mobic | NSAID | CYP2C9 | CAUTION |
| Methotrexate | Rheumatrex / Trexall | DMARD / Antineoplastic | MTHFR | CAUTION |
| Naproxen | Aleve / Naprosyn | NSAID | CYP2C9 | CAUTION |
| Phenytoin | Dilantin | Antiepileptic | CYP2C9 | CAUTION |
| Piroxicam | Feldene | NSAID | CYP2C9 | CAUTION |
| Amitriptyline | Elavil | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Aripiprazole | Abilify | Antipsychotic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Atazanavir | Reyataz | Antiretroviral | UGT1A1 | INDETERMINATE - INSUFFICIENT DATA |
| Atomoxetine | Strattera | ADHD Medication | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Azathioprine | Imuran | Immunosuppressant | TPMT | INDETERMINATE - INSUFFICIENT DATA |
| Bupropion | Wellbutrin / Zyban | Antidepressant / Smoking Cessation | CYP2B6 | INDETERMINATE - INSUFFICIENT DATA |
| Capecitabine | Xeloda | Antineoplastic | DPYD | INDETERMINATE - INSUFFICIENT DATA |
| Citalopram | Celexa | SSRI Antidepressant | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Clomipramine | Anafranil | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Clopidogrel | Plavix | Antiplatelet Agent | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Codeine | Tylenol w/ Codeine | Opioid Analgesic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Desipramine | Norpramin | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Dexlansoprazole | Dexilant | Proton Pump Inhibitor | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Dextromethorphan | Robitussin DM | Antitussive | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Doxepin | Sinequan | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Efavirenz | Sustiva | Antiretroviral | CYP2B6 | INDETERMINATE - INSUFFICIENT DATA |
| Escitalopram | Lexapro | SSRI Antidepressant | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Esomeprazole | Nexium | Proton Pump Inhibitor | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Fluorouracil | 5-FU | Antineoplastic | DPYD | INDETERMINATE - INSUFFICIENT DATA |
| Fluoxetine | Prozac | SSRI Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Haloperidol | Haldol | Antipsychotic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Hydrocodone | Vicodin | Opioid Analgesic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Imipramine | Tofranil | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Irinotecan | Camptosar | Antineoplastic | UGT1A1 | INDETERMINATE - INSUFFICIENT DATA |
| Lansoprazole | Prevacid | Proton Pump Inhibitor | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Mercaptopurine | Purinethol | Immunosuppressant | TPMT | INDETERMINATE - INSUFFICIENT DATA |
| Methadone | Dolophine | Opioid Analgesic | CYP2B6 | INDETERMINATE - INSUFFICIENT DATA |
| Metoprolol | Lopressor | Beta-Blocker | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Nortriptyline | Pamelor | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Omeprazole | Prilosec | Proton Pump Inhibitor | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Ondansetron | Zofran | Antiemetic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Oxycodone | OxyContin | Opioid Analgesic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Pantoprazole | Protonix | Proton Pump Inhibitor | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Paroxetine | Paxil | SSRI Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Propafenone | Rythmol | Antiarrhythmic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Risperidone | Risperdal | Antipsychotic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Sertraline | Zoloft | SSRI Antidepressant | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Tamoxifen | Nolvadex | SERM (Oncology) | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Thioguanine | Tabloid | Immunosuppressant | TPMT | INDETERMINATE - INSUFFICIENT DATA |
| Tramadol | Ultram | Opioid Analgesic | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Trimipramine | Surmontil | Tricyclic Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Venlafaxine | Effexor | SNRI Antidepressant | CYP2D6 | INDETERMINATE - INSUFFICIENT DATA |
| Voriconazole | Vfend | Antifungal | CYP2C19 | INDETERMINATE - INSUFFICIENT DATA |
| Atorvastatin | Lipitor | Statin | SLCO1B1 | STANDARD |
| Clozapine | Clozaril | Antipsychotic | CYP1A2 | STANDARD |
| Diclofenac | Voltaren | NSAID | CYP2C9 | STANDARD |
| Pravastatin | Pravachol | Statin | SLCO1B1 | STANDARD |
| Rosuvastatin | Crestor | Statin | SLCO1B1 | STANDARD |
| Simvastatin | Zocor | Statin | SLCO1B1 | STANDARD |
| Tacrolimus | Prograf | Immunosuppressant | CYP3A5 | STANDARD |

---

## Disclaimer

*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*

Pharmacogenomic recommendations are based on CPIC guidelines (cpicpgx.org). DTC genetic tests have limitations: they may not detect all relevant variants, and results should be confirmed by clinical-grade testing before clinical use.

## Methods

- **Tool**: ClawBio PharmGx Reporter v0.2.0
- **SNP panel**: 31 pharmacogenomic variants across 12 genes
- **Star allele calling**: Simplified DTC-compatible algorithm (single-SNP per allele)
- **Phenotype assignment**: CPIC-based diplotype-to-phenotype mapping
- **Drug guidelines**: 51 drugs from CPIC (cpicpgx.org), simplified for DTC context

## Reproducibility

```bash
python pharmgx_reporter.py --input demo_patient.txt --output report
```

**Input checksum**: `ffe44b340edfbb21abf648f00c2ce68715f5c9453a590caef753bc25e316c5cc`

## References

- Corpas, M. (2026). ClawBio. https://github.com/ClawBio/ClawBio
- CPIC. Clinical Pharmacogenetics Implementation Consortium. https://cpicpgx.org/
- Diplotype-to-phenotype tables checked against CPIC (api.cpicpgx.org, 2026-10-05; DPYD against CPIC DPYD_Diplotype_Phenotype_Table.xlsx generated 2026-08-07); CYP1A2 and MTHFR not covered (no CPIC guideline).
- Caudle, K.E. et al. (2014). Standardizing terms for clinical pharmacogenetic test results. Genet Med, 16(9), 655-663.
- PharmGKB. https://www.pharmgkb.org/
