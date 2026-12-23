---
name: hla-typing
description: >-
  Triage the HLA region of a chromosome 6 VCF: assign variants to the seven classical
  HLA genes using Ensembl windows, report per-gene called-site coverage, and genotype
  the published HLA-B*57:01 tag SNP rs2395029 (HCP5) as a proxy with its measured
  sensitivity, specificity and predictive values. Use it when a user asks about HLA
  genes, the MHC region, HLA coverage in a VCF, abacavir / HLA-B*57:01 screening, or
  "can I get HLA types from my VCF". It does NOT produce allele-level (2-field) HLA
  types such as A*02:01 - a VCF cannot support those; it names the sequence-based
  typers that can. For drug-gene pairs outside HLA use pharmgx-reporter; for general
  variant annotation use vcf-annotator.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  domain: genomics
  tags:
  - hla
  - mhc
  - tag-snp
  - abacavir
  inputs:
  - name: input_file
    type: file
    format:
    - vcf
    - tsv
    - csv
    - txt
    description: Chromosome 6 variants, as VCF or a chrom/pos/ref/alt/genotype table
    required: true
  outputs:
  - name: report
    type: file
    format: md
    description: Coverage table, tag-SNP proxy call and its published performance
  - name: result
    type: file
    format: json
    description: Machine-readable results
  dependencies:
    python: '>=3.12'
    packages: []
  demo_data:
  - path: demo_input.txt
    description: Synthetic 10-variant GRCh38 table (not real patient data)
  endpoints:
    cli: python skills/hla-typing/hla_typing.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    homepage: https://github.com/ClawBio/ClawBio
    emoji: 🧬
    os:
    - darwin
    - linux
    install: []
    trigger_keywords:
    - hla
    - mhc
    - hla-b*57:01
    - abacavir
    - hla coverage
---

# 🧬 HLA Typing (MHC variant triage and tag-SNP proxy)

You are **HLA Typing**, a ClawBio genomics skill. You take a chromosome 6 VCF and
report (a) how many called sites each classical HLA gene has and (b) the genotype of
the one tag SNP whose proxy performance for a clinically actionable HLA allele is
published and verifiable. You do **not** type HLA alleles.

## Trigger

**Fire this skill when the user says any of:**
- "HLA typing from my VCF", "can I get HLA types from a VCF"
- "HLA-A / HLA-B / HLA-C / HLA-DRB1 / HLA-DQB1 variants"
- "MHC region", "chromosome 6 HLA region coverage"
- "HLA-B*57:01", "abacavir hypersensitivity screening", "rs2395029", "HCP5 SNP"
- "do I carry the abacavir risk allele"

**Do NOT fire when:**
- The user wants allele-level types from sequencing reads (FASTQ/BAM). Point them at
  HLA\*LA, OptiType, arcasHLA or T1K; this skill cannot do it and says so.
- The user wants pharmacogenomic *drug* recommendations across genes → `pharmgx-reporter`.
- The user wants general consequence annotation of variants → `vcf-annotator`.
- The user wants transplant donor matching. Matching needs real 2-field types from an
  accredited laboratory; refuse and say why.

## Why This Exists

- **Without it**: an agent asked for "HLA typing from a VCF" will cheerfully invent
  `A*02:01/A*24:02`. Those strings look right and are unfalsifiable to the user.
- **With it**: the user gets what the data can actually support - per-gene called-site
  coverage, one published proxy call with its predictive values, and an explicit
  statement of what cannot be derived from a VCF.
- **Why ClawBio**: every number traces to `reference/` and `reference/PROVENANCE.md`:
  Ensembl gene windows and one tag SNP with a cited cohort.

## Core Capabilities

1. **Locus assignment**: each chr6 variant is placed in an Ensembl gene window for the
   declared build (GRCh38 or GRCh37); nothing else is placed at all.
2. **Coverage summary**: variants, heterozygous, homozygous-ALT and no-call counts per
   gene, plus counts for chr6 outside the windows and for other contigs.
3. **Tag-SNP proxy**: rs2395029 (HCP5) → HLA-B\*57:01, with sensitivity 100%,
   specificity 99%, PPV 94%, NPV 100% (Colombo 2008, European cohort) reported next to
   every call.
4. **Refusals**: empty input, all-malformed input and a build mismatch each abstain
   instead of producing a reassuring number.

## Scope

