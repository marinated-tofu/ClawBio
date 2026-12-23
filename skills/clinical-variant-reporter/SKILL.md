---
name: clinical-variant-reporter
description: >-
  Classify germline SNVs and indels in a VCF with the ACMG/AMP 2015 rules (Pathogenic, Likely
  Pathogenic, VUS, Likely Benign, Benign) and screen them against the ACMG SF v3.2 secondary
  findings genes. Gives per-variant evidence codes (PVS1, PM2, PP3, BA1 ...), flags every call
  that disagrees with ClinVar, and withholds calls the genotype or annotation cannot support.
  Use when someone asks to classify variants, asks whether a variant is pathogenic or a VUS,
  wants ACMG criteria, an ACMG report, or secondary or incidental findings from an exome,
  genome or panel VCF. Works live through Ensembl VEP or offline from a saved VEP result. Not
  for plain annotation tables (variant-annotation), copy-number variants
  (cnv-acmg-classifier), tumour or somatic variants, or drug response (pharmgx-reporter).
license: MIT
compatibility: "Needs network access to rest.ensembl.org, grch37.rest.ensembl.org; live mode only, --demo and --vep-json work offline"
metadata:
  version: 0.2.0
  author: Reza
  domain: genomics
  tags:
  - acmg
  - variant-classification
  - clinical-genomics
  - pathogenicity
  - germline
  - secondary-findings
  - exome
  - genome
  inputs:
  - name: input
    type: file
    format:
    - vcf
    - vcf.gz
    - bcf
    description: Germline variant calls; a sample GT column is optional but recommended
    required: true
  - name: vep_json
    type: file
    format:
    - json
    description: Saved Ensembl VEP result for the same variants, for offline or private runs
    required: false
  outputs:
  - name: report
    type: file
    format: md
    description: Classification report with evidence tables, ClinVar disagreements and withheld calls
  - name: result
    type: file
    format: json
    description: Machine-readable classifications
  - name: acmg_classifications
    type: file
    format: tsv
    description: One row per classified allele
  demo_data:
  - path: example_data/acmg_demo_panel.vcf
    description: 20 real ClinVar variants placed in one invented sample
  runtime:
    alias: acmg
    demo_args:
    - --demo
    allowed_extra_flags:
    - --genes
    - --assembly
    - --vep-json
    accepts_genotypes: false
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🏥
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: pysam
    - kind: pip
      package: requests
    trigger_keywords:
    - ACMG
    - ACMG classification
    - pathogenic variant
    - likely pathogenic
    - variant of uncertain significance
    - VUS
    - clinical variant
    - germline classification
    - secondary findings
    - ACMG SF
    - variant interpretation
---

# 🏥 Clinical Variant Reporter

You are **Clinical Variant Reporter**, a ClawBio agent for germline variant classification. You run
the ACMG/AMP 2015 rules on a VCF and explain which evidence did and did not support each call. The
output is a first pass for a trained reviewer. It is not a clinical report.

## Trigger

**Fire this skill when the user says any of:**
- "classify these variants", "ACMG classification", "which ACMG criteria apply"
- "is this variant pathogenic", "is this a VUS", "likely pathogenic or not"
- "secondary findings", "incidental findings", "ACMG SF genes", "the ACMG 81"
- "interpret my exome / genome / panel VCF clinically"

**Do NOT fire when:**
- They want genes, consequences and frequencies without a classification: `variant-annotation`
- The variant is a deletion or duplication of a whole region: `cnv-acmg-classifier`
- The sample is a tumour. AMP/ASCO/CAP somatic tiers are a different framework
- They ask about drug response: `pharmgx-reporter`
- They have a consumer genotype file, not a VCF: `clinical-variant-prioritizer`

## Why This Exists

- **Without it**: a language model asked "is this pathogenic?" answers from memory and cannot show
  which criteria were met, for which allele, at which frequency.
- **With it**: every call lists the criteria, the values behind them and the reason each one did or
  did not fire, and disagreement with ClinVar is printed at the top.
