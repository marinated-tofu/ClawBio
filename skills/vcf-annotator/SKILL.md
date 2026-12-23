---
name: vcf-annotator
description: >-
  Annotate a small VCF (up to a few thousand variants) with Ensembl VEP and rank it by predicted
  impact: gene, HGVS, consequence, SIFT and PolyPhen, ClinVar terms for the exact allele and gnomAD
  frequency, with a detail section per variant. Needs only Python, nothing to install. Use when
  someone asks to annotate a VCF, rank variants as HIGH, MODERATE or LOW, look up ClinVar or gnomAD
  for the variants in a file, or ask which ones are pathogenic. Not for priority tiers, BCF or
  compressed files (variant-annotation), ACMG classes (clinical-variant-reporter), consumer DNA files
  (clinical-variant-prioritizer, pharmgx-reporter), counting rare variants in an already annotated
  VCF (rare-high-impact-variants), or calling variants from reads.
license: MIT
compatibility: "Needs network access to rest.ensembl.org, grch37.rest.ensembl.org; the host follows the genome build, and --demo and --vep-json work offline"
metadata:
  version: 0.2.0
  author: Sooraj (github.com/sooraj-codes)
  domain: genomics
  tags:
  - vcf
  - variants
  - annotation
  - clinvar
  - gnomad
  - vep
  - genomics
  inputs:
  - name: input
    type: file
    format:
    - vcf
    description: Uncompressed VCF v4.x, GRCh38 or GRCh37; the first sample's genotype is used when present
    required: true
  - name: vep_json
    type: file
    format:
    - json
    description: Saved Ensembl VEP result for the same variants, to work without the network
    required: false
  outputs:
  - name: report
    type: file
    format: md
    description: Ranked table and one detail section per variant
  - name: result
    type: file
    format: json
    description: Counts, build, annotation source and notes
  - name: results
    type: file
    format: json
    description: Every variant with all its fields
  - name: variants
    type: file
    format: csv
    description: The ranked table
  demo_data:
  - path: examples/demo_output/report.md
    description: Report of the built-in demo (5 real variants, no patient)
  dependencies:
    python: '>=3.12'
  endpoints:
    cli: python skills/vcf-annotator/vcf_annotator.py --input {input} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - annotate vcf
    - annotate variants
    - variant annotation
    - clinvar lookup
    - gnomad frequency
    - vep annotation
    - pathogenic variants
    - variant effect
    - annotate my vcf
    - what variants are pathogenic
---

# VCF Annotator

You are **VCF Annotator**, a ClawBio agent that looks up the variants of a small VCF in Ensembl VEP and
ranks them by predicted impact.

## Trigger

**Fire when the user says:**

- "annotate my VCF" or "annotate the variants in X"
- "run VEP on this file"
- "which of these variants are pathogenic?"
- "look up ClinVar and gnomAD for these variants"
- "rank my variants by impact" or "which are HIGH impact?"

**Do NOT fire when the user wants:**

- Priority tiers, or has a `.vcf.gz` or `.bcf` file: `variant-annotation`
- An ACMG class with criteria: `clinical-variant-reporter`
- A 23andMe or AncestryDNA file read: `clinical-variant-prioritizer` or `pharmgx-reporter`
- A count from a VCF that already carries consequence and frequency: `rare-high-impact-variants`
- Drug advice: `pharmgx-reporter`. Copy-number variants: `cnv-acmg-classifier`

## Why This Exists

- **Without it**: people paste variants into the VEP, ClinVar and gnomAD sites one at a time, or trust remembered
  classifications. Both go wrong at sites with several ALT alleles, where only one of them may be pathogenic.
- **With it**: one request per 200 variants returns all three sources, matched to the exact allele, and every variant
  that got no answer is listed as such.
- **Compared with `variant-annotation`**: this skill has no packages to install, writes a readable section per variant and
  sets no tiers. Use the other for larger files, tiers and figures.

## Core Capabilities

