---
name: variant-annotation
description: >-
  Annotate the SNVs and indels in a VCF with Ensembl VEP: gene, consequence, HGVS, ClinVar terms for
  the exact allele, gnomAD frequency, and a priority tier, as a table (TSV), a report and JSON. Shows
  which findings are carried, which are pathogenic but common, and which variants got no annotation.
  Use when someone has a VCF and asks to annotate it, run VEP, add ClinVar or gnomAD, find rare
  pathogenic variants, or see which genes are hit. Works live or from a saved VEP result. Not for
  ACMG classes (clinical-variant-reporter), a consumer DNA file such as 23andMe
  (clinical-variant-prioritizer, pharmgx-reporter), counting rare variants in a VCF that already
  carries annotations (rare-high-impact-variants), copy-number variants (cnv-acmg-classifier),
  or one rsID (gwas-lookup, clinpgx).
license: MIT
compatibility: "Needs network access to rest.ensembl.org, grch37.rest.ensembl.org; live mode only, --demo and --vep-json work offline"
metadata:
  version: 0.2.0
  author: Toby Clark
  domain: genomics
  tags:
  - genomics
  - vcf
  - variant-annotation
  - vep
  - clinvar
  - gnomad
  inputs:
  - name: input
    type: file
    format:
    - vcf
    - vcf.gz
    - bcf
    description: Variant calls; the genotype of the first sample is used when present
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
    description: Summary with prioritised findings and what was not annotated
  - name: result
    type: file
    format: json
    description: Machine-readable annotations and counts
  - name: annotated_variants
    type: file
    format: tsv
    description: One row per ALT allele with consequence, ClinVar and frequency
  - name: reproducibility
    type: directory
    description: Command, environment and checksums
  demo_data:
  - path: example_data/synthetic_clinvar_panel.vcf
    description: 20 real variants in one invented sample
  - path: example_data/demo_vep_response.json
    description: Saved, shortened VEP answers for the demo variants
  runtime:
    alias: annotate
    demo_args:
    - --demo
    allowed_extra_flags:
    - --assembly
    - --vep-json
    - --batch-size
    - --no-cache
    accepts_genotypes: false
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
    install:
    - kind: uv
      package: pysam
    - kind: uv
      package: requests
    trigger_keywords:
    - annotate this vcf
    - variant annotation
    - run vep
    - add clinvar to my vcf
    - gnomad frequency for my variants
    - rare pathogenic variants in a vcf
---

# Variant Annotation

You turn a VCF into a table of what each variant does, what ClinVar says about that exact allele, and how
common it is, then rank what the person carries.

## Trigger

**Fire when the user**
- has a VCF and asks to annotate it, run VEP, or add ClinVar and gnomAD
- asks which genes are hit, or which variants in the VCF are rare and pathogenic
- wants an annotated table for further work

**Do NOT fire when**
- they want an ACMG class or a clinical-style report: `clinical-variant-reporter`
- the VCF already has CSQ or ANN and they want a filtered count: `rare-high-impact-variants`
- they have a 23andMe or AncestryDNA file: `clinical-variant-prioritizer` or `pharmgx-reporter`

## Why This Exists

- **Without it**: joining VEP, ClinVar and gnomAD by hand goes wrong at indels and multi-allelic sites,
  where one allele easily picks up another allele's ClinVar label.
- **With it**: every value is matched to the exact allele, and gaps are listed.
- **Why ClawBio**: the ranking is fixed code with checksums, so a run can be repeated and compared.

## Core Capabilities

1. **Read** VCF, VCF.gz and BCF, one row per ALT allele, with zygosity for that allele.
2. **Annotate** in batches of 200, matched by variant, never by position in the reply.
3. **Rank** into tiers with the reasons written out.
4. **Report gaps**: failed, missing and unsupported alleles are listed at the top.
5. **Run offline** from a saved VEP result.

## Scope

One task: annotate and rank variants already called. It does not classify by ACMG rules, filter by quality,
phase alleles, annotate copy-number or structural variants, or decide care.

## Input Formats

| Format | Needs | Notes |
|---|---|---|
| `.vcf`, `.vcf.gz`, `.bcf` | the 8 fixed columns | first sample only; no genotypes means every allele is treated as carried |
| `--vep-json` | an `input` field per entry | VEP REST array, or `vep --json` lines |

## Workflow

1. **Check the build.** If the header does not say GRCh37 or GRCh38, ask. A header that contradicts `--assembly` stops the run.
2. **Settle where annotation comes from.** Live mode sends positions and alleles to Ensembl and keeps the answers
   in `~/.clawbio/variant_annotation_cache` for a day. If the user has not agreed to that, use `--vep-json`.
3. **Run** from the ClawBio folder, with `--output` in the user's folder. Run it even when you expect the network
   to be blocked: it checks the VCF first, then names what failed.
4. **Read `report.md`**: Read This First, then Clinically Relevant Findings, then Notable Non-Flagged Variants.
5. **Report** findings with genotype, ClinVar term and frequency together. Say how many variants were not annotated.
6. **If the run fails, stop.** Never fill in consequences, ClinVar or frequency from memory.

Freedom: the wording and what to explain are yours. The tiers, values and counts are not.

## CLI Reference

Run from the ClawBio folder, two levels above this skill folder. Write to the user's folder.

