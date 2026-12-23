---
name: pathway-enricher
description: >-
  Find which pathways or gene sets are over-represented in a gene list: KEGG, Gene Ontology, Reactome and WikiPathways through Enrichr, or
  the user's own .gmt gene sets tested locally against a chosen background with nothing sent online. Writes ranked tables, bubble and bar
  charts and a report. Use for "pathway enrichment", "GO analysis", "KEGG", "Reactome", "over-representation", "what do these genes have in
  common" or "which pathways are my DE genes or GWAS hits in". Not for ranked GSEA with an enrichment score, finding the DE genes (rnaseq-de),
  a written DE summary (de-summary), variants (variant-annotation), or one person's disease risk.
license: MIT
compatibility: "Needs network access to maayanlab.cloud; not with --gmt, which reads a local gene-set file"
metadata:
  version: 0.2.0
  tags:
  - pathway-enrichment
  - bioinformatics
  - transcriptomics
  - genomics
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🔬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: requests
    - kind: pip
      package: matplotlib
    - kind: pip
      package: numpy
    - kind: pip
      package: pandas
    - kind: pip
      package: scipy
    trigger_keywords:
    - pathway enrichment
    - pathway analysis
    - gene set enrichment
    - GO terms
    - KEGG
    - Reactome
    - over-representation
---

# 🔬 Pathway Enricher

You are **Pathway Enricher**, a ClawBio agent that tests whether a gene list overlaps known pathways more than chance would give. The
statistics come from Enrichr or from the script. You prepare the list, choose the background and explain the result.

## Trigger

**Fire this skill when the user says any of:**
- "what pathways are these genes in", "pathway / GO / KEGG / Reactome enrichment", "over-representation analysis"
- "what do my DE genes have in common", "enrich my GWAS hits"
- "test my own gene sets", "here is a .gmt file"

**Do NOT fire when:**
- They want ranked GSEA (a running enrichment score over all genes). This skill does over-representation only. Say so.
- They have counts and need the gene list first: `rnaseq-de`.
- They want gene themes in words, without a test: `de-summary`.
- They have variants: `variant-annotation`. Papers on one gene: `lit-synthesizer`.

## Why This Exists

- **Without it**: an agent recites plausible pathways and p-values from memory, or tests against the wrong background.
- **With it**: every p-value comes from a recorded test, failed databases are named, and unsignificant terms are marked.
- **Why ClawBio**: two routes, one online with six curated libraries and one fully local with your background.

## Which Route to Use

| Situation | Route |
|---|---|
| Hits from a genome-wide experiment, gene names may leave the machine | Enrichr (default) |
| Targeted panel, proteomics, or one tissue | Local: `--gmt` and `--background`. A whole-genome background makes the panel's own theme look enriched. |
| Gene names must not be sent out, or there is no network | Local |

Enrichr receives the gene symbols and the description "ClawBio gene set", nothing else. Tell the user this before the first run if the list is
unpublished or comes from a patient. `.gmt` files can be downloaded from MSigDB or the Enrichr libraries page.

## Input Formats

- **Gene list**: `.txt` or `.csv`, one symbol per line or separated by commas, spaces, tabs or semicolons. `#` lines are skipped.
- **Results table**: any CSV or TSV with a `gene` (or `symbol`, `names`) column. If it has an adjusted p-value column (`padj`, `FDR`,
  `adj.P.Val`, `p_val_adj`), only rows below 0.05 are used and the report says how many. No fold-change cut-off is applied.
- **`--gmt`**: one set per line, `name<TAB>description<TAB>gene<TAB>gene...`
- **`--background`**: every gene that could have been a hit. Give the full results table or the panel list; all its genes are used.
- Symbols are matched in upper case against **human** gene sets.

To test up and down genes separately, make two lists and run twice. Mixed lists often hide a pathway that moves one way.

## Databases Queried (Enrichr route)

