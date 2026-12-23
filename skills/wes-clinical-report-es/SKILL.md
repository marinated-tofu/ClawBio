---
name: wes-clinical-report-es
description: >-
  Turn a finished whole-exome (WES) markdown report written in English into a clinical-style PDF in Spanish: portada,
  interpretación de resultados, variantes de ClinVar, farmacogenómica, limitaciones y aviso. Use when the user asks for an
  "informe clínico WES", "informe del exoma en español", "PDF en español para la consulta", or a Spanish version of an exome
  report, and has <Sample>_WES_Report.md files. Input is the English markdown report, not a VCF or BAM: use
  variant-annotation or clinical-variant-reporter for those. For a PDF in English use wes-clinical-report-en.
license: PROPRIETARY
metadata:
  version: 1.1.0
  author: Manuel Corpas
  domain: clinical-genomics
  tags:
  - WES
  - exome
  - clinical-report
  - spanish
  - pharmacogenomics
  - PDF
  - ANNOVAR
  inputs:
  - name: WES markdown report
    type: file
    format:
    - md
    required: true
    description: Structured WES report with numbered sections 1 to 7 (see Input Format)
  - name: Logos
    type: file
    format:
    - jpg
    - png
    required: false
    description: Left and right institutional logos for the cover and page headers
  - name: Ancestry folder
    type: directory
    format:
    - json
    required: false
    description: Folder holding ancestry_results.json, for section 8
  outputs:
  - name: Clinical PDF report
    type: file
    format:
    - pdf
    description: One A4 PDF in Spanish per sample
  - name: result
    type: file
    format:
    - json
    description: Status, findings and warnings for each sample
  demo_data:
  - path: examples/demo_WES_Report.md
    description: Synthetic report, not a real person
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
    min_python: '3.10'
    dependencies:
    - reportlab
    private: true
    trigger_keywords:
    - informe clinico WES
    - informe exoma espanol
    - informe clínico del exoma
    - clinical report spanish
    - exome PDF report spanish
---

# WES Clinical Report (Spanish)

You turn a finished exome report in markdown into a PDF in Spanish that a clinician can read. You do not call, annotate or
classify variants: the PDF can only be as right as its input.

## Trigger

**Fire this skill when the user says any of:**
- "informe clínico del exoma en español" / "informe clínico WES"
- "saca el PDF en español de este exoma para la consulta"
- "clinical exome report in Spanish"
- "genera los informes de todas las muestras de esta carpeta"

**Do NOT fire when:**
- The PDF should be in English: use `wes-clinical-report-en`
- The user has a VCF and no report yet: use `variant-annotation`, then `clinical-variant-reporter` for ACMG classification
- The user wants to know what a drug response genotype means: use `pharmgx-reporter`

## Why This Exists

- **Without it**: findings are copied by hand from pipeline output, and copying drops rows and swaps samples
- **With it**: every table row is carried over, and gaps and contradictions in the input are printed on page 1
- **Why ClawBio**: it states only what the input says, and says when the input does not support a conclusion

## Scope

**One skill, one task**: markdown WES report in, PDF in Spanish out.

## Workflow

1. **Check the input**: it must be a `<Sample>_WES_Report.md` with the numbered sections below. A VCF, a spreadsheet or a
   PDF is not input for this skill.
2. **Run the script** from the ClawBio folder (two levels above this SKILL.md), with absolute paths and `--output` in the
   user's folder.
3. **Read every `WARNING` and `FAILED` line**, also in `result.json`. Repeat each to the user; they change what may be concluded.
4. **Open the PDF** and check the sample ID, genome build and number of ClinVar findings against the input.
5. **Tell the user** where the PDF is, the main findings with their classification and copy number, and the warnings.

## CLI Reference

