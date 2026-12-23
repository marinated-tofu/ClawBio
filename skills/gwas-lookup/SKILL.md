---
name: gwas-lookup
description: >-
  One rsID in, a federated snapshot out: resolves the variant on GRCh38 and GRCh37 via
  Ensembl, then queries six association sources in parallel - GWAS Catalog, Open Targets
  credible sets, UKB-TOPMed PheWeb, FinnGen, Biobank Japan PheWeb and GTEx - and merges
  them into one report with GWAS traits, PheWAS hits, eQTLs, fine-mapping and a per-source
  status table. Use when the user says "look up rs...", "what is rs429358 associated with",
  "GWAS lookup", "variant lookup", "rsID search", or wants a first orientation on a SNP
  across databases. Not for a complete, harmonized PheWAS with nulls, effect-allele
  alignment and cross-biobank replication (use snp-phewas); not for a region of summary
  statistics or a colocalisation plot (use eqtl-catalogue-region-fetch or
  locuscompare-region-render); not for genotype files, PRS or clinical interpretation.
license: MIT
metadata:
  version: 0.3.0
  author: ClawBio
  tags:
  - genomics
  - gwas
  - gwas-catalog
  - phewas
  - eqtl
  - summary-statistics
  inputs:
  - rsID (dbSNP reference SNP identifier, e.g. rs3798220)
  - saved bundle (raw_results.json from a previous run) via --input
  outputs:
  - report.md
  - result.json
  - raw_results.json
  - tables/*.csv
  - figures/*.png
  - reproducibility/
  trigger_keywords:
  - gwas lookup
  - variant lookup
  - rsid lookup
  - rs lookup
  - look up rs
  - variant search
  - what is this snp associated with
  demo_data: data/demo_rs3798220.json
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🔍
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: requests
    - kind: pip
      package: matplotlib
---

# 🔍 GWAS Lookup

Federated variant lookup. Give it one rsID; it resolves the variant, fans out to six
association sources in parallel, and merges everything into a single report.

Inspired by [Sasha Gusev's GWAS Lookup](https://sashagusev.github.io/gwas_lookup/).

## Trigger

Use this skill when the user:

- gives an rsID and asks what it is associated with ("look up rs3798220", "what does
  rs429358 do", "rsID search")
- asks for a "GWAS lookup", "variant lookup", or a cross-database orientation on a SNP
- wants a quick picture of a variant's GWAS traits, biobank phenotypes, eQTLs and
  fine-mapping in one place

Do **not** use it when:

- the user wants a complete, harmonized PheWAS - every outcome each biobank tested,
  nulls included, aligned to one effect allele, with cross-biobank replication. That is
  **`snp-phewas`**. This skill returns only each PheWeb's own top hits.
- the user wants all variants in a region, or summary statistics to plot, colocalise or
  fine-map: **`eqtl-catalogue-region-fetch`**, **`ukb-ppp-region-fetch`**,
  **`locuscompare-region-render`**.
- the user wants eQTL Catalogue data: its REST API is retired (HTTP 410). Use
  **`eqtl-catalogue-region-fetch`**.
- the input is a genotype file, a gene name with no variant, a polygenic score, or a
  request for a clinical interpretation of someone's result.

## Why This Exists

Answering "what is rs429358 associated with?" by hand means eight browser tabs, three
coordinate systems and two p-value encodings. Each source reports p differently (a plain
p, a mantissa with an exponent, or -log10(p)), Biobank Japan is on GRCh37 while everything
else is on GRCh38, and a source that is simply down looks exactly like a source with
nothing to report. This skill does the fan-out once, converts every encoding, and keeps a
visible per-source status so an empty table is never mistaken for a negative result.

## Core Capabilities

1. **Variant resolution** - rsID to chr:pos on GRCh38 and GRCh37, ref/alt alleles,
   allele string, variant class, most severe consequence, MAF and population frequencies
   (Ensembl `/variation` + `/vep`; LocusZoom PortalDev as a coordinate fallback).
2. **GWAS associations** - GWAS Catalog REST v2 (trait, p, OR/beta, CI, risk allele and
   frequency, study accession) plus trait associations carried by Open Targets credible
   sets.
3. **PheWAS** - the top reported phenotype associations from UKB-TOPMed PheWeb,
   FinnGen R12 and Biobank Japan PheWeb.
4. **eQTL** - GTEx v8 single-tissue eQTLs (gene, tissue, p, normalised effect size).
5. **Fine-mapping** - Open Targets GWAS credible sets with posterior probability and
   95%/99% credible-set membership.
6. **Unified report** - everything merged, sorted by p, genome-wide significance flagged
   at p < 5 x 10^-8, with a source status table and honest banners.

## Scope

**In scope**: one rsID at a time; public, aggregate association data; GRCh38 and GRCh37
coordinates; p-value harmonisation; parallel querying with a 24-hour local cache.

**Out of scope**: individual-level genotypes; any file of personal genetic data; whole
regions or windows; LD computation; effect-allele harmonisation across sources; meta-
analysis; clinical or diagnostic interpretation; variants without an rsID (chr:pos:ref:alt
is not accepted).

## Input Formats

- **rsID** - `rs` followed by digits, case-insensitive (`rs3798220`, `RS429358`). Anything
  else is refused with exit code 2 rather than sent to the APIs.
- **Saved bundle** - `--input path/to/raw_results.json` replays a previous run's responses
  with no network access. Must have top-level `variant` and `api_results` keys.

## Databases Queried

Ensembl resolves the variant first; PortalDev is only a coordinate fallback. The **six**
sources queried in parallel are the ones marked "parallel" below.

| Database | Endpoint | Coordinates | Role |
|----------|----------|-------------|------|
| Ensembl | REST `/variation` + `/vep` | GRCh38 | resolution (first, blocking) |
| LocusZoom PortalDev | Omnisearch API | both | coordinate fallback only |
| GWAS Catalog | EBI REST API v2 | GRCh38 | parallel |
| Open Targets Platform | GraphQL v4 credible sets | GRCh38 | parallel |
| UKB-TOPMed PheWeb | PheWeb API | GRCh38 | parallel |
| FinnGen R12 | PheWeb API | GRCh38 | parallel |
| Biobank Japan PheWeb | PheWeb API | **GRCh37** | parallel |
| GTEx v8 | Portal API v2 | GRCh38 | parallel |

## Workflow

1. **Validate** the rsID (`rs` + digits) and any `--skip` names. Bad input stops here.
2. **Resolve** the variant via Ensembl; record every ALT allele and flag multi-allelic
   sites.
3. **Dispatch** the six association sources in parallel (`ThreadPoolExecutor`,
   8 workers), honouring `--skip`.
4. **Normalise** - decode each source's p-value encoding, sort ascending by p (missing p
   last), flag p < 5e-8, count how many sources actually returned data.
5. **Report** - markdown report, CSV tables, figures, `result.json`, reproducibility
   bundle.

## CLI Reference

Run from the **ClawBio folder** (two levels above this skill's folder). When this skill is
installed as a plugin the agent's working folder is not the repo, so `cd` to the ClawBio
folder first, and point `--output` at a folder in the **user's** working directory.

```bash
python skills/gwas-lookup/gwas_lookup.py --rsid rs429358 --output ~/work/rs429358/
```

| Flag | Default | Meaning |
|------|---------|---------|
| `--rsid RS` | - | rsID to look up. Required unless `--demo` or `--input`. |
| `--demo` | off | Replay the pre-fetched bundle for rs3798220. No network. |
| `--input PATH` | - | Replay a saved `raw_results.json`. No network. |
| `--output DIR`, `-o` | **required** | Output directory (created if absent). |
| `--skip NAMES` | `""` | Comma-separated sources to skip. Names: `gwas_catalog`, `open_targets_credsets`, `pheweb_ukb`, `finngen`, `pheweb_bbj`, `gtex`. Aliases: `gwas`, `ot`, `ukb`, `bbj`. Unknown names are refused. |
| `--no-figures` | off | Skip matplotlib figures. |
| `--no-cache` | off | Bypass the 24-hour local cache. |
| `--cache-dir DIR` | `~/.clawbio/gwas_lookup_cache` | Cache location. |
| `--max-hits N` | `100` | Cap on GWAS Catalog associations fetched. |

Exit codes: `0` success, `1` the output directory could not be written, `2` bad input
(not an rsID, unknown `--skip` name, unreadable or mismatched bundle, no `--rsid`/
`--demo`/`--input`).

## Demo

```bash
python skills/gwas-lookup/gwas_lookup.py --demo --output /tmp/gwas_demo
```

Replays saved responses for **rs3798220** (LPA missense variant) with no network access.
`--demo` holds data for that variant only: combining it with a different `--rsid` is
refused, because labelling one variant's data with another's rsID produces a complete,
confident report about the wrong variant.

## Algorithm / Methodology

**p-value decoding.** Three encodings are read, in this order:

1. a plain p-value (`pval`, `pvalue`, `p_value`, `p`);
2. a mantissa and a base-10 exponent, p = mantissa x 10^exponent (GWAS Catalog REST);
3. -log10(p) (`mlogp` and friends, PheWeb family), p = 10^-mlogp.

A key that is present but zero counts as a value, not as a gap: summary-statistics
pipelines emit `p = 0` on double underflow, and treating that as missing demotes the most
significant association in a scan. An entry with none of the three keeps `pval: null` and
is reported as "N/A", never as a number.

**Significance.** `genome_wide_significant` is `p < 5e-8` strictly. A missing p is not
significant.

**Sorting.** Ascending by p; entries with no p sort last.

**Source accounting.** Every source's status (`ok`, `error`, `skipped`, `not_queried`) is
recorded, and `sources_ok` / `sources_failed` / `any_source_ok` go into both `result.json`
and the report.

## Example Queries

- "Look up rs3798220"
- "What are the GWAS associations for rs429358?"
- "Search all databases for variant rs7903146"
- "GWAS lookup for rs1800562, skip GTEx"

## Example Output

From `--demo` (rs3798220), abridged:

```markdown
# GWAS Lookup Report: rs3798220

**Variant**: rs3798220
**Location (GRCh38)**: chr6:160540105
**Location (GRCh37)**: chr6:160531442
**Alleles**: T/C
**Class**: SNP
**Consequence**: missense_variant
**Minor allele**: C (MAF: 0.0178)

## GWAS Associations (11 total, 11 genome-wide significant)

| Trait | P-value | Effect (type) | Risk Allele | Source | Study |
|-------|---------|---------------|-------------|--------|-------|
| Lipoprotein(a) levels ** | 1.00e-45 | 1.510 (OR) | rs3798220-C | gwas_catalog | GCST005140 |
| Coronary heart disease ** | 2.00e-38 | 1.920 (OR) | rs3798220-C | gwas_catalog | GCST003116 |

## PheWAS: UKB-TOPMed (5 phenotypes, 5 significant)
## PheWAS: FinnGen (3 phenotypes, 3 significant)
## PheWAS: Biobank Japan (1 phenotypes, 1 significant)
## eQTL Associations (3 total)
## Fine-Mapping / Credible Sets (3 sets)

## Data Sources

| Source | Status |
|--------|--------|
| gwas_catalog | OK |
| ... | ... |

**6 of 6 sources returned data** (0 failed, 0 skipped).
```

Terminal summary:

```
    GWAS: 11 associations (11 GWS); PheWAS: UKB=5, FinnGen=3, BBJ=1
    eQTLs: 3; Credible sets: 3
```

## How to Interpret the Result

- **Read the source status line first.** "6 of 6 sources returned data" is the only thing
  that makes the counts above it meaningful. If it says 0 of 6, every empty table is a
  failed lookup, not a negative result, and the run is marked `ok: false` in
  `result.json`.
- **`**` after a trait** marks p < 5e-8.
- **Effect sizes are not comparable across rows.** The column names its own measure: OR
  from GWAS Catalog, beta from PheWeb, "beta, fine-mapped" from Open Targets. They are on
  different scales, different traits and different units.
- **Effect alleles are not harmonized.** GWAS Catalog gives a risk allele; PheWeb betas
  are relative to each PheWeb's own ALT; Open Targets credible-set betas come with no
  effect allele from this query. Do not compare or combine directions across sources here.
  Use `snp-phewas` when direction matters.
- **A PheWAS table is a top-hits list, not a phenome scan.** Each PheWeb returns its own
  reported associations. An outcome absent from the table may simply not have been
  returned. Do not read absence as a null result.
- **An eQTL is colocalisation evidence only after colocalisation.** A shared top variant
  is not a shared causal variant.
- **MAF is global.** Population frequencies in `raw_results.json` and the frequency figure
  differ greatly between populations; rs3798220's C allele runs from 0.0015 (AFR) to
  0.2176 (AMR) in the demo bundle.

## Output Structure

```
output_directory/
├── report.md                    # Full markdown report
├── result.json                  # Standardised envelope, with status / ok
├── raw_results.json             # Raw API responses — replay with --input
├── tables/
│   ├── gwas_associations.csv
│   ├── phewas_ukb.csv
│   ├── phewas_finngen.csv
│   ├── phewas_bbj.csv
│   ├── eqtl_associations.csv
│   └── credible_sets.csv
├── figures/
│   ├── gwas_traits_dotplot.png
│   └── allele_freq_populations.png
└── reproducibility/
    ├── commands.sh              # Command that reproduces this run
    ├── environment.yml
    ├── api_versions.json
    └── checksums.sha256         # cd <output_dir> && sha256sum -c reproducibility/checksums.sha256
```

A CSV is written only when its table has rows: with no eQTLs there is no
`tables/eqtl_associations.csv`. Figures are skipped if matplotlib is missing or if no
association has a usable p-value.

## Dependencies

**Required**: Python 3.10+, `requests` >= 2.28.
**Optional**: `matplotlib` >= 3.5 (figures; skipped gracefully if absent).

## Gotchas

1. **Biobank Japan needs GRCh37, and often does not get it.** `rest.ensembl.org` serves
   GRCh38; when it returns no GRCh37 mapping, BBJ is reported as `skipped — Missing
   GRCh37 coordinates` rather than queried with a GRCh38 position, which would be a
   different locus. Expect BBJ to be skipped for many variants; that is not a BBJ null.
2. **Multi-allelic sites are queried on one ALT.** Every downstream query is built from
   the first ALT allele. The report carries a "Multi-allelic site" banner naming the ALTs
   that were *not* queried; associations reported for those alleles are absent.
3. **`--demo` is one variant.** Pairing `--demo` with a different `--rsid` is refused.
4. **Six sources, not eight.** Ensembl is resolution, PortalDev is a fallback. Earlier
   versions of this skill claimed eight or nine databases queried in parallel.
5. **The eQTL Catalogue REST API is retired** (HTTP 410) and is not queried.
6. **Caching is on by default** (24 hours, `~/.clawbio/gwas_lookup_cache`). A repeated
   lookup may return stale data; pass `--no-cache` when currency matters.
7. **An unknown `--skip` name is refused**, because accepting it silently listed a source
   as "skipped" that had in fact been queried.
8. **Do not borrow another skill's demo data.** Other ClawBio skills ship saved example
   responses for other variants (for instance `variant-annotation` ships an rs429358
   annotation). Substituting one of those when this skill has no data for the requested
   variant produces a report under the user's rsID that is not a variant lookup at all.
   Say the data is not available instead.
9. **Demo numbers are illustrative.** The figures in the Example Output above come from
   the saved demo bundle; do not quote them as current database values.

## Safety

- All processing is local; only the public rsID leaves the machine. No genotype,
  phenotype or identifying data is ever transmitted.
- The skill never invents an association, a p-value, a study accession or a trait name: a
  source that fails is recorded as failed and its data is absent from the report.
- When no source can be reached, the report opens with a banner saying the empty tables
  record a failed lookup rather than an absence of associations, and `result.json` carries
  `ok: false`.
- Every report ends with the ClawBio disclaimer: research and educational tool, not a
  medical device, no clinical diagnoses.

## When to Refuse or Warn

- **Refuse** to interpret the result as a personal health risk, a diagnosis, or a reason
  to start, stop or change a treatment. Associations here are population-level, mostly
  from cohorts of a single ancestry, and carry no individual predictive value.
- **Refuse** to answer from memory when the sources are unreachable. Say which sources
  failed and that no association data was retrieved. Never supply a remembered p-value,
  rsID, study accession, trait or drug name in their place.
- **Warn** when the user treats a PheWAS table as exhaustive, compares effect sizes across
  sources, or reads an eQTL as proof of a causal gene.
- **Warn** when BBJ is skipped and the user is asking about East Asian populations: the
  result then reflects European-ancestry biobanks almost exclusively.

## Agent Boundary

The agent runs the script and reports what the script wrote. It does not:

- supply association data, p-values, study accessions, trait names or variant coordinates
  from its own knowledge, for any source - including when a source is unreachable;
- substitute saved demo or example data belonging to another variant, or shipped with
  another skill, for the variant the user asked about;
- re-rank, re-interpret or "correct" the script's p-values or significance flags;
- extend the finding to alleles or variants that were not queried;
- turn a population association into a statement about the user or any individual.

If the script exits non-zero, report the error text and stop.

## Integration with Bio Orchestrator

Invoked for: "GWAS lookup", "variant lookup", "rsID search", or an rsID with a question
about associations, PheWAS or eQTLs.

Chains with:
- `snp-phewas` - when the user needs the full, harmonized phenome scan with nulls and
  replication rather than top hits.
- `clinpgx` - pharmacogenomic annotation for genes near the variant.
- `gwas-prs` - if the variant belongs to a polygenic score.
- `lit-synthesizer` - publications on the associated traits.

## Maintenance

- GWAS Catalog REST v2, Open Targets GraphQL v4, GTEx Portal API v2 and the PheWeb
  endpoints all change independently. `tests/fixtures/` pins one saved response per
  source; a schema change shows up there first.
- `tests/test_live_gwas_lookup.py` is the only network test and is skipped by default.
- `data/demo_rs3798220.json` is the demo bundle. Refresh it with a live run's
  `raw_results.json`, then regenerate the snapshot with
  `pytest skills/gwas-lookup/tests/test_gwas_lookup.py --inline-snapshot=fix`.

## Citations

- Genome-wide significance p < 5 x 10^-8: the threshold applied by the GWAS Catalog and
  stated in this skill's report Methods section.
- GWAS Catalog: Sollis et al., *Nucleic Acids Research* 2023, the NHGRI-EBI GWAS Catalog.
- Open Targets Genetics / Platform: open-targets.org.
- GTEx: the GTEx Consortium, GTEx v8.
- FinnGen: finngen.fi, release R12.
- Inspired by Sasha Gusev's GWAS Lookup, https://sashagusev.github.io/gwas_lookup/.