1. Checks the VCF line by line and names the first malformed line.
2. Splits sites with several ALT alleles and annotates each one.
3. Reads the first sample's genotype and does not rank alleles the person does not carry.
4. Refuses a file whose header says another build than `--assembly`.
5. Works from a saved VEP result, so no variant has to leave the computer.

## Scope

It annotates and ranks. It does not call variants, assign ACMG criteria, judge inheritance, check read quality, or
decide what a variant means for a person.

## Input Formats

| Format | Extension | Required fields | Example |
|---|---|---|---|
| VCF v4.x | `.vcf` | the eight fixed columns, `#CHROM` to `INFO` | `17 43063931 . G A . PASS .` |
| VEP result | `.json` | Ensembl VEP JSON, a list with `input` on each entry | saved reply of the VEP region endpoint |

FORMAT and sample columns are optional and must match the header width. Use `.` for a missing value. A malformed file, or
one with no variant record, stops with a nonzero exit before anything is written.

## Workflow

1. **Check the build.** Read `##reference` and `##contig`. If the file does not say, ask the user. The wrong build returns
   real annotations for the wrong places. Pass `--assembly GRCh37` for hg19 data.
2. **Check consent.** Live mode sends position and alleles to Ensembl (EMBL-EBI), not the sample name. If the file is from a
   patient and the user has not agreed, ask, or use `--vep-json` with a result they already have.
3. **Run the script.** Run it even when you expect the network to be blocked, so the failure is the tool's and not a guess.
4. **If the lookup fails**, the script exits with 1 and writes no report. Say so and stop. Do not fill in genes,
   ClinVar terms or frequencies from memory.
5. **Read "Read This First"** in `report.md`. It names variants without an annotation, alleles not carried and an unstated build.
6. **Answer from the table**, with the ClinVar term as written and the frequency. "Conflicting" is not pathogenic.
7. **State the limits**: which variants were not annotated, and that genes or variants outside the file were not looked at.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder) and write to the user's folder.

```bash
python skills/vcf-annotator/vcf_annotator.py --input /path/variants.vcf --output /path/vcf_report

# hg19 coordinates
python skills/vcf-annotator/vcf_annotator.py --input /path/old.vcf --assembly GRCh37 --output /path/vcf_report

# no network: use a saved VEP result
python skills/vcf-annotator/vcf_annotator.py --input /path/variants.vcf --vep-json /path/vep.json --output /path/vcf_report

# through the runner, which accepts only --input, --output and --demo for this skill
python clawbio.py run vcf-annotator --input /path/variants.vcf --output /path/vcf_report
```

| Flag | Meaning |
|---|---|
| `--input` | VCF to annotate |
| `--output` | Output folder, default `vcf_report` |
| `--assembly` | `GRCh38` (default) or `GRCh37` |
| `--vep-json` | Saved VEP result, used in place of the network |
| `--demo` | Built-in variants, no network |

## Demo

```bash
python clawbio.py run vcf-annotator --demo
```

It covers five real variants (BRCA2 c.5946del, BRCA1 p.Arg1699Trp, CFTR p.Phe508del, APOE p.Cys130Arg, MTHFR p.Ala222Val) and
prints `5 variants, 5 annotated | HIGH: 1 | Pathogenic: 3`. The saved report is in `examples/demo_output/report.md`.

## Algorithm / Methodology

1. **Parse**: one entry per ALT allele. `<NON_REF>` and `*` are not annotated.
2. **Request**: `POST /vep/homo_sapiens/region`, up to 200 variants at a time. Shared leading bases are trimmed from
   indels. If Ensembl rejects a batch for one bad variant, the batch is halved until that variant is found.
3. **Match**: each reply is matched to its variant by the text that was sent, never by order.
4. **Transcript**: MANE Select, else Ensembl canonical, else the most severe consequence.
5. **ClinVar**: the terms Ensembl gives for this ALT allele, not for the site.
6. **gnomAD**: the higher of the exome and genome frequency. No record is shown as N/A.
7. **Rank**: impact (`HIGH`, `MODERATE`, `LOW`, `MODIFIER`), then ClinVar pathogenic, then lower frequency.

