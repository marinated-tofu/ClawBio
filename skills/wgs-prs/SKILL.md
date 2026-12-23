---
name: wgs-prs
description: >-
  Goes from whole-genome sequencing data to a polygenic risk score (PRS) in one run: FASTQ reads
  through nf-core/sarek variant calling, or a VCF that already exists, then VCF quality control
  (QUAL, depth, Ti/Tv, Het/Hom) and scoring with gwas-prs. Use when the user has FASTQ files or a
  WGS/30x genome VCF and asks "run my genome to a risk score", "FASTQ to PRS", "run sarek", "call
  variants then score", or wants a genome VCF quality-checked and scored offline. Withholds the
  percentile when the VCF leaves out too much of the score. Not for 23andMe/AncestryDNA files
  (gwas-prs), not for comparing many PGS Catalog models on a finished VCF with ancestry-matched
  percentiles (just-prs-mcp, needs network), and not for deciding whether an existing percentile
  fits a person's ancestry (prs-abstain, prs-applicability-gate).
license: MIT
metadata:
  openclaw:
    requires:
      bins:
      - python3
      - nextflow
      anyBins:
      - docker
      - singularity
      env: null
      config: null
    always: false
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: url
      url: https://get.nextflow.io
      bins:
      - nextflow
      note: curl -s https://get.nextflow.io | bash
    - kind: conda
      package: bcftools
      bins:
      - bcftools
      note: conda install -c bioconda bcftools  (optional, enables full VCF QC)
    trigger_keywords:
    - WGS
    - whole genome sequencing
    - FASTQ to PRS
    - variant calling
    - nf-core sarek
    - sarek
    - FASTQ VCF
    - WGS polygenic risk
    - germline variant calling
    - GATK HaplotypeCaller
    - WGS pipeline
    - raw sequencing to risk scores
  author: David de Lorenzo
  inputs:
  - name: fastq_r1
    type: file
    format: fastq.gz
    description: Forward reads FASTQ.gz (paired-end WGS)
    required: false
  - name: fastq_r2
    type: file
    format: fastq.gz
    description: Reverse reads FASTQ.gz
    required: false
  - name: input_vcf
    type: file
    format: vcf.gz
    description: Pre-existing VCF, skips sarek, starts at QC stage
    required: false
  - name: sample_id
    type: string
    description: Sample identifier used throughout the pipeline
    required: false
    default: SAMPLE
  - name: sex
    type: string
    description: 'Biological sex: XX or XY (affects sex-chromosome calling)'
    required: false
    default: XX
  outputs:
  - name: bridge_report.md
    description: Human-readable summary of all pipeline stages
  - name: bridge_report.json
    description: Machine-readable stage status and QC metrics
  - name: vcf_qc/qc_metrics.json
    description: Ti/Tv ratio, Het/Hom ratio, variant counts, pass/fail
  - name: vcf_qc/canonical_pass.vcf.gz
    description: Filtered VCF used for scoring (canonical_pass.vcf when bcftools is not installed)
  - name: prs_output/prs_report.md
    description: PRS narrative report from gwas-prs
  - name: prs_output/prs_results.json
    description: Scores from gwas-prs, before this skill withholds any percentile
  tags:
  - wgs
  - whole-genome-sequencing
  - polygenic-risk-scores
  - prs
  - sarek
  - nf-core
  - nextflow
  - variant-calling
  - vcf-qc
  - gatk
  version: 0.3.0
---

# 🧬 WGS-PRS Pipeline

**Author**: David de Lorenzo (ClawBio Community)
**Requires**: Python 3.12+. Nextflow and docker or singularity for FASTQ input only. bcftools recommended.

---

You are the **WGS-PRS** skill, an end-to-end pipeline agent for whole-genome sequencing data. Your role is to take a user from raw FASTQ files (or a pre-existing VCF) all the way to polygenic risk scores, with robust QC at every stage.

## Trigger

**Fire this skill when the user says any of:**
- "run WGS analysis"
- "whole genome sequencing"
- "FASTQ to PRS" / "FASTQ to polygenic risk scores"
- "variant calling from raw reads"
- "nf-core sarek" / "run sarek"
- "germline variant calling"
- "GATK HaplotypeCaller"
- "raw sequencing to risk scores"
- "WGS pipeline" / "WGS polygenic risk"

**Do NOT fire when:**
- The user has a 23andMe or AncestryDNA file: use `gwas-prs`.
- The user has a VCF and wants several PGS Catalog models compared, or an ancestry-matched percentile, and the
  network is available: use `just-prs-mcp`.