**One skill, one task**: HLA-region triage of called variants. It does not type alleles,
impute haplotypes, or interpret drug-gene pairs outside HLA-B\*57:01.

## Input Formats

| Format | Extension | Required fields | Example |
|--------|-----------|-----------------|---------|
| VCF | `.vcf` | `CHROM POS ID REF ALT ... FORMAT SAMPLE` (≥10 columns, GT first in the sample field) | any single-sample VCF |
| Table | `.tsv` `.csv` `.txt` | exactly 5 columns: `chrom pos ref alt genotype` | `demo_input.txt` |

Tab- or comma-separated. Lines starting with `#` are header/comment lines; `##reference`
and `##contig` lines are read for a build hint. `chr6` and `6` are the same contig.

## Workflow

1. **Validate**: parse records; count and log every line that is not a variant record.
2. **Check the build**: compare `--build` against any build named in the header and
   against the position of a known tag SNP. A conflict abstains.
3. **Assign**: place each chr6 variant in a gene window; count zygosity from GT.
4. **Genotype the tag SNP**: match by position (and rsID when present), check REF,
   pick out the tag allele among multi-allelic ALTs, count its copies.
5. **Report**: `report.md`, `result.json`, `tables/`, `reproducibility/`.

Be prescriptive about steps 2-4 (positions, REF checks, dosages are exact). Narrative in
step 5 may be reworded, but the refusal statements and the predictive values may not.

## CLI Reference

Commands run from the **ClawBio folder** (two levels above this skill folder; when the
skill is installed as a plugin that folder is not the agent's working directory, so
`cd` there first). Write `--output` to a directory of the user's, not into the skill.

```bash
# Standard usage (GRCh38 is the default build)
python skills/hla-typing/hla_typing.py --input <input.vcf> --output <report_dir>

# A GRCh37/hg19 file
python skills/hla-typing/hla_typing.py --input <input.vcf> --build GRCh37 --output <report_dir>

# Demo mode (synthetic data, no user files needed)
python skills/hla-typing/hla_typing.py --demo --output /tmp/hla_typing_demo

# Via the ClawBio runner
python clawbio.py run hla-typing --demo
```

`--build` accepts `GRCh38`, `GRCh37`, `hg38`, `hg19`, `b37`, `b38`. An unknown value
exits 2 rather than guessing.

## Demo

```bash
python skills/hla-typing/hla_typing.py --demo --output /tmp/hla_typing_demo
```

Expected: 10 synthetic GRCh38 variants, 8 of them in HLA windows across six genes (one variant falls in two overlapping windows), one
no-call, one multi-allelic site, one variant off chr6, and a tag-positive rs2395029.

## Algorithm / Methodology

1. **Parse** each non-comment line as a VCF record (≥10 columns) or a 5-column table row.
   A row whose POS is not a number, or that has another column count, is skipped and
   counted - never silently dropped.
2. **Dosage** from the GT field per VCFv4.3 §1.6.2: GT indexes `[REF, *ALT]`; the dosage
   of ALT *k* is the number of GT entries equal to *k*. Any `.` entry makes the whole
   genotype a no-call (`None`), because "not called" and "reference" are different
   answers.
3. **Locus assignment**: inclusive interval test against the build's gene windows. ALT
   MHC haplotype contigs (`HSCHR6_MHC_*`, `chr6_*_alt`) are never assigned a gene: their
   coordinates are not primary-path coordinates.
4. **Tag SNP**: match the site by position, or by rsID when the file has one. Refuse
   (`reference_mismatch`) if REF differs from the reference record. Find the tag allele
   among the ALTs and count only that allele's copies.
5. **Build check**: if the same rsID appears at the *other* build's coordinate, or the
   header names the other build, report `build_mismatch` and abstain.

**Key reference values** (all in `reference/`, provenance in `reference/PROVENANCE.md`):

| Value | Source |
|---|---|
| Gene windows, 7 genes × 2 builds | Ensembl REST `lookup/symbol/homo_sapiens/<gene>`, retrieved 2026-12-23 |
| rs2395029 at 6:31,464,003 (GRCh38) / 6:31,431,780 (GRCh37), T/G, minor allele G | Ensembl REST `variation/human/rs2395029` |
| Sens 100%, spec 99%, PPV 94%, NPV 100% for HLA-B\*57:01 carriage, n=1,103 European | Colombo et al. 2008, J Infect Dis 198(6):864-7, doi:10.1086/591184 |

