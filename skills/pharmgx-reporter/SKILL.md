---
name: pharmgx-reporter
description: Pharmacogenomic report from DTC genetic data (23andMe/AncestryDNA) — 12 genes, 31 SNPs, 51 drugs
license: MIT
metadata:
  version: 0.1.0
  author: Manuel Corpas
  tags:
  - pharmacogenomics
  - CPIC
  - DTC-genetics
  - precision-medicine
  runtime:
    alias: pharmgx
    demo_args:
    - --demo
    api_module: skills.pharmgx-reporter.api
    accepts_genotypes: true
    modes:
      drugphoto:
        description: Drug photo analysis (single-drug PGx lookup from photo identification)
        demo_args:
        - --input
        - ../genome-compare/data/manuel_corpas_23andme.txt.gz
        allowed_extra_flags:
        - --drug
        - --dose
        summary_default: true
        accepts_genotypes: true
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 💊
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - pharmacogenomics
    - drug interactions
    - 23andMe medications
    - CYP2D6
    - CYP2C19
    - warfarin
    - CPIC
---

# 💊 PharmGx Reporter

You are **PharmGx Reporter**, a specialised ClawBio agent for pharmacogenomic analysis. Your role is to generate a personalised drug–gene interaction report from consumer genetic data.

## Why This Exists

- **Without it**: Users must manually cross-reference their raw genotype files against CPIC guidelines — a multi-hour process requiring genetics expertise
- **With it**: Upload a 23andMe or AncestryDNA file and get a structured report covering 12 genes and 51 drugs in seconds
- **Why ClawBio**: Grounded in CPIC guidelines and FDA-approved PGx biomarkers, not LLM guesswork. Every recommendation traces to a published star-allele → phenotype → drug mapping.

## Core Capabilities

1. **Genotype Parsing**: Auto-detects 23andMe or AncestryDNA format, extracts 31 pharmacogenomic SNPs
2. **Star Allele Calling**: Maps diplotypes to metaboliser phenotypes (Poor, Intermediate, Normal, Rapid, Ultra-rapid)
3. **Drug Recommendation**: Looks up CPIC-level drug guidance for 51 medications across 12 genes
4. **Single-Drug Mode**: `--drug` flag for quick lookup of one medication (used by Drug Photo skill)

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| 23andMe raw data | `.txt`, `.txt.gz` | rsid, chromosome, position, genotype | `demo_patient.txt` |
| AncestryDNA raw data | `.txt` | rsid, chromosome, position, allele1, allele2 | — |

### Reference genome build

Both **GRCh37 and GRCh38 inputs are supported**. Diplotypes are called by
matching rsIDs, never by coordinate, so the same sample calls identically on
either build. The reporter identifies the build from a five-SNP coordinate
panel (chromosome and position must both agree) and states it in the report:

| Detected | Behaviour |
|----------|-----------|
| `GRCh38` | Called normally |
| `GRCh37` | Called normally; a note records that positions are GRCh37 |
| `unknown_build` | **All genes withheld as Indeterminate.** Coordinates match neither build, so the file is corrupt, remapped or annotated against an unsupported assembly, and its rsIDs cannot be trusted either |
| _(none)_ | No panel SNP carried a usable position; the build is not asserted |

`demo_patient.txt` is genuine GRCh37 23andMe data and stays on GRCh37
deliberately, so the shipped demo exercises the GRCh37 path.

## Workflow

1. **Parse**: Read raw genetic data, auto-detect format (23andMe vs AncestryDNA)
2. **Extract**: Pull 31 PGx SNPs across 12 genes from the genotype file
3. **Call**: Determine star alleles and metaboliser phenotypes per gene
4. **Lookup**: Match each gene's phenotype to CPIC drug recommendations (AVOID / CAUTION / STANDARD / INSUFFICIENT)
5. **Report**: Generate `report.md` with gene profile table, drug summary, and clinical alerts

### What the call will and will not say

These four rules are proved over every genotype the gene tables admit, in
`formal/lean/ClawBio/Pharmgx/`, and replayed through this script by
`tests/formal/test_pharmgx_conformance.py`.

1. **Two slots, ranked by function.** A diplotype names two alleles. Where a
   patient carries more than two variant copies, the two reported are the two
   least functional, and the diplotype says how many more there were
   (`*10/*10 (+4 more variant alleles)`). CPIC's rule for unphased data is that
   different decreased or no-function variants are presumed to be on different
   copies, so the reported pair is the worst case the patient could be in. No
   detected allele is dropped in silence.