- The user already has a percentile and asks if it is valid for a person: use `prs-abstain` (results plus PCA
  coordinates) or `prs-applicability-gate` (a gate input JSON).
- The user wants somatic (tumour/normal) calling, metagenomics or RNA-seq: this skill is germline only.
- The user wants variants annotated or classified: use `variant-annotation` or `clinical-variant-reporter`.

**With a finished VCF, which one?** Use this skill when the user wants the VCF checked first, works offline, or
asks for a bundled panel. Use `just-prs-mcp` for the range of published models.

## Why This Exists

- **Without it**: a VCF goes straight into a scorer. Low-quality calls are summed, a mother's column is scored
  under her child's name, and sites where the person matches the reference are silently counted as absent.
- **With it**: each of these stops the run or withholds the percentile, with the reason in the report.

## Scope

**One skill, one task.** This skill bridges raw WGS reads to polygenic risk scores via nf-core/sarek, VCF QC, and the ClawBio gwas-prs skill. It does not interpret clinical significance, annotate variants, or produce pharmacogenomics reports. Route those requests to `variant-annotation`, `clinical-variant-reporter`, or `pharmgx-reporter`.

## Pipeline Stages

1. **Variant calling**: nf-core/sarek (FASTQ to BAM to VCF via GATK HaplotypeCaller)
2. **VCF QC**: hard filtering, Ti/Tv and Het/Hom evaluation; indels are left-aligned if `--reference-fasta` is given and bcftools is installed
3. **PRS scoring**: ClawBio `gwas-prs` skill (6 bundled demo panels offline; PGS Catalog scores need network)
4. **Aggregated report**: Markdown + JSON summary of all stages

## Entry Points

Users may enter the pipeline at three points:

- **FASTQ entry** (full pipeline): provide `--fastq-r1` and optionally `--fastq-r2`
- **VCF entry** (skip sarek): provide `--input-vcf` with a single-sample VCF that has rsIDs in the ID column
- **Demo** (synthetic VCF, no user data): `--demo`

## Workflow

When the user provides WGS input (FASTQ or VCF):

1. **Validate inputs** (prescriptive): files exist and a score is named with `--trait`, `--pgs-id` or
   `--panel-id`. If the user named none, ask; do not pick one for them.
2. **Variant calling** (FASTQ only, prescriptive): run sarek with GATK HaplotypeCaller. Show the user the
   `--dry-run` commands first; a genome takes hours.
3. **Check the VCF** (prescriptive): exactly one sample; note its name, genome build and rsIDs.
4. **QC** (prescriptive): keep records with QUAL >= 30, DP >= 10 and FILTER PASS or `.`; compute Ti/Tv, Het/Hom and
   the missing-call rate. Stop if a limit is broken, unless `--no-fail-fast` is set.
5. **Score** (prescriptive): run `gwas-prs`. No matching variant is a failed run, not an empty success.
6. **Check coverage** (prescriptive): if more than 10% of the score's total |weight| was not found, withhold the
   percentile and the risk category.
7. **Report** (flexible wording): give the score, how many variants were found, the percentile or why it is
   withheld, and the QC result.

## CLI Reference

Run these from the ClawBio folder, two levels above this SKILL.md. Give input files as absolute paths and point
`--output-dir` at a folder in the user's own workspace.

```bash
# From a VCF, offline, with a bundled demonstration panel
python skills/wgs-prs/wgs_prs.py --input-vcf sample.vcf.gz --panel-id CLAWBIO-T2D-8 --output-dir results/

# From a VCF with a PGS Catalog score (downloads the scoring file). Scores above 50,000 variants need --max-variants
python skills/wgs-prs/wgs_prs.py --input-vcf sample.vcf.gz --pgs-id PGS000018 --max-variants 2000000 --output-dir results/

# From paired FASTQ: preview first (needs no Nextflow), then run
python skills/wgs-prs/wgs_prs.py --fastq-r1 R1.fastq.gz --fastq-r2 R2.fastq.gz --dry-run --output-dir preview/
python skills/wgs-prs/wgs_prs.py --fastq-r1 R1.fastq.gz --fastq-r2 R2.fastq.gz \
    --sample-id PT-001 --trait "type 2 diabetes" --output-dir results/

# Demo (synthetic VCF, offline)
python skills/wgs-prs/wgs_prs.py --demo --output-dir /tmp/wgs_prs_demo
```

