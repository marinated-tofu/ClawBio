---
name: ukb-ppp-region-fetch
description: >-
  Gets the plasma protein QTL (pQTL) statistics of every variant in one GRCh38 region for one protein from the UK Biobank Pharma
  Proteomics Project (UKB-PPP, Olink, Sun 2023): effect, SE, P-value, allele frequency and N. Use when the user wants to know
  which variants change the blood level of a protein at a locus, needs pQTL summary statistics for a plot, colocalisation,
  fine-mapping or Mendelian randomisation, or names UKB-PPP or an Olink protein with coordinates. The SORT1 region in Europeans
  is included; other proteins need a free Synapse token. Not for gene expression or splicing QTL (eqtl-catalogue-region-fetch),
  disease or trait GWAS regions (gwas-catalog-region-fetch), one variant across studies (gwas-lookup), or analysing the user's
  own Olink measurements (affinity-proteomics).
license: MIT
metadata:
  skill-author: Aviv Madar
  version: 0.2.0
  domain: bioinformatics
  tags:
    - pqtl
    - ukb-ppp
    - region-fetch
    - regenie
    - summary-statistics
    - proteomics
    - olink
  inputs:
    - name: protein_label
      type: string
      description: Gene symbol (SORT1), UniProt accession (Q99523) or Olink reagent id (OID20213).
      required: true
    - name: ancestry
      type: string
      description: EUR, AFR, CSA (or SAS), EAS, MID, AMR, or ALL (everyone in one analysis).
      required: true
    - name: chromosome
      type: string
      description: Chromosome 1-22 or X.
      required: true
    - name: start_bp
      type: integer
      description: Region start, 1-based GRCh38.
      required: true
    - name: end_bp
      type: integer
      description: Region end, 1-based GRCh38 (inclusive).
      required: true
  outputs:
    - name: variants
      type: list
      description: Per-variant rows with variant_id, chromosome, position, alleles, beta, se, p, maf, molecular_trait_id (Olink reagent), study_id (Synapse id), eaf, info, n.
    - name: release
      type: object
      description: Protein, reagent, panel, ancestry, per-variant N, published cohort size, Synapse id, fetch time.
  dependencies:
    - python>=3.10
    - synapseclient>=3.0
    - requests>=2.28
  env:
    - name: SYNAPSE_AUTH_TOKEN
      description: Free Synapse personal access token with the view and download scopes. Needed only for data that are not included.
      required: false
  demo_data:
    - examples/default.json
    - examples/sort1_ukb_ppp_eur.json
  endpoints:
    - https://repo-prod.prod.sagebase.org/repo/v1/                # Synapse REST (listing, file download)
  openclaw:
    requires:
      bins:
        - python3
      env:
      config:
    always: false
    emoji: "🧪"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install: |
      pip install synapseclient requests
    trigger_keywords:
      - ukb-ppp pqtl region fetch
      - pqtl regional summary stats
      - sun 2023 ukbppp
      - protein qtl summary stats
      - plasma pqtl regional fetch
---

# 🧪 UKB-PPP Region Fetch

You are **UKB-PPP Region Fetch**, a ClawBio agent that retrieves the association statistics of one plasma protein in one genomic region and one ancestry group. You return what UKB-PPP published, say which allele each effect is for, and never fill a gap from memory.

## Trigger

**Fire this skill when:**
- The user asks which variants near a gene affect the blood level of a protein
- A plot, colocalisation, fine-mapping or MR needs pQTL statistics of a region
- The user names UKB-PPP, Sun 2023, Olink Explore or an OID with a locus

**Do NOT fire when:**
- The question is about gene expression or splicing: `eqtl-catalogue-region-fetch`
- The outcome is a disease or another trait: `gwas-catalog-region-fetch`
- One variant is to be looked up across studies: `gwas-lookup`
- The user has their own Olink or SomaScan measurements: `affinity-proteomics`
- The user wants another pQTL study, for example deCODE (SomaScan): this skill does not have it. Say so rather than substituting

## Why This Exists

- **Without it**: each protein is one archive for the whole genome, in REGENIE's format, behind a login, with P-values as -log10
- **With it**: one table for the region, with effect allele, frequency, N and source on record
- **Why ClawBio**: a model asked from memory gives a plausible lead variant and the cohort size as N. At SORT1 both are wrong (see Gotchas)

## Core Capabilities

1. **Offline region**: SORT1 (Q99523, OID20213), EUR, chr1:108,774,968-109,774,968, 5,205 variants. Any window inside it works without a token
2. **Any other protein, ancestry or region**, cis or trans, with a Synapse token
3. **P-values below 1e-308** written in full rather than as 0
4. **Per-variant N** from the rows, with the published cohort size beside it

## Scope