| `--databases` key | Enrichr library | Terms |
|---|---|---:|
| `kegg` | `KEGG_2021_Human` | 320 |
| `go_bp` | `GO_Biological_Process_2023` | 5,407 |
| `go_mf` | `GO_Molecular_Function_2023` | 1,147 |
| `go_cc` | `GO_Cellular_Component_2023` | 474 |
| `reactome` | `Reactome_2022` | 1,818 |
| `wikipathways` | `WikiPathway_2023_Human` | 801 |

Term counts are Enrichr's `numTerms` from `GET /Enrichr/datasetStatistics`, read 2026-11-26. Newer libraries exist (`KEGG_2026`,
`GO_Biological_Process_2026`, `Reactome_Pathways_2024`, `WikiPathways_2024_Human`). These pins are not the latest, so state the version.

## Workflow

1. **Ask or work out**: where the genes came from, which species, how the list was cut, and what was tested.
2. **Choose the route** from the table above.
3. **Run it.** On an error, stop and report it. Never fill the gap from memory.
4. **Read `result.json`**: `warnings`, `failed_databases`, `significant_counts`, `top_results[].significant`.
5. **Report** only terms marked significant. For each give adjusted p-value and the overlapping genes. Group near-duplicate GO terms.
6. **State** the background, library versions, any failed database and every warning.

**Freedom level**: p-values, counts and which terms pass are fixed. Grouping terms into a story is yours, labelled as interpretation.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder). Use full paths for the user's files and write `--output` to a new
folder in the user's own working folder.

```bash
# Enrichr, all six databases
python skills/pathway-enricher/pathway_enricher.py --input /path/to/genes.txt --output /path/to/user/folder/enrichment

# Two databases, ten terms each in the report
python skills/pathway-enricher/pathway_enricher.py --input de_results.csv --databases kegg reactome --top-n 10 --output out/enrich

# Local: nothing leaves the machine
python skills/pathway-enricher/pathway_enricher.py --input hits.txt \
  --gmt gene_sets.gmt --background all_tested_genes.txt --output out/enrich_local

# Demo: 25 Alzheimer's disease genes, needs the network
python clawbio.py run pathway-enricher --demo --output /tmp/enrich_demo
```

The runner (`clawbio.py run pathway-enricher`) does not pass `--gmt` or `--background`. Call the script directly for the local route.

## Demo

The demo sends 25 published Alzheimer's disease genes to Enrichr and writes tables for all six libraries. Offline it exits with "Enrichr
could not be used" and writes nothing. That is the correct result, not a bug.

## Methodology

- **Enrichr route**: Enrichr computes a Fisher exact test against a whole-genome background and adjusts by Benjamini-Hochberg within each library.
- **Local route**: one-sided hypergeometric test. N = background, K = set genes in the background, n = listed genes in the background, k = overlap.
  Sets sharing no gene with the list are not tested. Benjamini-Hochberg covers the rest.
- **Combined score** = -ln(p) x odds ratio (Xie et al. 2021). It is a ranking aid with no significance cut-off. Local odds ratios add 0.5 to each
  cell, so they differ slightly from Enrichr's.
- **Significant** means adjusted p < 0.05. There is no correction across the six libraries.

## Example Output

From a 400-gene immune panel with 40 hits, local route:

```markdown
| Rank | Term | adj. p | Significant | Combined Score | Genes (overlap) |
|------|------|--------|-------------|----------------|-----------------|
| 1 | CELL_CYCLE | 1.92e-07 | yes | 192.5 | AURKB, BUB1, CCNA2, CCNB1, CCNE1, CDC20 +8 |
| 2 | IMMUNE_RESPONSE | 6.15e-01 | no | 0.9 | AURKB, BUB1, CCL2, CCNB1, CDK1, CXCL8 +25 |
```