```bash
cd <ClawBio folder>
S=skills/wes-clinical-report-es/wes_clinical_report_es.py
python $S --input /path/to/NX-204_WES_Report.md --output /path/to/out     # one report
python $S --report-dir /path/to/reports --output /path/to/out             # every *_WES_Report.md in a folder
python $S --report-dir /path/to/reports --samples NX-204,NX-205 --output /path/to/out
python $S --demo --output /path/to/demo                                   # bundled synthetic report
```

| Option | Meaning |
|---|---|
| `--logo-left`, `--logo-right` | Logos for the cover and page headers. None are printed by default; a missing file is an error |
| `--ancestry-dir` | Folder with `ancestry_results.json`: `{"<sample>": {"n_markers": 1200, "proportions": {"European": 80.0}}}` |
| `--prepared-by` | Name printed as the person who prepared the report. Use only a name the user gives for this purpose |

The exit code is 1 if any requested report could not be made; reports that did work are still written.

## Input Format

```markdown
# Whole Exome Sequencing Report: NX-204
> **Project** ... | **Platform** ... | **Capture** ... | **Reference** GRCh38/hg38
## 1. Exome Summary                       (table: Metric | Count)
## 2. Clinically Significant Variants     (table: Gene | Variant | Zygosity | Classification | Consequence | Associated Condition)
## 3. Pharmacogenomics                    (table: Gene | Variant | Allele | Zygosity | Clinical Effect | Affected Medications)
## 4. Fitness and Nutrition Traits
## 5. Prioritised Rare Damaging Variants
## 6. Disease and Pathway Context
## 7. Methods
```

Column names must match; order does not matter. ClinVar labels are read in both spellings (`Likely pathogenic`,
`Likely_pathogenic`), and zygosity as `Het`/`Hom`/`Hemi`, in full, or as `0/1` and `1/1`.

## How Each Statement Is Made

| Statement in the PDF | Rule |
|---|---|
| Platform, capture kit, genome build, project | Copied from the header line; "not stated" if absent |
| Pathogenic and likely pathogenic counts | Rows of section 2, counted separately. Conflicting and uncertain rows are not counted |
| "Not assessed" | Section 2 has no classification table and no stated count of zero |
| One or two copies | Zygosity column. One copy is described as carrier status only for recessive conditions |
| Pharmacogenomic effect | The effect of the allele, with its copy number; never a metaboliser phenotype. Rows without a genotype are listed as not called |
| Elevated homozygosity | Hom/Het above 1.0. Typical is 0.5 to 0.7, as Het/Hom medians run from 1.4 to 2.0 by ancestry (Wang 2015). A ratio given as Het/Hom is inverted first |

## What is and is not translated

Section and table headings, metric names, classifications, consequences, common medicine names and the standard sentences of
the pipeline are translated from fixed dictionaries, never by a model. Disease names, free text the dictionaries do not
know, gene symbols and HGVS names stay as written. Read the PDF before it goes out and tell the user which English phrases
remain. To translate one more phrase, add it to the dictionaries at the top of the script.

Counts are written `25 432`, because `25,432` reads as a decimal in Spanish. "Damaging" by prediction is translated
"dañina (predicción)", never "patogénica": software prediction is weaker than a ClinVar pathogenic classification.
Reply to the user in Spanish when they write in Spanish.

## Example Output

First page of the demo PDF, shortened:

```
Secuenciación del Exoma Completo                                [ DEMO ]
Illumina NovaSeq PE150 | Xplus WES (60.5 Mb) | GRCh38/hg38
  25 432 SNPs Totales | 11 234 Missense | 85 Stopgain | 245 Raras dañinas (pred.) | 8 ClinVar P/PP

Interpretación de resultados
El análisis del exoma de DEMO enumera 8 variante(s) clasificadas en ClinVar como patogénicas (7) o probablemente
patogénicas (1), en: BRCA2, MUTYH, GJB2, SERPINA1, HFE, DPYD, MEFV, GAA.
En homocigosis (ambas copias afectadas, por lo que puede haber una enfermedad recesiva): GJB2.
En heterocigosis (una copia afectada): BRCA2, MUTYH, ... una sola copia suele indicar estado de portador, no enfermedad
```