One protein, one ancestry, one region per run. It does not search for trans loci, choose instruments, fine-map, colocalise or draw.

## Input Formats

A JSON or YAML file:

| Key | Example | Notes |
|---|---|---|
| `protein_label` | `SORT1`, `Q99523`, `OID20213` | Use the OID when a protein has several reagents |
| `ancestry` | `EUR` | See the table below |
| `chromosome` | `1`, `X` | `chr1` and `23` are accepted |
| `start_bp`, `end_bp` | `109174968` | GRCh38, whole numbers without commas |

| Ancestry | Published cohort (Sun 2023) |
|---|---:|
| EUR, European discovery | 34,557 |
| AFR, African | 931 |
| CSA or SAS, Central and South Asian | 920 |
| MID, Middle Eastern | 308 |
| EAS, East Asian | 262 |
| AMR, admixed American | 97 |
| ALL, everyone in one analysis | 52,363 |

Coordinates from hg19 papers must be converted first. A window on the wrong build returns the wrong variants without an error.

## Workflow

1. **Fix the query**: protein, ancestry, GRCh38 region. For a gene name alone, take the gene's coordinates from a source, not from memory, and use 500 kb to 1 Mb on each side for a cis region. Say which window was used.
2. **Run** the command below.
3. **If it stops** with "No pQTL statistics were retrieved": report that, pass on the token steps, and stop. Do not give effects or P-values from memory.
4. **Read `report.md`**, including "Read this first".
5. **Answer** with the variant, effect allele, beta with SE, P, N, protein with reagent id, and ancestry.

## CLI Reference

Run from the ClawBio folder (two levels above this file). Write `--output` to the user's folder.

```bash
python skills/ukb-ppp-region-fetch/ukb_ppp_region_fetch.py --input config.json --output /path/to/results

# SORT1 region, offline
python skills/ukb-ppp-region-fetch/ukb_ppp_region_fetch.py --demo --output /tmp/sort1_pqtl

# Via the ClawBio runner
python clawbio.py run ukb-ppp-region --demo
```

```json
{"protein_label": "SORT1", "ancestry": "EUR", "chromosome": "1", "start_bp": 109174968, "end_bp": 109374968}
```

`--list-demos` lists the demos. Exit code 2 means that nothing was retrieved or written.

### Synapse token

Needed only for data that are not included. It is free, and no UK Biobank application is needed for summary statistics.

1. Register at https://www.synapse.org and accept the terms.
2. At https://www.synapse.org/Profile:settings, under Personal Access Tokens, create a token with the `view` and `download` scopes.
3. The user sets `SYNAPSE_AUTH_TOKEN` in their own shell. Do not ask them to paste it in the chat.

## Demo

`--demo` returns real UKB-PPP data for SORT1, offline: 5,205 variants, N = 33,628.

## Algorithm / Methodology

1. **Included data first**: a slice is used when it covers the whole window. A window that is only partly covered is not served from it.
2. **Find the archive** in the ancestry's Synapse folder by symbol, UniProt accession or OID.
3. **Download once** to the cache, open the chromosome's REGENIE file and keep the rows in the window with `TEST` = `ADD`.
4. **Alleles**: REGENIE's ALLELE1 is the effect allele. It becomes `allele_b`, and ids are `chromosome_position_ALLELE0_ALLELE1`.
5. **P-value** is 10^-LOG10P.

How UKB-PPP made the statistics (Sun 2023, Methods): protein levels were inverse-rank normalised, so **beta is in standard deviations of the normalised level per copy of the effect allele**, not in ng/mL. Discovery models adjust for age, sex, batch, centre, array, sampling time and 20 genetic components.

## Interpretation

- **Significance**: the paper's threshold is P < 1.7e-11 (5e-8 divided by 2,923 proteins). 5e-8 is suitable only when this protein was chosen in advance.
- **cis or trans**: the paper calls a variant cis within 1 Mb of the gene that encodes the protein.
- **The top variant is not the causal one.** At SORT1 seven variants have P between 1.8e-97 and 1.9e-96. Use `fine-mapping`.
- **A variant can change the assay rather than the protein.** A coding variant may alter how the antibody binds. Check whether the lead, or a variant in LD with it, changes the protein before using it as an instrument.
- **Plasma is not tissue.** A plasma effect can come from any organ that secretes or sheds the protein.
- **No signal in a small group** (97 to 931 people outside EUR) is mostly a lack of power. Do not report it as "no effect in this ancestry".

## When to Refuse or Stop

- No token and the data are not included: say that nothing was retrieved, and give the token steps
- The protein is not on the panel: say so. Do not use a similar protein
- Several reagents match: show them and let the user choose
- The user asks for AFR (or another group) and only EUR is at hand: do not answer with EUR values under that name
- The user asks what their own genotype means for treatment or risk: decline that part. These are group averages for a protein level

