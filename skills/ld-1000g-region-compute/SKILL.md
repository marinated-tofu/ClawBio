---
name: ld-1000g-region-compute
description: >-
  Computes linkage disequilibrium (r² and D') between one lead variant and other variants, or every variant in a window, from the
  1000 Genomes phase 3 GRCh38 panel for one super-population (EUR, AFR, AMR, EAS or SAS), or from the user's own region VCF.
  Use when the user asks how strongly two or more variants are linked, whether two GWAS hits are the same signal, for LD to
  colour a regional plot, or for proxies of a variant near a locus. Not for a full LD matrix or credible sets (fine-mapping),
  drawing the regional plot (locuscompare-region-render), downloading GWAS statistics (gwas-catalog-region-fetch), rsID lookup
  (gwas-lookup) or ancestry inference (claw-ancestry-pca).
license: MIT
metadata:
  skill-author: Aviv Madar
  version: 0.2.0
  domain: bioinformatics
  tags:
    - ld
    - 1000-genomes
    - reference-panel
    - plink
    - ancestry-stratified
    - on-demand
  inputs:
    - name: lead
      type: string
      description: Lead variant id in chr_pos_ref_alt format (e.g. 1_109274968_G_T).
      required: true
    - name: partners
      type: list
      description: List of partner variant ids in the same format, or null for every variant in the window.
      required: false
    - name: chromosome
      type: string
      description: Chromosome 1-22 (default is the lead's).
      required: false
    - name: window_bp
      type: integer
      description: Total window width around the lead (default 1000000).
      required: false
    - name: super_pop
      type: string
      description: 1000G Phase 3 super-population code (EUR / AFR / AMR / EAS / SAS).
      required: false
  outputs:
    - name: pairs
      type: list
      description: ld_pairs.tsv, one row per partner with r2, dprime and maf.
    - name: panel_meta
      type: object
      description: manifest.yaml with panel, population, sample size, lead status and partners without r².
  dependencies:
    - python>=3.10
    - pysam>=0.22
    - numpy>=1.24
    - pyyaml>=6.0
    - requests>=2.28
  demo_data:
    - examples/default.json
    - examples/synthetic_offline.json
  endpoints:
    - https://ftp.1000genomes.ebi.ac.uk/    # phased VCFs + panel TSV (on-demand mode)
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
      pip install numpy pysam requests pyyaml
      # plink 1.9 is optional: set plink_bin in the config to use it
    trigger_keywords:
      - ld around lead
      - ld region 1000g
      - r-squared 1000g phase 3
      - ancestry-stratified ld
      - locuszoom ld coloring
      - 1000 genomes ld panel
---

# 🧬 LD 1000G Region Compute

You are **LD 1000G Region Compute**, a ClawBio agent that measures how strongly variants are linked to a lead variant in one 1000 Genomes super-population. You report r² with the population, the sample size and every variant that could not be measured.

## Trigger

**Fire this skill when:**
- "Are these two variants in LD?", "what is the r² between ...", "is this hit independent of that one?"
- LD is needed to colour a regional plot around a lead variant
- The user wants proxies for a variant: everything in the window with r² above a threshold

**Do NOT fire when:**
- The user wants an LD matrix for SuSiE or credible sets: `fine-mapping` needs all pairs from a matched sample, and this gives one lead against the rest
- The user wants the plot itself: `locuscompare-region-render` (it calls this skill)
- The user has only rsIDs: resolve them to GRCh38 position and alleles first (`gwas-lookup`)
- The panel has to be UK Biobank, TOPMed, gnomAD or HRC, unless the user has a region VCF from it

## Why This Exists

- **Without it**: a missing variant is taken for an unlinked one, GRCh37 positions are looked up in a GRCh38 panel, and the ancestry of the panel goes unmentioned
- **With it**: r², D' and frequency per partner, plus a list of what has no r² and why
- **Why ClawBio**: only the region is downloaded, and the calculation is checked against plink 1.9

## Core Capabilities

1. **Listed partners or a whole window** (`partners: null`)
2. **1000 Genomes phase 3 on GRCh38**, one super-population, fetched by region and cached
3. **The user's own region VCF** with a sample list; no network
4. **r², D' and minor allele frequency** per partner, and the reason for each partner without r²

## Scope

**One skill, one task.** One lead against partners, one population, autosomes only. No LD matrix, no clumping, no haplotype blocks, no pooling of populations.

## Input Formats

| Key | Required | Meaning |
|-----|----------|---------|
| `lead` | yes | `1_109274968_G_T`; `chr1:109274968:G:T` also works. GRCh38 |
| `partners` | no | List of ids, or `null` for every variant in the window |
| `chromosome` | no | 1-22; must agree with the lead |
| `window_bp` | no | Full width around the lead. Default 1000000 (500 kb each side), at most 10000000 |
| `super_pop` | no | EUR, AFR, AMR, EAS or SAS. Default EUR, with a note |
| `region_vcf`, `panel_tsv` | no | The user's VCF (`.vcf` or `.vcf.gz`) and a tab-separated list with columns `sample`, `super_pop`. Give both. Paths are relative to the config file |
| `plink_bin` | no | Path to plink 1.9, to use it in place of the built-in calculation |

The config is JSON or YAML. An unknown key is an error.

## Workflow

1. **Get the ids right**: GRCh38 position and both alleles. If the source is GRCh37 (hg19), lift over first.
2. **Choose the population** that matches the study the variants came from, not the user's own ancestry. Ask if it is not clear.
3. **Run** with a config. The first run for a region downloads from the EBI 1000 Genomes site.
4. **Read `report.md`**, "Read this first" before the table.
5. **Answer** with r², the population and n, and list the variants with no r².

**Freedom level:** choice of population, window and threshold is a judgement; say what you chose. Never fill in an r² from memory.

## CLI Reference

Run from the ClawBio folder (two levels above this file). Write `--output` to the user's folder.

```bash
python skills/ld-1000g-region-compute/ld_1000g_region_compute.py --input config.json --output /path/to/results

# SORT1 locus, 1000 Genomes EUR (network needed the first time)
python skills/ld-1000g-region-compute/ld_1000g_region_compute.py --demo --output /tmp/ld_demo

# Made-up genotypes, no network
python skills/ld-1000g-region-compute/ld_1000g_region_compute.py --demo synthetic_offline --output /tmp/ld_synthetic

# Via the ClawBio runner
python clawbio.py run ld-region --demo
```

```json
{
  "lead": "1_109274968_G_T",
  "partners": ["1_109274570_A_G", "1_109275908_C_T"],
  "window_bp": 1000000,
  "super_pop": "EUR"
}
```

`--no-cache` recomputes the LD. `--list-demos` lists the demos. Exit code 2 means nothing was computed or written.

## Demo

`--demo` needs the EBI site. If it cannot be reached the run stops with an error: say so, and do not give r² values for real variants. `--demo synthetic_offline` runs on 180 invented samples and labels its report SYNTHETIC DATA; its numbers say nothing about any real variant.

## Algorithm / Methodology

1. **r²**: squared Pearson correlation of allele counts (0, 1, 2) over samples typed at both variants. This is what `plink --r2` reports. Which allele is counted makes no difference.
2. **D'**: |D| / Dmax from the phased haplotypes (Lewontin). Empty if any genotype is unphased or missing, and when plink is used.
3. **Matching**: by chromosome, position and the pair of alleles, in either order.
4. **Undefined**: a variant that does not vary in the chosen population has no r². It is listed as missing, never as 0.

## Interpretation

| r² | Usual reading |
|----|---------------|
| 0.8 and above | Good proxy; common cut-off for tagging |
| 0.2 to 0.8 | Partly linked |
| below 0.2 | Weak |

These cut-offs are conventions. Give the number, not only the word.

- **Low r² does not prove two signals.** A rare and a common variant can be on the same haplotype with D' = 1 and r² near 0. Independence needs conditional analysis.
- **High r² does not say which variant is causal.** It says the data can hardly tell them apart.
- **r² has no sign.** It does not say which alleles travel together.
- **It belongs to one population.** Give "r² = 0.88 in 1000 Genomes EUR (n = 503)", never "r² = 0.88".

## When to Refuse or Stop

- The source is unreachable and there is no cached region: say it was not computed. Do not give a remembered r²
- The ids are rsIDs, or the build is unknown: ask, or resolve them first
- The population of the study is not in the panel (for example Middle Eastern): offer the nearest one, and say it is an approximation
- The user wants LD-pruned instruments or fine-mapping for a final result: LD from the study sample itself is needed

## Example Queries

- "Is rs12740374 (1_109274968_G_T) in LD with 1_109275908_C_T in Europeans?"
- "Which variants within 250 kb have r² above 0.8 with my lead?"
- "Here is my region VCF, compute LD with the top SNP"

## Example Output

From `--demo synthetic_offline` (invented genotypes):

```markdown
# ld-1000g-region-compute report

**SYNTHETIC DATA: made-up genotypes that show how the skill works. No number here is about real people.**

- **Lead:** `1_50000000_G_T` (MAF 0.345)
- **Region:** chr1:49950000-50050000 (GRCh38)
- **Reference panel:** user file region.vcf.gz, European (EUR; n=100)
- **Partners with r²:** 5 of 7 (listed)

| Partner | r² | D' | MAF |
|---|---|---|---|
| 1_49995000_C_T | 1.000 | 1.000 | 0.345 |
| 1_49980000_G_A | 0.884 | 0.956 | 0.345 |
| 1_50015000_T_A | 0.003 | 1.000 | 0.005 |

## Partners without r²

| Partner | Reason |
|---|---|
| 1_50012000_C_G | does not vary in this population |
| 1_50018000_A_C | not in the panel |
```

## Output Structure

```
output_directory/
├── report.md
├── ld_pairs.tsv      # lead_variant_id, partner_variant_id, r2, dprime, panel_id, super_pop, maf; strongest first
├── manifest.yaml     # panel, population, n, lead_status, missing_partners with reasons, notes
└── reproducibility/  # commands.sh, environment.yml, checksums.sha256
```

`lead_status` is `ok`, `not_in_panel` or `monomorphic`. In the last two `ld_pairs.tsv` has a header and no rows.

## Dependencies

`numpy`, `pysam`, `requests`, `pyyaml`. plink 1.9 is optional here. `locuscompare-region-render` uses the plink client in `ondemand_client.py`, which needs it.

## Gotchas

- **You will want to treat a missing partner as unlinked.** It is unmeasured. Repeat the reason from the report.
- **You will want to answer from memory when the download fails.** r² for a well-known pair still depends on panel and population. Say it was not computed.
- **GRCh37 positions fail quietly.** The lead is simply "not in the panel". rs646776 and rs12740374 at SORT1 are 109818530 and 109817590 on GRCh37, 109275908 and 109274968 on GRCh38.
- **1_109274968_G_T is rs12740374**, not rs646776.
- **The panel is not the high-coverage one.** It is the 2019 EMBL-EBI call set on GRCh38 from low-coverage and exome data, biallelic SNVs and indels only. Multi-allelic sites are absent, and long or complex indels often are.
- **MAF below 0.01 is about ten copies in 503 people.** The skill keeps such variants and flags them; r² there is unstable.
- **AMR is admixed.** Its LD mixes ancestries and transfers badly to other admixed cohorts.
- **The window is the full width.** 1000000 means 500 kb each side.

## Safety

- **What leaves the machine**: a request for a chromosome region goes to the EBI site. It holds no genotypes, but it shows which locus is being studied. With `region_vcf` nothing is sent
- **User VCFs** are read in place, never uploaded or cached
- **Not for clinical decisions**: LD in a reference panel says nothing about what one person carries. A proxy cannot replace genotyping the variant itself
- Every report carries the ClawBio disclaimer

## Agent Boundary

The agent picks the variants, population and window and explains the result. The skill fetches, computes and reports what is missing. The agent must not supply an r² that the skill did not compute.

## Integration with Bio Orchestrator

**Chaining partners**:
- `gwas-lookup`: upstream, position and alleles for an rsID
- `gwas-catalog-region-fetch`, `eqtl-catalogue-region-fetch`, `ukb-ppp-region-fetch`: upstream, variants and their P-values in the same region
- `locuscompare-region-render`: downstream, colours the plot by this r²
- `fine-mapping`: next step when the question is which variant is causal

## Maintenance

- **Cache**: region files under `~/.clawbio/locuscompare_cache/1000g/` (move it with `LOCUSCOMPARE_CACHE_DIR`), results under `~/.clawbio/ld_1000g_region_compute_cache/`. Safe to delete
- **Stale if** the EBI site moves the `20190312_biallelic_SNV_and_INDEL` release

## Citations

- Lowy-Gallego et al. (2019). *Variant calling on the GRCh38 assembly with the data from phase three of the 1000 Genomes Project.* Wellcome Open Res 4:50. doi:10.12688/wellcomeopenres.15126.2
- 1000 Genomes Project Consortium (2015). *A global reference for human genetic variation.* Nature 526:68-74. doi:10.1038/nature15393
- Chang et al. (2015). *Second-generation PLINK: rising to the challenge of larger and richer datasets.* GigaScience 4:7. doi:10.1186/s13742-015-0047-8