```bash
# Live
python skills/variant-annotation/variant_annotation.py \
  --input /path/to/sample.vcf --output /path/to/annotated

# GRCh37 / hg19 file
... --assembly GRCh37

# Offline, from a saved VEP result
... --vep-json /path/to/vep.json

# Demo, no network
python skills/variant-annotation/variant_annotation.py --demo --output /tmp/variant_annotation_demo
```

To make a private VEP result: `vep -i sample.vcf --cache --offline --json --everything --mane -o vep.json`.
Other flags: `--batch-size`, `--cache-dir`, `--no-cache`.

## Demo

`--demo` annotates 20 real variants in one invented sample from saved answers: 4 clinically relevant (PTEN,
TP53, BRCA1, BRCA2), 7 pathogenic but too common for that rule (F5, HFE, CFTR, HBB, F2, GJB2, SERPINA1),
and one APOE allele that the sample does not carry.

## Algorithm / Methodology

| Tier | Rule, first match wins |
|---|---|
| Not carried / No call | genotype lacks this allele, or was not called; score 0, never ranked |
| Tier 1 (clinically relevant) | pathogenic or likely pathogenic in ClinVar, and gnomAD AF < 0.001 or no gnomAD record |
| Tier 2 | pathogenic in ClinVar but not rare; or HIGH/MODERATE impact with rare, conflicting or no useful ClinVar |
| Tier 3 | risk factor, drug response, or LOW/MODERATE impact |
| Tier 4 | everything else |

- **ClinVar**: terms from VEP `clin_sig_allele` for this allele. Pathogenic and benign together count as conflicting.
  Site-wide terms are used only when the position has one ALT.
- **gnomAD AF**: the higher of the overall exome and genome frequencies.
- **Consequence**: the most severe across transcripts; ties go to MANE Select, then canonical.
- **Score**: impact x10, ClinVar bucket x15, +20 if rare, +10 if frequency differs by 0.05 or more between
  populations, plus up to 40 for severity. It orders rows and has no clinical meaning.

The 0.001 cut-off is this skill's choice, not a guideline value.

## Example Queries

- "Annotate this VCF and tell me which variants matter"
- "Run VEP on sample.vcf and give me a table"
- "Which rare pathogenic variants does this person carry?"

## Example Output

```markdown
## Read This First
- **Incomplete: 1 of 3 variants have no annotation.** They may include important ones.

## Clinically Relevant Findings
| Variant | Gene | Genotype | Change | ClinVar | Evidence |
| rs121909224 (10:87933147 C>T) | PTEN | C/T | p.Arg130Ter | pathogenic | gnomAD AF 1.19339e-05; ... |
```

## Output Structure

```
annotated/
├── report.md
├── result.json
├── commands.sh                 # copy of reproducibility/commands.sh
├── tables/annotated_variants.tsv
├── figures/variant_annotation_summary.png   # when matplotlib is installed
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

Python 3.12+, `pysam`, `requests`; `matplotlib` for the figure.

## Gotchas

- **"Clinically relevant: 0" is easy to pass on as "nothing found".** Common pathogenic variants (factor V
  Leiden, HFE p.Cys282Tyr, CFTR p.Phe508del) never meet the rarity rule. They are named in Read This First. Report them.
- **ClinVar terms come without review stars.** One old submission reads the same as an expert panel. BRCA2
  p.Lys3326Ter is a stop and benign. Check the stars before giving weight to a term.
- **A ClinVar label describes the allele, not the person.** A 0/0 row can say "pathogenic". Read `zygosity` first.
- **The most severe consequence may be on a minor transcript.** For a reported HGVS name, check that `feature_id` is the MANE transcript.
- **An unannotated variant is unknown, not harmless.** Exit code 0 can still mean part of the file failed.
- **The FILTER column is not applied.** Failed calls are ranked and marked "failed the VCF FILTER".

## Safety

- ClawBio is a research and educational tool, not a medical device, and does not provide clinical diagnoses.
- Do not tell anyone they are clear of a condition from this output: it covers only positions in the VCF, and only small variants.
- Send Tier 1 and carried pathogenic findings to a clinical geneticist and an accredited laboratory for confirmation.
- Live mode sends positions and alleles to Ensembl. Rare variants can identify a person, so get agreement first.

## Agent Boundary

The script annotates, tiers and counts. The agent runs it and explains. The agent must not move a variant to
another tier, assign an ACMG class, or complete a missing annotation.

## Chaining Partners

- `clinical-variant-reporter`: ACMG evidence for the same VCF; accepts the same `--vep-json`
- `pharmgx-reporter`, `clinpgx`: follow up drug-response variants
- `profile-report`: combine with other results

## Maintenance

Check twice a year that Ensembl still returns `clin_sig_allele`, `gnomade` and `gnomadg`, and that the severity
order matches the VEP documentation. If a field is renamed, values go blank, which shows as missing ClinVar everywhere.

## Citations

- [Ensembl VEP](https://www.ensembl.org/info/docs/tools/vep/index.html): consequences and severity order
- [Ensembl REST](https://rest.ensembl.org/): live annotation
- [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) and [gnomAD](https://gnomad.broadinstitute.org/), both read through VEP
- [VCF 4.2](https://samtools.github.io/hts-specs/VCFv4.2.pdf)