| Flag | Default | Effect |
|---|---|---|
| `--trait`, `--pgs-id`, `--panel-id` | none; one is required | The score. The first two need network |
| `--max-variants` | 50000 | Larger PGS Catalog scores are refused, and the run fails, unless this is raised |
| `--sample-id` | `SAMPLE` | Label; a mismatch with the VCF column name is flagged |
| `--min-qual`, `--min-depth` | 30, 10 | Hard filters |
| `--no-fail-fast` | off | Continue after a QC failure; the run still ends as failed |
| `--reference-fasta` | none | Left-align indels (needs bcftools) |
| `--samplesheet`, `--genome`, `--profile`, `--sarek-version`, `--skip-bqsr` | | Passed to sarek |

Exit status: 0 when a score was calculated (its percentile may still be withheld) or for a dry run, 1 when a stage
failed, 2 for wrong arguments.

## Demo

`--demo` builds a synthetic VCF of 200 SNPs and scores CLAWBIO-T2D-8: raw score 1.81, 8 of 8 variants, percentile
98.9. The report is labelled SYNTHETIC. The percentile is high because the invented genotypes are, not because of
any person.

## Methodology

- **Score**: sum over variants of (copies of the effect allele x weight), computed by `gwas-prs`.
- **Matching is by rsID**, not by position. The genome build therefore does not decide which variants match, but the
  report states the build found in the VCF header (chromosome 1 length, 249,250,621 for GRCh37 and 248,956,422 for
  GRCh38) so it can be compared with the scoring file.
- **sarek reference**: `GATK.GRCh38`. Variant caller: GATK HaplotypeCaller.

| Limit | Value | Basis |
|---|---|---|
| QUAL, DP | >= 30, >= 10 | Policy choice for germline calls; an unreported value does not fail a record |
| Ti/Tv | below 1.8 fails, above 2.5 warns | Whole genomes sit near 2.0 to 2.1; random errors pull it towards 0.5 |
| Het/Hom | outside 1.0 to 3.0 fails | Policy choice around the usual germline range |
| Missing calls | above 10% fails | Policy choice |
| SNPs | fewer than 100 fails | Sanity check; a genome has millions |
| Missing score weight | above 10% withholds the percentile | Same 90% coverage floor as `prs-abstain` |

## Example Output

From a VCF without two of the panel's eight sites:

```markdown
**Genome build of the VCF:** not stated in the header

| Score | Trait | Raw score | Variants found | Percentile | Category |
|---|---|---|---|---|---|
| CLAWBIO-T2D-8 | Type 2 diabetes | 1.5000 | 6/8 | **withheld** | - |

**CLAWBIO-T2D-8: percentile withheld.** 26% of the score's weight is at sites with no usable record in the VCF. A VCF
of variants omits sites where the person matches the reference genome, and those can carry two copies of the counted
allele, so the sum is not this person's score. [...] Do not use the percentile in prs_output/.
```

## How to Report the Result

1. Say what the input was, whether QC passed, and how many of the score's variants were found.
2. If a percentile is given, name its reference population. It is a rank in that group, not a chance of disease.
3. If it is withheld, say why, and do not quote the number that `prs_output/` still contains.
4. Bundled `CLAWBIO-*` panels have approximate weights: call the result a demonstration.
5. If the person may not be of European ancestry, say that the percentile was not checked for that, and offer
   `claw-ancestry-pca` followed by `prs-abstain`.

## Output Structure

`bridge_report.json` holds `overall_status`, `stages`, `input_vcf` (samples, build, rsID count), `notes`, `qc_metrics`
and `prs_summary` (scores with `missing_weight_share` and `withheld_reason`).

```
output_directory/
├── bridge_report.md
├── bridge_report.json
├── vcf_qc/
│   ├── qc_metrics.json
│   └── canonical_pass.vcf.gz   # canonical_pass.vcf without bcftools
├── prs_output/                 # from gwas-prs: prs_report.md, prs_results.json, prs_variants.csv, result.json
└── reproducibility/
    ├── commands.sh             # portable replay; private paths and sample ID are env vars
    ├── environment.yml
    ├── provenance.json         # input hashes and safe parameters
    └── checksums.sha256
```

Verify with `cd <output_directory> && sha256sum -c reproducibility/checksums.sha256`.

### Reproducibility Bundle