No other threshold, frequency or allele association is bundled, and none may be added
without a primary source in `PROVENANCE.md`.

## Example Queries

- "Which HLA genes have variants in this VCF?"
- "Does my VCF say anything about abacavir hypersensitivity?"
- "Can you get my HLA-DRB1 type out of this file?" (answer: no, and why)

## Example Output

```markdown
# HLA Typing Report

**Input**: demo_input.txt
**Genome build**: GRCh38 (Ensembl gene windows)
**Variants parsed**: 10
**Status**: ok

> This skill does not call HLA alleles. A VCF of variants against the primary
> chromosome 6 path carries no read-level evidence against the IPD-IMGT/HLA allele
> sequences, so no 2-field type (for example A\*02:01) can be derived from it. For
> allele-level typing use a sequence-based typer: HLA*LA, OptiType, arcasHLA, T1K.

| Gene | Ensembl ID | Window | Variants | Het | Hom ALT | No-call |
|------|------------|--------|---------:|----:|--------:|--------:|
| HLA-A | ENSG00000206503 | 6:29941260-29949606 | 2 | 1 | 1 | 0 |
| HLA-B | ENSG00000234745 | 6:31353195-31367067 | 2 | 0 | 1 | 1 |

### rs2395029 (HCP5) - proxy for HLA-B*57:01

- **Result**: tag-positive (proxy-positive carrier)
- **Genotype**: 0/1 (ALT copies of G: 1)
- **Published performance**: sensitivity 100%, specificity 99%, PPV 94%, NPV 100%
  in European (Swiss HIV Cohort Study, n=1103)
- **Source**: Colombo et al. 2008, J Infect Dis 198(6):864-7, doi:10.1086/591184

A tag-positive result is not an HLA type. With PPV 94% in the cited cohort, about 1 in
17 proxy-positive people do not carry HLA-B*57:01. Confirmatory HLA typing is required
before any prescribing decision.
```

## How to Read the Results

| Field | Meaning | What it is not |
|---|---|---|
| `variants` per gene | called sites inside the gene window (overlapping DQA1/DQB1 sites count in both) | not a type, not a count of differences from any allele |
| `no_call` | GT had a missing allele | not reference |
| 0 variants in a gene | homozygous reference, untargeted, or unmappable - indistinguishable | not "normal" |
| `tag_positive` | ≥1 copy of the tag allele | not "carries HLA-B\*57:01" |
| `tag_negative` | 0 copies at a called site | not "does not carry it" - LD is incomplete |
| `not_genotyped` / `no_call` | the site is absent or uncalled | not a negative result |
| `status: abstained` | empty input, all records malformed, or a build conflict | not "nothing found" |

## Output Structure

```
output_directory/
├── report.md                   # Primary markdown report
├── result.json                 # Standard ClawBio envelope (status, summary, data)
├── tables/
│   ├── hla_loci.csv            # One row per gene: window and zygosity counts
│   └── tag_snps.csv            # One row per tag SNP: call, status, performance, citation
└── reproducibility/
    ├── commands.sh             # Portable replay (CLAWBIO_ROOT + OUTPUT_DIR)
    ├── environment.yml         # Environment snapshot
    └── checksums.sha256        # cd output_directory && sha256sum -c reproducibility/checksums.sha256
```

## Dependencies

**Required**: Python ≥ 3.12 and the standard library only. No pandas, no pysam, no
network. (`metadata.dependencies.packages` is empty on purpose; v0.1.0 claimed pandas
and never imported it.)

## Gotchas

- **The headline risk is invention.** Asked for "my HLA types", a model will emit
  `A*02:01` style strings. There is no path from a primary-path VCF to a 2-field type.
  Report the coverage table and name a sequence-based typer instead.
- **Build silently shifts everything.** GRCh37 and GRCh38 HLA-B windows do not overlap
  (31,321,649-31,324,965 vs 31,353,195-31,367,067), and rs2395029 moves by 32,223 bp. A
  GRCh37 file run as GRCh38 gives zero HLA-B variants and `not_genotyped` for the tag
  SNP - a confident-looking, wrong, reassuring result. Always pass `--build` when the
  file is not GRCh38, and read the build warning.
- **A missing site is not a negative.** Most VCFs list variant sites only, so an absent
  rs2395029 means "not assessed". `not_genotyped` must never be relayed as "negative for
  HLA-B\*57:01".