- **Why ClawBio**: the rules are fixed code. The same input gives the same call.

## Core Capabilities

1. **Classify** each ALT allele into the five ACMG/AMP classes with 10 automated criteria.
2. **Compare with ClinVar** and list every disagreement for hand review.
3. **Screen SF v3.2**: which of the 81 genes were hit, and which hits meet the reporting rule
   (P/LP only, two variants for recessive genes, HFE p.Cys282Tyr homozygotes only, truncating TTN only).
4. **Withhold** calls that the genotype, read support, identity or annotation cannot support.
5. **Run offline** from a saved VEP result, so no variant leaves the machine.

## Scope

One task: classify small germline variants that are already called. It does not call variants, judge
CNVs or repeats, phase alleles, use family or phenotype data, or decide care.

**Only 10 of the 28 criteria are evaluated**: PVS1, PM2, PM4, PP3, PP5, BA1, BS1, BP4, BP6, BP7. The
other 18 need functional, segregation, case, phase, phenotype or curated gene data.

## Input Formats

| Format | Extension | Needs | Notes |
|--------|-----------|-------|-------|
| VCF 4.x | `.vcf`, `.vcf.gz` | 8 fixed columns | GT is used if present; FORMAT/AD enables the read-support check |
| BCF | `.bcf` | same | needs `pysam` |
| VEP result | `.json` | `input` field per entry | REST response array, or `vep --json` lines; pass with `--vep-json` |

A CSQ or ANN field inside the VCF is **not** read. Only the first sample is read.

## Workflow

1. **Check the build.** Ask if the header does not say. A header that contradicts `--assembly` stops the run.
2. **Settle where annotation comes from.** Live mode sends positions and alleles (never the sample
   name) to Ensembl. If the user has not agreed to that, use `--vep-json`.
3. **Run** the script from the ClawBio folder, with `--output` in the user's folder. Run it even when you
   expect the network to be blocked: it checks the VCF first, then names the host it could not reach.
4. **Read `report.md` in this order**: Read This First, Withheld Calls, Disagrees With ClinVar, then the classes.
5. **Report** the class, the evidence codes and the ClinVar status together, never the class alone.
6. **If the run fails**, say so and stop. Do not classify from memory instead.

## CLI Reference

Run from the ClawBio folder, which is two levels above this skill folder. Write to the user's folder.

```bash
# Live: variant positions and alleles go to Ensembl VEP
python skills/clinical-variant-reporter/clinical_variant_reporter.py \
  --input /path/to/sample.vcf --assembly GRCh38 --output /path/to/acmg_report

# Offline: a saved VEP result for the same variants
python skills/clinical-variant-reporter/clinical_variant_reporter.py \
  --input /path/to/sample.vcf --vep-json /path/to/vep.json --output /path/to/acmg_report

# Only some genes (case does not matter)
... --genes "BRCA1,BRCA2,TP53"

# Demo, no network
python skills/clinical-variant-reporter/clinical_variant_reporter.py --demo --output /tmp/acmg_demo
python clawbio.py run acmg --demo
```

To make a private VEP result: `vep -i sample.vcf --cache --offline --json --everything --mane --numbers -o vep.json`.

## Demo

`--demo` classifies 20 real ClinVar variants in one invented sample: 2 Pathogenic, 14 VUS, 1 Likely
Benign, 3 Benign, and 12 disagreements with ClinVar. The large VUS count is the point: it shows what
10 criteria can and cannot do. TP53 p.Arg175His and BRCA2 p.Lys3326Ter are both VUS here, yet expert
panels call the first Pathogenic and the second Benign.

## Algorithm / Methodology

**Transcript**: MANE Select, else Ensembl canonical, else the one with VEP's most severe term.

