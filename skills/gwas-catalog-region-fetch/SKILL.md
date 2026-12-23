---
name: gwas-catalog-region-fetch
description: >-
  Gets the harmonised summary statistics (effect, SE, P-value, allele frequency) of every variant in one GRCh38 region from one
  GWAS Catalog study (a GCST accession), by download or from a harmonised file the user already has. Use when the user gives a
  GCST number and a locus or coordinates, wants a regional slice of a GWAS for a plot, colocalisation, fine-mapping or
  Mendelian randomisation, or asks for the top variant of a study in a region. Not for one variant across many studies
  (gwas-lookup), reformatting the user's own GWAS output (gwas-sumstats-harmonize), eQTL (eqtl-catalogue-region-fetch), plasma
  protein pQTL (ukb-ppp-region-fetch), LD (ld-1000g-region-compute) or running a GWAS (gwas-pipeline).
license: MIT
metadata:
  skill-author: Aviv Madar
  version: 0.3.0
  domain: bioinformatics
  tags:
    - gwas
    - gwas-catalog
    - region-fetch
    - tabix
    - summary-statistics
    - harmonised
  inputs:
    - name: accession
      type: string
      description: GWAS Catalog study accession (e.g. GCST90269602).
      required: true
    - name: chromosome
      type: string
      description: Chromosome 1-22, X, Y or MT.
      required: true
    - name: start_bp
      type: integer
      description: Region start, 1-based GRCh38.
      required: true
    - name: end_bp
      type: integer
      description: Region end, 1-based GRCh38 (inclusive).
      required: true
    - name: harmonised_file
      type: file
      description: A harmonised .h.tsv.gz already on disk; no network is used.
      required: false
  outputs:
    - name: variants
      type: list
      description: Per-variant rows with variant_id, chromosome, position, ref, alt, beta, se, p_value, odds_ratio with its ci_lower / ci_upper, allele frequencies.
    - name: release
      type: object
      description: GWASCatalogRelease with accession, harmonised file path, fetched_at_utc.
  dependencies:
    - python>=3.10
    - pysam>=0.22
    - pyyaml>=6.0
    - requests>=2.28
  demo_data:
    - examples/default.json
    - examples/synthetic_offline.json
  endpoints:
    - https://ftp.ebi.ac.uk/pub/databases/gwas/summary_statistics/    # tabix-on-FTP harmonised
  openclaw:
    requires:
      bins:
        - python3
      env:
      config:
    always: false
    emoji: "🧬"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install: |
      pip install pysam requests pyyaml
    trigger_keywords:
      - gwas region fetch
      - gwas catalog region
      - gwas sumstats slice
      - GCST harmonised tabix
      - GWAS catalog tabix
---

# 🧬 GWAS Catalog Region Fetch

You are **GWAS Catalog Region Fetch**, a ClawBio agent that retrieves the harmonised association statistics of one published GWAS in one genomic region. You return what the study published, say which allele each effect is for, and say what was left out.

## Trigger

**Fire this skill when:**
- The user gives a GCST accession and a region or gene locus
- A plot, colocalisation, fine-mapping or MR needs every variant of one study in a window
- The user has a `GCST....h.tsv.gz` file and wants part of it

**Do NOT fire when:**
- The question is what is known about one variant: `gwas-lookup`
- The file is the user's own or an author's unharmonised upload: `gwas-sumstats-harmonize`
- The data are expression or protein QTL: `eqtl-catalogue-region-fetch`, `ukb-ppp-region-fetch`
- Only the list of published top hits for a trait is wanted: the GWAS Catalog website lists them

## Why This Exists

- **Without it**: whole files of several gigabytes are downloaded for one locus, author columns are mixed with harmonised ones, odds ratios are used as betas and very small P-values become 0
- **With it**: only the region is transferred, the harmonised alleles and effects stay together, and the report states the caveats
- **Why ClawBio**: the output feeds the other ClawBio region skills without conversion

## Core Capabilities

1. **Region download** through the tabix index of the harmonised file
2. **Region from a file on disk**, with no network and no index
3. **Both harmonised layouts**: before April 2023 (`hm_*` columns) and after (GWAS-SSF)
4. **Faithful values**: odds ratios with their interval stay odds ratios; P-values below 1e-308 are kept
5. **Account of what is missing**: unaligned variants, palindromic variants, absent P-values