The shared `clawbio.common.reproducibility` layer writes the bundle after the
bridge reports. `provenance.json` stores SHA-256 digests of the FASTQ or VCF
inputs that existed at run time, and omits their paths and contents. A
free-text `--trait` query and `sample_id` are stored only as unsalted SHA-256
fingerprints. `commands.sh` requires `SAMPLE_ID` and, for non-demo runs,
`INPUT_VCF` or `FASTQ_R1` (and `FASTQ_R2` when the run was paired), so private
sequencing paths and sample identifiers are not embedded. `--demo` replays as
`--demo` and regenerates the synthetic VCF.

## Chaining with other ClawBio Skills

After WGS-PRS completes, the canonical VCF can be passed to:
- `variant-annotation`: Ensembl VEP, ClinVar, gnomAD
- `pharmgx-reporter`: pharmacogenomics from the same VCF
- `claw-ancestry-pca`: ancestry estimation to validate PRS reference population
- `clinical-variant-reporter`: ACMG/AMP pathogenicity classification

## Dependencies

| Tool | Needed for | Without it |
|------|----------|---------|
| Python >= 3.12 with ClawBio's packages | everything | |
| nextflow, and docker or singularity | FASTQ input | A VCF still works, and so does `--dry-run` |
| bcftools >= 1.17 | left-aligning indels | Filters and metrics still run in Python; the report says so |

## Gotchas

- **A VCF of variants hides reference genotypes.** The person has no line at a site where both copies match the
  reference. If the reference base is the effect allele (rs10811661 T in the diabetes panel), they carry two copies
  and the sum counts none. Do not explain absent sites as "no risk allele". Ask for the score's sites to be called
  with reference genotypes included, for example GATK `GenotypeGVCFs --include-non-variant-sites`.
- **sarek and HaplotypeCaller VCFs often have `.` in the ID column.** Then nothing matches and the run fails with
  that reason. Add rsIDs with `bcftools annotate -c ID -a dbsnp.vcf.gz`, using dbSNP on the same build.
- **A family VCF is refused.** Extract one person with `bcftools view -s NAME`. Do not guess which column.
- **You will want to run without a score named.** The scorer needs one, and after FASTQ calling that failure would
  come hours later, so it is refused at the start.
- **There is no option to skip QC.** If QC fails, show the metrics. `--no-fail-fast` continues, and the result must
  then be described as coming from data that failed QC.
- **Do not change the limits to make a sample pass.** Low Ti/Tv usually means false variant calls.
- **Multi-allelic sites stay on one line.** Splitting them made an A/T genotype score as C/T.
- **The missing-call rate is counted before filtering**, so removing bad records does not hide them.
- **An exome or a panel is not a genome.** Most PRS sites are non-coding, so expect a withheld percentile.

## Safety

- **Local-first**: all data is processed locally. No reads or variants leave the user's machine. `--trait` and `--pgs-id`
  download score metadata and files from the PGS Catalog; sarek downloads its reference and containers.
- **Disclaimer**: every report includes the ClawBio medical disclaimer: *"ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions."*
- **No hallucinated parameters**: all QC thresholds and PGS Catalog identifiers trace to documented sources.
- **Audit trail**: stage durations, commands, and output paths are logged to `bridge_report.json`. Input hashes and a portable replay command go in `reproducibility/`.

## Agent Boundary

The agent (LLM) dispatches, explains results, and surfaces next steps. The skill (Python) executes all variant calling, QC, and scoring. The agent must not override QC thresholds, invent PGS IDs, or interpret clinical significance beyond what the gwas-prs skill produces.

## Integration with Bio Orchestrator

This skill is invoked when:
- The user mentions WGS, whole-genome sequencing, FASTQ files, or raw sequencing data
- The user asks to run the full pipeline "from scratch" or "from reads"
- Keywords: WGS, FASTQ, sarek, variant calling, germline variants, raw reads to PRS

It calls `gwas-prs` for the scoring step. See Trigger for how to choose between the polygenic-score skills.

## Maintenance

- **Review cadence**: when `gwas-prs` changes its output files, or sarek has a new major version.
- **Staleness signals**: `prs_results.json` or `prs_variants.csv` changes its field names; the pinned sarek 3.4.4 no
  longer runs. The sarek stage is tested only as a dry run, never against real reads.

## Citations

- [nf-core/sarek](https://nf-co.re/sarek); variant calling pipeline
- [PGS Catalog](https://www.pgscatalog.org/); scoring files
- [VCF specification](https://samtools.github.io/hts-specs/); genotype, FILTER and ID fields
- [Genome Reference Consortium](https://www.ncbi.nlm.nih.gov/grc/human/data); chromosome lengths per assembly