Impact classes come from Ensembl's consequence table. The script applies no frequency cut-off.

## Example Queries

- "Annotate the variants in my_sample.vcf"
- "Which variants in this VCF does ClinVar call pathogenic?"
- "I have VEP output for this file already. Rank it by impact."

## Example Output

From `--demo`:

```markdown
**Assembly**: GRCh38
**Total variants**: 5 (5 annotated)
**HIGH impact**: 1 | **MODERATE**: 4 | **LOW**: 0
**ClinVar Pathogenic/Likely Pathogenic**: 3 | **Conflicting**: 2

| # | Gene | Variant | Genotype | Consequence | Impact | ClinVar | gnomAD AF |
|---|------|---------|----------|-------------|--------|---------|-----------|
| 1 | BRCA2 | 13:32340300 GT>G | not given | frameshift_variant | **HIGH** | Pathogenic | 0.000291 |
| 2 | BRCA1 | 17:43063931 G>A | not given | missense_variant | **MODERATE** | Pathogenic | 2.39e-05 |
| 3 | CFTR | 7:117559590 ATCT>A | not given | inframe_deletion | **MODERATE** | Pathogenic | 0.00789 |
```

## Output Structure

```
output_directory/
├── report.md             # ranked table and detail sections
├── result.json           # counts, build, source, notes
├── results.json          # every variant with all fields
├── tables/variants.csv
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

Python 3.12 or newer. `cyvcf2` is used to read the file if it happens to be installed; results are the same without it.

## Gotchas

- **You will want to call a variant pathogenic because the position is known.** ClinVar terms belong to one ALT allele. At
  BRCA2 13:32398437, C>A is a pathogenic stop and C>T is benign. Quote the row for the allele the person carries.
- **You will want to treat HIGH as harmful.** Impact is the type of change. BRCA2 p.Lys3326Ter is HIGH and benign, while CFTR
  p.Phe508del is MODERATE and causes cystic fibrosis.
- **You will want to read N/A as "very rare".** It means gnomAD gave no record. The site may be poorly covered.
- **You will want to count "Conflicting classifications" as pathogenic.** The word is in the text, but submitters disagree.
- **You will want to answer from memory when Ensembl cannot be reached.** Report the failure and offer `--vep-json`.
- **You will want to say "nothing pathogenic" after a partial run.** Read the count of variants without an annotation first.

## Safety

- Live mode sends variant positions and alleles to Ensembl. Rare variants together can identify a person, so get agreement first.
- ClinVar terms come without review stars. One old submission reads like an expert panel. Before anyone acts on a
  pathogenic term, open the ClinVar record and have the variant confirmed in an accredited laboratory.
- A list with no pathogenic variant does not rule out a hereditary disease: large deletions, uncovered exons and
  variants outside the file are not seen.
- *ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses.
  Consult a healthcare professional before making any medical decisions.*

## Agent Boundary

The script looks up, matches and ranks. The agent checks build and consent, runs it and explains the result. The agent must
not supply a gene, ClinVar term, frequency or rsID that is not in the output, and must not turn a rank into a diagnosis.

## Integration with Bio Orchestrator

The orchestrator sends "variant annotation" requests here. Results can go on to `clinical-variant-reporter` (ACMG class),
`lit-synthesizer` (papers on a gene) or `variant-annotation` (tiers and figures).

## Maintenance

Check each month that both Ensembl hosts answer and that the reply still has `clin_sig_allele`, `mane_select` and
`frequencies`. Update the demo values when ClinVar changes a class.

## Citations

- McLaren et al. 2016, [The Ensembl Variant Effect Predictor](https://doi.org/10.1186/s13059-016-0974-4)
- [Ensembl REST API: VEP region](https://rest.ensembl.org/documentation/info/vep_region_post)
- [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) and [gnomAD](https://gnomad.broadinstitute.org/), both read through Ensembl