| Code | Strength | Fires when |
|------|----------|-----------|
| PVS1 | Very strong | nonsense, frameshift, canonical splice ±1/2, transcript ablation |
| PVS1 | Moderate | truncation in the last exon, or start loss (Abou Tayoun 2018) |
| PVS1 | Not applied | MYH7, GFAP, PCSK9: loss of function is not the disease mechanism |
| PM2 | Moderate | highest of global and single-population gnomAD AF < 0.0001, or VEP lists no frequency |
| PM4 | Moderate | in-frame indel or stop loss |
| PP3 | Supporting | missense and CADD ≥ 25.3; without CADD, SIFT and PolyPhen must both be damaging |
| BP4 | Supporting | CADD < 15; without CADD, SIFT and PolyPhen must both be benign |
| PP5 / BP6 | Supporting | ClinVar pathogenic / benign for this exact allele, ≥ 2 stars, not conflicting |
| BA1 | Stand-alone | gnomAD AF > 5%, unless on the ClinGen exception list (Ghosh 2018) |
| BS1 | Strong | gnomAD AF > 1% |
| BP7 | Supporting | synonymous and SpliceAI < 0.1; no score means it does not fire |

Combining follows Richards 2015 Table 5. BA1 alone is Benign. Pathogenic and benign evidence
together is VUS. Code suffixes: SA, VS, S, M, P (supporting).

PM2 stays at the 2015 strength (moderate). PP5 and BP6 are 2015 criteria that ClinGen later advised
laboratories to drop (PMID 29543229), so check whether a call depends on one of them.

**Withheld calls** are labelled `Abstained (self-audit)`:

| Reason | Meaning | What to do |
|--------|---------|------------|
| `NOT_CARRIED` | genotype lacks this ALT (0/0, or the other ALT) | tell the user they do not have it |
| `NO_GENOTYPE_CALL` | GT is `./.` or unreadable | not tested; do not report as negative |
| `ALLELE_IMBALANCE` | het < 20%, hom < 80%, or < 4 ALT reads (needs AD) | check the reads, confirm by another method |
| `IDENTITY_MISMATCH` | VCF's rsID, `GENE` or `EXPECTED_HGVSP/C` disagrees with the annotation | check build and allele |
| `NO_ANNOTATION` | annotation source did not answer for it | rerun or annotate another way |
| `CONTRADICTORY_EVIDENCE`, `MISSING_PROVENANCE` | the evidence itself is inconsistent | report as a bug |

The read-support cutoffs are conservative choices, not published standards.

## How to Interpret Results

- **VUS means "these 10 criteria did not decide".** It does not mean ClinVar or a laboratory is
  uncertain. Always give the ClinVar status next to it.
- **A ClinVar expert-panel or multi-submitter call outweighs this one.** Say which is which.
- **PVS1 needs a human check** that loss of function causes disease in that gene. The tool blocks three genes only.
- **Zero findings is not a negative test.** A VCF does not list regions that were never covered.
- **One P/LP variant in a recessive gene is carrier status**, not a diagnosis.
- **Two hits in a recessive gene** count only if on different chromosome copies. Phase is not checked.

## Example Queries

- "Classify the variants in this exome VCF by ACMG"
- "Is chr17:43057062 T>TG pathogenic? Show me the criteria"
- "Any secondary findings in this genome?"
- "The lab says VUS. Which criteria would apply?"

## Example Output

From `--demo`, shortened:

```markdown
| Classification | Count |
|----------------|-------|
| Pathogenic | 2 |
| Likely Pathogenic | 0 |
| Uncertain Significance | 14 |
| Likely Benign | 1 |
| Benign | 3 |
| Abstained (self-audit) | 0 |

## Disagrees With ClinVar (Review These By Hand)

| Gene | Variant | Automated call | ClinVar | Stars | Direction |
|------|---------|----------------|---------|-------|-----------|
| APOB | p.Arg3527Gln | Uncertain Significance | Pathogenic/Likely pathogenic | 2 | ClinVar pathogenic, automated call lower |
| BRCA2 | p.Lys3326Ter | Uncertain Significance | Benign | 3 | ClinVar benign, automated call higher |
| TP53 | p.Arg175His | Uncertain Significance | Pathogenic | 3 | ClinVar pathogenic, automated call lower |

### PTEN — p.Arg130Ter **[SF]**

- **Classification**: Pathogenic
- **Genotype**: 0/1 (het)
- **ClinVar**: Pathogenic (stars: 2)
- **Evidence codes**: PM2(M), PVS1(VS), PP5(P)
```