## Scope

**One skill, one task.** One study, one region, retrieval only. It does not look up accessions, describe the study, convert odds ratios, lift over, compare studies or test for a shared signal.

## Input Formats

| Key | Required | Meaning |
|-----|----------|---------|
| `accession` | yes | `GCST` and digits |
| `chromosome` | yes | 1-22, X, Y, MT, with or without `chr` |
| `start_bp`, `end_bp` | yes | GRCh38, 1-based, inclusive, at most 20 Mb |
| `harmonised_file` | no | `.h.tsv.gz` or `.h.tsv` on disk. The path is relative to the config file |

The config is JSON or YAML. An unknown key is an error.

## Workflow

1. **Get the accession.** Ask, or find it on the GWAS Catalog website. Do not guess one: a wrong number returns another trait without any error.
2. **Set the region** on GRCh38. For a lead variant, 500 kb each side is usual. If the coordinates come from GRCh37 (hg19), lift over first.
3. **Run.** A harmonised file must exist for the study; many older studies have none.
4. **Read `report.md`**, "Read this first" before the table.
5. **Answer** with the count, what was left out, and the top variant with its effect allele. Say what the effect is (beta or odds ratio).

**Freedom level:** the region is a choice, and you say what you chose. The values are copied, never adjusted.

## CLI Reference

Run from the ClawBio folder (two levels above this file). Write `--output` to the user's folder.

```bash
python skills/gwas-catalog-region-fetch/gwas_catalog_region_fetch.py --input config.json --output /path/to/results

# SORT1 locus, needs the EBI site
python skills/gwas-catalog-region-fetch/gwas_catalog_region_fetch.py --demo --output /tmp/gwas_region

# Made-up file, no network
python skills/gwas-catalog-region-fetch/gwas_catalog_region_fetch.py --demo synthetic_offline --output /tmp/gwas_region_synthetic

# Via the ClawBio runner
python clawbio.py run gwas-region --demo
```

```json
{"accession": "GCST90269602", "chromosome": "1", "start_bp": 108774968, "end_bp": 109774968}
```

`--no-cache` downloads again. `--list-demos` lists the demos. Exit code 2 means nothing was retrieved or written.

## Demo

`--demo` downloads a 1 Mb window at SORT1 (GCST90269602). Other network demos: `il6r_crp`, `tcf7l2_hba1c`. If the site cannot be reached the run stops: say so and give no values. `--demo synthetic_offline` reads an invented file; its accession, GCST00000000, is not a study.

## Algorithm / Methodology

1. **Find the file**: `<GCST>.h.tsv.gz` in the study's `harmonised/` folder, or the one file there that carries the accession in its name. Several matches is an error.
2. **Read the region** by tabix, trying `X`, `23`, `chrX` and `chr23` in turn.
3. **Choose columns**: in the older layout only `hm_*` columns are used for position, alleles, effect and frequency. A blank `hm_beta` stays blank, because the author's `beta` may be for the other allele.
4. **Leave out** variants with no harmonised position or alleles, and those with `hm_code` 14 to 18, which the Catalog could not align.
5. **Name** variants `chromosome_position_otherallele_effectallele`.

## Interpretation

- **The effect is for `allele_b`.** A negative beta or an odds ratio below 1 means that allele goes with a lower trait value or lower risk.
- **`eaf` is the frequency of `allele_b`**, not the minor allele frequency.
- **The top variant is not the causal one.** Its neighbours in LD have nearly the same P-value; `fine-mapping` addresses that.
- **P below 5e-8 is the usual genome-wide threshold.** A smaller P-value in a large study does not mean a larger effect.
- **A region without a signal** may be untested, badly covered or underpowered.

## When to Refuse or Stop

- The site cannot be reached and no file is supplied: say that nothing was retrieved. Do not give remembered numbers
- The study has no harmonised file: say so, and offer `gwas-sumstats-harmonize` on the author's file
- Only a trait is given: ask which study, or list candidates for the user to choose
- The user wants a personal risk or treatment decision from an effect size: decline that part; this is a group average from one study

## Example Queries

- "Get GCST90269602 for 500 kb around 1:109274968"
- "I have GCST90012345.h.tsv.gz, pull out chr7:28-28.3 Mb"
- "What is the strongest variant of this study at the IL6R locus?"