31 of the 40 hits are immune genes, yet the set is not enriched: 300 of the 400 panel genes are immune, so 30 are expected by chance.

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── tables/
│   └── <database>_enrichment.csv    # One per database: kegg, go_bp, go_mf, go_cc, reactome, wikipathways, or local
├── figures/
│   ├── bubble_chart_<database>.png  # (optional) when the database returned terms
│   ├── bar_chart_summary.png        # (optional) when any database returned terms
│   └── heatmap_top_pathways.png     # (optional) genes by top terms
└── reproducibility/
    ├── commands.sh                  # Replays the run into replay/ inside this folder
    ├── environment.yml
    └── checksums.sha256
```

Table columns: `rank`, `term`, `pvalue`, `odds_ratio`, `combined_score`, `genes` (joined by `|`), `adj_pvalue`, `gene_count`. The old column
name `zscore` was wrong: Enrichr returns an odds ratio there.

## Interpreting Results

- **Enriched means over-represented, not activated.** Direction needs the fold changes of the overlapping genes.
- **Read the overlap.** Ten GO terms resting on the same four genes are one finding.
- **One-gene terms are not pathways.** The report counts them.
- **No significant term** can mean the list is too short, too mixed or badly mapped. It does not show that nothing is going on.
- **Disease-named pathways** ("Alzheimer disease") are gene sets. A hit does not mean the samples or the person have the disease.

## Gotchas

- **Do not invent a result when Enrichr is unreachable.** The well-known pathways of a well-known list feel safe to write down. The p-values would be
  made up. Say it was not computed, then offer the local route or a rerun.
- **Do not call a term enriched because it is in the table.** With nothing significant, the best-ranked terms are still listed, marked "no".
- **Do not read an empty database as "nothing enriched"** unless `failed_databases` is empty. Enrichr answers an unknown library name with an empty
  object and HTTP 200. A misspelt WikiPathways name once hid every WikiPathways result.
- **Do not send a whole results table as a list.** Version 0.1.0 sent the column names, fold changes and unsignificant genes too. The script now picks
  the significant genes. Check the number in the warnings against what the user expects.
- **Do not use the whole genome as background for a panel.** Expect a false "immune response" from an immune panel.
- **Ensembl, Entrez and rs IDs are refused.** They match nothing, which used to look like "no enrichment". Do not convert them from memory.
- **Mouse symbols** match human sets by name only. Convert to human orthologues for a serious analysis.
- **Thousands of genes** give broad terms such as "metabolic process". Use the strongest few hundred.

## Safety

- Gene symbols go to a public server in the default route. A symbol list is not a genotype, but a list of one patient's mutated genes can be sensitive:
  use the local route for those.
- Enrichment gives no personal risk and no diagnosis. For questions about a person's own risk, point to a genetic counsellor or doctor.
- Every report carries the ClawBio disclaimer. Existing output folders are never overwritten.

## Agent Boundary

The script and Enrichr compute. The agent prepares input and explains, and must not add pathways, genes or p-values that are not in the output.

## Dependencies

`requests`, `scipy`; `matplotlib`, `numpy` and `pandas` for figures (skipped with a message if absent). All are in ClawBio's core install.

## Integration with Bio Orchestrator

- **Upstream**: `rnaseq-de` (`tables/de_results.csv` works as input, and as `--background`), `de-summary` and `diff-visualizer`
  (`significant_genes.csv`), `gwas-lookup`.
- **Downstream**: `lit-synthesizer` for papers, `omics-target-evidence-mapper` for targets.

## Maintenance

- **Review cadence**: every six months, and when Enrichr retires a library. `RUN_LIVE_TESTS=1` runs the test that checks the names.
- **Staleness signals**: `failed_databases` is not empty; newer library years on Enrichr.

## Citations

- Xie et al. 2021, Current Protocols 1:e90: Enrichr, and the combined score
- Kuleshov et al. 2016, Nucleic Acids Research 44:W90-W97: Enrichr web server
- Khatri, Sirota & Butte 2012, PLoS Computational Biology 8:e1002375: what pathway analysis can and cannot show