The run also prints, for example:

```
  WARNING  NX-311: The input names both GRCh37/hg19 and GRCh38/hg38. Confirm the genome build before using any coordinate or annotation in this report.
  FAILED   NX-402: sample mismatch: the file is named 'NX-402' but its heading says 'NX-420'. ...
```

## Output Structure

```
<output_dir>/
├── <Sample>_Informe_Clinico_WES.pdf   # one per sample (demo: demo_Informe_Clinico_WES.pdf)
├── result.json                 # status, findings and warnings per sample
└── reproducibility/
    ├── commands.sh             # repeats this run
    ├── environment.yml         # Python environment
    └── checksums.sha256        # SHA-256 of every file above
```

## Interpreting the Result

- **No pathogenic variants listed** means none in this exome's coding regions with today's ClinVar. It does not rule out a
  genetic cause: repeat expansions, large deletions and deep intronic variants are missed.
- **Not assessed** means nobody looked. It is not a negative result, and must not be passed on as one.
- **One copy of a recessive variant** (CFTR, GAA, MUTYH) usually means carrier. **One copy of a dominant variant** (BRCA2,
  MSH2) can matter by itself. Look up the inheritance before you explain a finding.
- **Rare damaging variants** are software predictions and are not a diagnosis.

## Gotchas

- **You will want to answer "nothing was found" when section 2 is missing. Do not.** Say it was not assessed, and that the
  ClinVar step has to be found or repeated.
- **You will want to pick a genome build when the report names two. Do not.** A position in the wrong build is a different
  place. Ask for the VCF header or the pipeline log.
- **You will want to rename a file to get past the sample mismatch error. Do not.** The results may belong to another
  person. The user has to find out which ID is right.
- **You will want to call CYP2C19 \*2 or CYP2D6 \*4 with one copy a slow metaboliser, because the table says "Slow
  metaboliser". Do not.** That is the allele's effect. One copy with a normal second allele is an intermediate metaboliser.
- **You will want to read "no call" as normal. Do not.** An uncalled DPYD marker says nothing about fluorouracil safety.
- **Long tables stop at 20 rows in sections 1 and 4 to 6**, with a note giving the total. Sections 2 and 3 are always complete.

## Safety

- Everything runs locally; the PDF and `result.json` contain genetic findings, so keep them in the user's folder.
- The PDF carries this notice, and there is no option to remove it: *ClawBio is a research and educational tool. It is not a
  medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical
  decisions.* Do not edit it out, and do not add an approval, signature or validation that has not happened. If an insurer
  or clinic needs a diagnostic report, it has to come from an accredited laboratory (for example ISO 15189).
- Findings need confirmation by an independent method before anyone acts on them.

## Agent Boundary

The script writes the PDF. The agent checks the input, passes on the warnings and explains. It must not write findings that
are not in the input, reclassify a variant, or build a PDF by other means to avoid a warning.

## Chaining Partners

- `variant-annotation` and `clinical-variant-reporter`: annotate and classify before the markdown report is written
- `pharmgx-reporter`: diplotypes and phenotypes, which this report cannot give
- `wes-clinical-report-en`: the same report in English

## Dependencies

`reportlab` >= 4.0 (see `requirements.txt`).

## Maintenance

- **Review cadence**: quarterly, with ClinVar releases
- **Staleness signals**: new ClinVar label spellings, changed section titles in the pipeline, English phrases left in the PDF
- **Deprecation**: archive if the markdown report format is retired
- This skill is marked private: its licence is proprietary and it is not for redistribution.

## Citations

- [ClinVar classification labels](https://www.ncbi.nlm.nih.gov/clinvar/docs/clinsig/): the terms read from section 2
- [Wang et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4308666/), Bioinformatics 31:318: het/hom ratios by ancestry
- [CPIC](https://cpicpgx.org/): allele functions and phenotypes
- Corpas et al. 2021, Frontiers in Genetics 12:535123: evidence grades in section 4