## Example Queries

- "Which variants around SORT1 affect its plasma level, and by how much?"
- "Get the UKB-PPP slice for IL6R, chr1:154.0-155.0 Mb, for colocalisation"
- "What does rs12740374 (1:109274968 G>T) do to sortilin in blood?"

## Example Output

From `--demo`:

```
- **Protein:** SORT1 (Q99523, OID20213)
- **Ancestry:** European (discovery) (EUR)
- **Sample size (per-variant N in the summary statistics):** 33,628
- **Published cohort size:** 34,557 (European (discovery); Sun et al. 2023). This is the cohort as published, not the N of this slice's rows.

| Variant | Effect allele | EAF | Beta (SE) | P |
|---|---|---|---|---|
| 1_109330668_G_A | A | 0.227 | -0.1865 (0.0089) | 1.76563e-97 |
| 1_109334263_C_T | T | 0.227 | -0.1865 (0.0089) | 2.28665e-97 |
```

## Output Structure

```
output/
├── report.md             # query, caveats, ten smallest P-values
├── variants.tsv          # all variants of the region
├── manifest.yaml         # source, N, cohort size, notes (manifest.json without PyYAML)
└── reproducibility/
    ├── commands.sh       # replays the run
    ├── config.json       # the query (runs with --input)
    ├── environment.yml
    └── checksums.sha256
```

`variants.tsv` starts with `#` lines; read it with `pandas.read_csv(path, sep="\t", comment="#")`. `allele_b` is the effect allele and `eaf` its frequency; `maf` does not say which allele is the rarer one.

## Dependencies

Python 3.10+. The included region needs nothing else. Downloads need `requests` and `synapseclient`.

## Gotchas

- **The model will want to give 34,557 as N. Do not.** That is the cohort. The SORT1 rows carry N = 33,628, and N differs between proteins. Use `n` from the rows.
- **The model will want to name rs12740374 as the SORT1 lead, because it is the known functional variant for LDL cholesterol. Do not.** Here it has beta 0.120 for T and P = 4.95e-41, while 1_109330668_G_A has P = 1.77e-97. The region may hold more than one signal.
- **The model will want to take the first reagent when a protein has several. Do not.** CXCL8, IL6, TNF, IDO1 and LMOD1 were measured on more than one panel. The run stops and lists them; pick with the user.
- **The model will want to swap signs to "per minor allele". Do not do it silently.** Betas are for `allele_b`, which is the common allele for some variants (`eaf` above 0.5).
- **Do not read positions from the raw `ID` column.** UKB-PPP puts GRCh37 positions there. `position_bp` is GRCh38.
- **The Amazon copy looks public and is not.** Anonymous reads of `s3://ukbiobank.opendata.sagebase.org` were refused in May 2026. Use Synapse.
- **Low imputation quality**: the paper analysed INFO above 0.7, but the released rows include lower ones (47 of 5,205 at SORT1). Filter on `info` before MR.

## Safety

- **What leaves the machine**: the listing request and the archive id go to Synapse, together with the user's token. No genetic data of the user is involved.
- **Token**: read from the environment and never written to an output.
- **Data licence**: CC-BY 4.0. Cite Sun et al. 2023; the manifest carries the attribution.
- **Disclaimer**: *ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*

## Agent Boundary

The script retrieves and formats. The agent chooses the window, explains the effect allele and the units, and says what could not be retrieved. The agent must not type statistics that are not in `variants.tsv`, and must not call an association causal.

## Integration with Bio Orchestrator

**Chaining partners**:
- `gwas-catalog-region-fetch`, `eqtl-catalogue-region-fetch`: the same region for a trait or for expression
- `ld-1000g-region-compute`: LD with the top variant. Match the population (CSA uses SAS). 1000 Genomes has no Middle Eastern group
- `locuscompare-region-render`: downstream, compares two regions in one figure
- `fine-mapping`, `mendelian-randomisation`: downstream, both take beta and SE from this table

## Maintenance

- **Cache**: `~/.clawbio/ukb_ppp_region_fetch_cache/`, or `UKB_PPP_CACHE_DIR`. An archive covers the whole genome, so it is large; delete it when done
- **Adding a region**: see `bundled_slices/README.md`
- **Stale if** Synapse moves the folders or UKB-PPP issues a new release

## Citations

- Sun et al. (2023). *Plasma proteomic associations with genetics and health in the UK Biobank.* Nature 622:329-338. doi:10.1038/s41586-023-06592-6
- UKB-PPP data: https://www.synapse.org/Synapse:syn51364943
- Mbatchou et al. (2021). *Computationally efficient whole-genome regression for quantitative and binary traits.* Nat Genet 53:1097-1103 (REGENIE)