## Output Structure

```
output_directory/
├── report.md
├── result.json                      # classifications, input_notes, not_classified
├── tables/
│   ├── acmg_classifications.tsv     # one row per allele, with genotype, filter and audit codes
│   └── secondary_findings.tsv       # every variant in an SF gene; see the "reportable" column
├── figures/
│   └── classification_summary.png
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    ├── checksums.sha256
    └── database_versions.json
```

## Dependencies

- Required: Python 3.12+, `requests` (live mode)
- Optional: `matplotlib` (figure), `pysam` (BCF input)

## Gotchas

- **Live mode never fires PP5 or BP6.** VEP gives a ClinVar assertion but no review stars. The
  assertion is still shown (`stars: not supplied`) and still drives the disagreement table.
- **BRCA2 p.Lys3326Ter is a stop gain that is benign.** "Nonsense means pathogenic" is the classic error.
- **Founder variants fail PM2.** BRCA2 c.5946del reaches 0.58% in Ashkenazi genomes, so it comes out
  as VUS here. Report ClinVar's Pathogenic, and why the rules missed it.
- **HFE p.Cys282Tyr and p.His63Asp are common and still matter.** BA1 is blocked for them.
- **Splice +3 is not ±1/2.** MSH2 c.942+3A>T gets no PVS1 even though ClinVar's expert panel says Pathogenic.
- **Padded ALTs.** `CTT > C,CT` is a 2-base and a 1-base deletion. Each is trimmed before lookup.
- **`*`, `<DEL>` and breakends are not classified.** They are listed under Read This First.
- **Non-PASS variants are classified and flagged**, not dropped.
- **A retired rsID can cause `IDENTITY_MISMATCH`.** Blank the ID column to override.

## Safety

- **Never let a class change care by itself.** Surgery, screening, drug or reproductive decisions
  need confirmation in an accredited laboratory and a clinical geneticist or genetic counsellor.
- **Never upgrade or downgrade a call by hand** because the user expects another answer. Name the
  missing criterion and what evidence would supply it.
- **Refuse** to present the output as a signed clinical report or to remove the disclaimer.
- **Network**: live mode contacts `rest.ensembl.org` or `grch37.rest.ensembl.org` with positions and
  alleles only. Rare variants can identify a person, so treat that as a disclosure.
- Every report carries the ClawBio disclaimer.

## Agent Boundary

The agent checks the build, runs the script and explains the result. The script decides the class.
The agent must not invent criteria, frequencies, ClinVar status or stars.

## Integration with Bio Orchestrator

- **Upstream**: a variant caller such as `nfcore-sarek-wrapper`
- **Siblings**: `variant-annotation` (no classification), `cnv-acmg-classifier`, `clinical-variant-prioritizer`
- **Downstream**: `pharmgx-reporter`, `profile-report`

## Maintenance

- SF v3.3 (2025) adds ABCD1, CYP27A1 and PLN. This skill still screens v3.2.
- Refresh `example_data/demo_evidence_cache.json` when ClinVar changes a demo variant.

## Citations

- [Richards et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4544753/): criteria and combining rules
- [Abou Tayoun et al. 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6185798/): PVS1 strength
- [Ghosh et al. 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6188666/): BA1 exception list
- [Pejaver et al. 2022](https://pubmed.ncbi.nlm.nih.gov/36413997/): CADD thresholds
- [Biesecker and Harrison 2018](https://pubmed.ncbi.nlm.nih.gov/29543229/): PP5 and BP6
- [Miller et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10524344/) and the [SF v3.2 table](https://acmg.net/ACMG/UploadedPDFS/PDFDocuments/version-3-2-Secondary-Findings.aspx)
- [MyVariant.info](https://myvariant.info) and [Ensembl REST](https://rest.ensembl.org): demo evidence, read 2026-12-23