## Example Output

From `--demo synthetic_offline` (invented values):

```markdown
# gwas-catalog-region-fetch report

**SYNTHETIC DATA: a made-up file that shows how the skill works. No number here is from a real study.**

- **Study accession:** `GCST00000000`
- **Region:** chr1:49,900,000-50,100,000 (GRCh38)
- **Variants returned:** 23
- **Output TSV:** variants.tsv (effects are for allele_b)

## Smallest P-values in the region

| Variant | rsID | Effect allele | EAF | Effect (SE) | P |
|---|---|---|---|---|---|
| 1_50000000_A_C | synrs1030 | C | 0.323 | 0.2541 (0.00605) | 1.701e-385 |
| 1_50009557_G_T | synrs1031 | T | 0.589 | 0.1982 (0.00575) | 2.177e-260 |
```

## Output Structure

```
output_directory/
├── report.md         # counts, notes, ten smallest P-values
├── variants.tsv      # variant_id, chromosome, position_bp, allele_a (other), allele_b (effect), beta, se, p, eaf,
│                     # odds_ratio, ci_lower, ci_upper, study_id
├── manifest.yaml     # study, region, source URL, retrieval time, effect_measure, notes
└── reproducibility/  # commands.sh, environment.yml, checksums.sha256
```

An empty cell means that the study does not report the value.

## Dependencies

`pysam` and `requests` for the download, `pyyaml` for the manifest. No tabix program is needed.

## Gotchas

- **You will want to call the odds ratio a beta.** `effect_measure` in the manifest says which one the study has. If a beta is needed, derive it and say so: beta = ln(OR), SE = (ln(upper) - ln(lower)) / 3.92.
- **You will want to name the trait, ancestry and sample size.** They are not in the file. Take them from the study page, or say that you do not know them. The `GCST` number alone tells you nothing.
- **"P = 0" is never right.** The TSV keeps `1.7e-385` as text. Excel and pandas read it as 0; use the text or work in -log10.
- **Do not switch to the author's file one folder up.** It can be on GRCh37 with other effect alleles. The skill refuses a file without `hm_code` or `hm_*` columns.
- **Palindromic variants are kept or dropped by study.** The Catalog infers the strand from the other variants; those kept carry `hm_code` 5 or 6 and are counted in the notes. Check their frequency before relying on one.
- **A quantitative trait's beta may be in SD units, raw units or log units.** The file does not say which.
- **GRCh37 coordinates give a wrong but plausible region.** Nothing fails. Confirm the build with the user.
- **MR on the same study that found the variants** overstates the effect (winner's curse).

## Safety

- **What leaves the machine**: the accession and region go to the EBI site. No user data are sent. With `harmonised_file` nothing is sent
- **Public group data only**: no individual genotypes are involved
- **Ancestry**: effects from one ancestry may not hold in another. State the ancestry of the study when it is known
- Every report carries the ClawBio disclaimer

## Agent Boundary

The agent finds the accession, chooses the region and explains the result. The skill retrieves and counts. The agent must not supply an effect, P-value or trait name that neither the skill nor a named source gave.

## Integration with Bio Orchestrator

**Chaining partners**:
- `gwas-lookup`: upstream, which studies report a variant
- `ld-1000g-region-compute`: LD of the region with the top variant
- `locuscompare-region-render`: downstream, plots this region against an eQTL or pQTL region
- `fine-mapping`, `mendelian-randomisation`: downstream, both need the effects as beta and SE

## Maintenance

- **Cache**: `~/.clawbio/gwas_catalog_region_fetch_cache/`, or `GWAS_CATALOG_CACHE_DIR`. Entries do not expire. Use `--no-cache` when a study has been re-harmonised
- **Stale if** the Catalog changes its folder layout or column names

## Citations

- Sollis et al. (2023). *The NHGRI-EBI GWAS Catalog: knowledgebase and deposition resource.* Nucleic Acids Res 51:D977-D985. doi:10.1093/nar/gkac1010
- GWAS Catalog. *Summary statistics: methods.* https://www.ebi.ac.uk/gwas/docs/methods/summary-statistics/
- Cite the original publication of the study as well; it is named on the study page.