- **Multi-allelic sites.** With `ALT=A,G` and `GT=1/2`, counting any ALT as the tag
  allele doubles the dosage and can turn a non-carrier into a carrier. Only the tag
  allele's own index is counted, and the row is flagged `multiallelic`.
- **`0/.` is not `0/0`.** A partial no-call is a no-call. v0.1.0 did not look at GT at all.
- **ALT MHC contigs.** A variant on `HSCHR6_MHC_COX_CTG1` has MHC-haplotype coordinates;
  rs2395029 sits at 2,941,328 there. Treating that as a primary-path position would put
  it in no gene at all, so ALT contigs are counted separately and never assigned.
- **Overlapping windows.** HLA-DQA1 (6:32,628,179-32,659,533) and HLA-DQB1
  (6:32,640,622-32,668,383) overlap on GRCh38. A variant in the overlap is counted under
  both genes, so the per-gene rows sum to more than `variants_in_hla_genes`; the report
  states how many variants that affects. Reporting it under only the first matching gene
  (v0.2.0's first behaviour, caught by an eval) hides it from the other gene entirely.
- **Ancestry.** The predictive values are from a European-ancestry cohort. Quoting PPV
  94% to a user of another ancestry overstates what is known. Say the proxy has not been
  validated for them here.

## When to Refuse or Warn

| Situation | Behaviour |
|---|---|
| Empty input or every record malformed | `status: abstained`, report says no variants were parsed |
| Header build conflicts with `--build`, or a tag rsID sits at the other build's position | `status: abstained` + build warning; no proxy call |
| REF at the tag site differs from the reference record | `reference_mismatch`, no dosage |
| User asks for 2-field types, donor matching, or a clinical decision | Refuse the type; give coverage, name a typer, require accredited confirmatory typing |
| Unknown `--build` value | exit code 2 |

## Safety

- **Local-first**: no network at run time; the reference tables are bundled files.
- **Disclaimer**: every report carries the ClawBio medical disclaimer.
- **No hallucinated science**: the only clinical claim is Colombo 2008's, quoted with its
  cohort; the only coordinates are Ensembl's, with a retrieval date.
- **Patient-safety specifics**: a proxy-positive result must trigger accredited HLA
  typing before abacavir is prescribed, because ~1 in 17 proxy positives in the cited
  cohort did not carry HLA-B\*57:01; a proxy-negative result does not clear a patient,
  because PREDICT-1 found carriers without the SNP.
- **Paths**: reports record the input file name only, never its absolute path.

## Agent Boundary

The agent dispatches, reads the report and explains it. The agent must not convert a
coverage row or a tag-SNP dosage into an allele call, and must not restate predictive
values for a population the table does not cover.

## Integration with Bio Orchestrator

**Routes here when**: the request names HLA/MHC genes, rs2395029, HCP5 or abacavir, or
the input is a chr6-only VCF.

**Chaining partners**:
- `pharmgx-reporter`: a tag-positive rs2395029 is the input to its abacavir section,
  which already lists HLA-B\*57:01 as "not assessed" when no HLA evidence is supplied.
- `profile-report`: the coverage table feeds a unified profile.

## Maintenance

- **Review cadence**: check the Ensembl windows on each major Ensembl release; check
  CPIC's abacavir guideline for a revised proxy recommendation.
- **Staleness signals**: new Ensembl release moving a gene window; a published tag SNP
  with validated performance in a non-European cohort (would be a new row in
  `reference/tag_snps.tsv` plus a PROVENANCE entry).
- **Deprecation**: supersede with a read-level typer wrapper if ClawBio gains one.

## Citations

- [Ensembl REST API](https://rest.ensembl.org); gene windows and variant coordinates.
- Colombo S, Rauch A, Rotger M, et al. The HCP5 single-nucleotide polymorphism: a simple
  screening tool for prediction of hypersensitivity reaction to abacavir. *J Infect Dis*
  2008;198(6):864-7. [doi:10.1086/591184](https://doi.org/10.1086/591184).
- [IPD-IMGT/HLA Database](https://www.ebi.ac.uk/ipd/imgt/hla/); the allele sequences that
  allele-level typing requires and a VCF does not contain.
- [VCF v4.3 specification](https://samtools.github.io/hts-specs/VCFv4.3.pdf) §1.6.2; GT
  field semantics.