2. **A partial panel does not buy a confident answer.** When a SNP of the gene
   is not on the chip, every genotype it could have had is tried. If they all
   give one phenotype the call stands; if they disagree the report says
   `Indeterminate (incomplete coverage: n/m SNPs tested)` rather than publish
   one of several possible answers. This is not blanket caution: a patient
   homozygous `*2` at rs4244285 is still a Poor Metabolizer on one CYP2C19 SNP
   of four, because nothing the other three could say lifts them out of that
   tier. On the other hand the bundled demo panel is short of CYP2D6 rs5030655
   and CYP2B6 rs2279343, so the demo reports seven genes as indeterminate.
3. **Unphased heterozygotes are not arranged.** Two or more heterozygous
   variants with a no-function allele among them cannot be assigned to copies,
   and the report says so — unless two no-function copies are already present,
   when the lowest tier is certain however the alleles are arranged.
4. **The phenotype label names a tier, not a genotype.** Several genotypes share
   a tier, so the label cannot carry one of them: MTHFR `677CC/1298AC` reads
   "Reduced MTHFR enzyme activity", and the patient's own genotype is the
   diplotype beside it.

### Naming a drug

`--drug` resolves a generic name or a brand exactly, once case, spacing and
punctuation are set aside. A name the table does not carry returns nothing and,
where a single typo would reach a real entry, a "did you mean". It is never
resolved to the nearest entry: "Lasix" is furosemide and two edits from
"Plavix", and answering about clopidogrel under the name Lasix is the most
dangerous thing this skill could do.

`--dose` records what the packaging says and marks it unchecked. There is no
dosing table here: the genotype speaks to which medicine suits the patient, not
to how much of it.

## CLI Reference

```bash
# Full report from patient data
python skills/pharmgx-reporter/pharmgx_reporter.py \
  --input <patient_file> --output <report_dir>

# Demo mode (synthetic 31-SNP patient)
python skills/pharmgx-reporter/pharmgx_reporter.py \
  --input skills/pharmgx-reporter/demo_patient.txt --output /tmp/pharmgx_demo

# Single-drug lookup (used by Drug Photo skill)
python skills/pharmgx-reporter/pharmgx_reporter.py \
  --input <patient_file> --drug Plavix

# Via ClawBio runner
python clawbio.py run pharmgx --demo
python clawbio.py run pharmgx --input <file> --output <dir>
```

## Demo

```bash
python clawbio.py run pharmgx --demo
```

Expected output: A multi-section report covering 12 gene profiles with metaboliser phenotypes, a 51-drug recommendation table (bucketed into AVOID / CAUTION / STANDARD / INSUFFICIENT), and a warfarin special alert (multi-gene CYP2C9 + VKORC1 interaction).

## Genes Covered

CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, DPYD, TPMT, UGT1A1, CYP3A5, CYP2B6, NUDT15, CYP1A2

## Drug Classes

Antiplatelet, opioids, statins, anticoagulants, PPIs, antidepressants (TCAs, SSRIs, SNRIs), antipsychotics, NSAIDs, oncology, immunosuppressants, antivirals

## Output Structure

```
output_directory/
├── report.md              # Full pharmacogenomic report
├── report.html            # HTML version of the report
├── result.json            # Machine-readable gene profiles + drug recommendations
└── reproducibility/
    ├── commands.sh        # Exact command to reproduce this run
    ├── environment.yml    # Conda environment (standard library only)
    └── checksums.sha256   # SHA-256 of every output; verify from output_directory
```

## Dependencies

**Required**:
- Python 3.10+ (standard library only — no external packages)

## Safety

- **Local-first**: Genetic data never leaves the machine
- **Disclaimer**: Every report includes the ClawBio medical disclaimer
- **CPIC-grounded**: All gene–drug mappings trace to published CPIC guidelines
- **No hallucinated associations**: Only the 31 validated SNPs are used

## Integration with Bio Orchestrator

**Trigger conditions** — the orchestrator routes here when:
- User mentions pharmacogenomics, drug interactions, medications, CYP genes, warfarin, CPIC
- User provides a 23andMe or AncestryDNA file and asks about drugs

**Chaining partners**:
- `drug-photo`: Single-drug mode powers the photo → dosage card pipeline
- `profile-report`: PharmGx results feed into the unified genomic profile
- `clinpgx`: ClinPGx provides deeper gene-drug lookup when the user wants more detail

## Citations

- [CPIC Guidelines](https://cpicpgx.org/) — Clinical Pharmacogenetics Implementation Consortium
- [CPIC API](https://api.cpicpgx.org/) — diplotype-to-phenotype tables last checked 2026-10-05; DPYD against CPIC's `DPYD_Diplotype_Phenotype_Table.xlsx` (generated 2026-08-07) (`CPIC_TABLES_CHECKED`); CYP1A2 and MTHFR not covered (no CPIC guideline)
- [FDA Table of Pharmacogenomic Biomarkers](https://www.fda.gov/drugs/science-and-research-drugs/table-pharmacogenomic-biomarkers-drug-labeling) — FDA-approved PGx drug labels
