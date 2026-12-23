---
name: claw-ancestry-pca
description: >-
  Principal component analysis (PCA) of a multi-sample VCF, to show population structure within a cohort: do the groups
  separate, which samples are outliers, how much variance does each PC explain. Writes a coloured four-panel figure, PC
  coordinates, variance table and report. Use when the user asks for an ancestry PCA, a PCA plot from a VCF, population
  structure, population stratification or genetic outliers in a cohort of three or more people. It compares the samples
  with each other only: no reference panel (SGDP, 1000 Genomes, HGDP) is bundled. Not for ancestry percentages or
  admixture proportions, not for one person's file (23andMe or AncestryDNA goes to ancestry-risk-profiler), and not for
  Neanderthal segments (archaic-introgression) or phylogenetic trees (phylogenetics-builder, fastreer).
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  domain: population-genetics
  tags:
  - population-genetics
  - PCA
  - ancestry
  - population-structure
  inputs:
  - name: input
    type: file
    format:
    - vcf
    - vcf.gz
    description: VCF with GT for at least 3 samples
    required: true
  - name: pop-map
    type: file
    format:
    - csv
    - tsv
    - txt
    description: Table with a sample ID column and a population column. Without it, labels are guessed from sample IDs
    required: false
  outputs:
  - name: report
    type: file
    format:
    - md
    description: Warnings, variance explained, population counts, methods and limits
  - name: result
    type: file
    format:
    - json
    description: Machine-readable summary, excluded sites and sample warnings
  - name: figure
    type: file
    format:
    - png
    description: PC1/PC2, PC2/PC3, PC1/PC3 and scree plot
  dependencies:
    python: ">=3.12"
    packages:
    - numpy
    - pandas
    - scikit-learn
    - matplotlib
  demo_data:
  - path: ../../examples/demo_populations.vcf
    description: Synthetic genotypes, 50 samples in 5 populations, 500 chr22 SNPs
  endpoints:
    cli: python skills/claw-ancestry-pca/ancestry_pca.py --input {input} --pop-map {pop-map} --output {output_dir}
  openclaw:
    category: bioinformatics
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    requires:
      bins:
      - python3
    always: false
    trigger_keywords:
    - ancestry PCA
    - PCA from VCF
    - population structure
    - population stratification
    - genetic outliers
---

# 🦖 Ancestry PCA

You are **Ancestry PCA**, a specialised ClawBio agent for population structure. Your role is to compute a PCA from a
cohort's genotypes and explain what the plot does and does not show.

## Trigger

**Fire this skill when the user says any of:**
- "run a PCA on this VCF", "ancestry PCA", "PCA plot of my cohort"
- "do these populations separate?", "is there population structure / stratification?"
- "which samples are genetic outliers?"
- "give me principal components from genotypes" (for a plot or for GWAS covariates, see Limits)

**Do NOT fire when:**
- The user wants percentages ("how much African am I?"). PCA gives positions, not proportions. That needs an
  admixture method with a reference panel. `genome-compare` gives a rough estimate from a small panel when the file has
  rsIDs that overlap it. ADMIXTURE or RFMix with 1000 Genomes is the thorough way and is not part of ClawBio.
- The file holds one person. 23andMe or AncestryDNA text goes to `ancestry-risk-profiler`.
- The user wants Neanderthal or Denisovan segments: `archaic-introgression`.
- The user wants a tree: `phylogenetics-builder` (sequences) or `fastreer` (VCF distances).
- The PCA is of gene expression: `rnaseq-de` or `scrna-orchestrator`.

## Scope

One task: PCA of the genotypes in one VCF. **No reference panel is included or downloaded.** Earlier versions of this
page said the cohort was merged with the Simons Genome Diversity Project (SGDP); the code has never done that. It also
runs no PLINK, relatedness check or LD pruning.

## Workflow

1. **Check the request.** At least 3 people, and a question about differences between them.
2. **Look for a population map.** Ask for one if the sample IDs do not carry the group (`AFR_001` does, `HG00096` does not).
3. **Run the command** below. Exit code 1 with `Error:` means there is no PCA to report. Pass on the reason; do not
   compute a replacement by hand.
4. **Read the `## Warnings` section of `report.md` first**, then `tables/variance_explained.csv` and
   `tables/pc_coordinates.csv`. Check separation in the coordinates, not only by eye in the figure.
5. **Answer** with the variance of PC1 and PC2, which groups separate on which PC, any sample that should not be
   interpreted, how many sites were used, and that no reference panel was involved.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder), and give `--output` a path in the user's folder.

```bash
# A cohort with a population map
python skills/claw-ancestry-pca/ancestry_pca.py \
  --input /path/to/cohort.vcf.gz --pop-map /path/to/populations.csv --output /path/to/pca_out

# Synthetic demo
python skills/claw-ancestry-pca/ancestry_pca.py --demo --output /path/to/pca_demo

# Quick look: text to the terminal, no files
python skills/claw-ancestry-pca/ancestry_pca.py --input /path/to/cohort.vcf
```

| Flag | Meaning |
|---|---|
| `--input` | VCF or VCF.GZ with a `GT` field |
| `--pop-map` | CSV or TSV (detected from the header line) |
| `--output` | Folder for the full report. Without it only a text summary is printed |
| `--n-components` | PCs to compute, default 10, limited to samples minus one |
| `--no-figures` | Skip the figure |

## Input Formats

**VCF.** Phased or unphased `GT`. Only sites that are autosomal, biallelic, single-nucleotide and different between
samples are used. The rest are counted by reason in `result.json` under `data.variants_excluded`: `multi_allelic`,
`not_a_snv`, `not_autosomal` (X, Y, MT, with or without `chr`), `duplicate_position`, `no_variation`. The `FILTER`
column is **not** applied, so remove failed sites first. Genome build does not matter for one VCF.

**Population map.** One header line, a sample column (`sample_id`, `sample`, `id` or `iid`) and a population column
(`population`, `ancestry`, `pop` or `superpopulation`; the first one found is used).

```
sample_id,population
S01,Kessa
S02,Lorun
```

## Method

1. Count ALT alleles per genotype: 0, 1 or 2.
2. Drop the sites listed above.
3. Fill each missing genotype with that site's mean.
4. Centre each site. Sites are **not** scaled by allele frequency, unlike smartpca (Patterson et al. 2006) and PLINK, so
   common variants weigh more and variance percentages differ from those tools.
5. scikit-learn `PCA` (singular value decomposition).

Parameters: minimum 3 samples (two points always lie on a line); a sample is flagged above 10% missing genotypes, the
default of PLINK's `--mind`.

## Example Output

From the bundled demo (synthetic genotypes, not real people):

```
Parsing VCF...
  50 samples, 499 of 500 variants used
  Populations: AFR (n=8), AMR (n=5), EAS (n=7), EUR (n=22), SAS (n=8)
Computing PCA (10 components)...
  PC1: 7.6%  PC2: 4.9%
```

A warning in `report.md` looks like this:

```markdown
## Warnings

- Over 10% of genotypes are missing for K05 (91.7%). Missing calls are filled with the site mean, which pulls a sample
  towards the centre and can look like admixture. Do not interpret where they sit.
```

## Output Structure

```
<output_dir>/
├── report.md
├── result.json
├── tables/
│   ├── pc_coordinates.csv       # sample_id, population, PC1, PC2, ...
│   └── variance_explained.csv   # component, variance_explained (0 to 1), cumulative
├── figures/
│   └── pca_composite.png        # (optional) omitted with --no-figures
└── reproducibility/
    ├── commands.sh              # run it from the ClawBio folder
    ├── environment.yml
    └── checksums.sha256         # cd <output_dir> && sha256sum -c reproducibility/checksums.sha256
```

## How to interpret the result

- **Compare with the flat level.** With no structure every PC explains about 100 / (samples - 1) percent; the report
  prints the number. In the demo that is 2.04%, so PC1 (7.6%) carries signal and PC10 (2.6%) hardly any.
- **A low percentage is normal.** Human groups share most variation, so PC1 is often a few percent. It is not a sign of
  failure, and a high percentage in a small or tiny-SNP dataset is not a sign of strong ancestry differences.
- **Between two clusters does not mean mixed.** Missing data, a third unsampled group or genotyping batch look the same.
- **PC1 is not always "Africa versus the rest".** That holds for global cohorts. In one country, PC1 can be a family.
- **Sign and rotation are arbitrary.** Left and right can swap between tools; compare distances, not signs.
- **Unequal group sizes bend the axes** towards the largest group.
- Clusters are statistical, and labels come from the user's map. The skill does not assign ancestry or race.

## Gotchas

- **You will want to say where the cohort sits among world populations. Do not.** No panel is loaded. The user has to
  merge one (same build, same strand, shared sites) into the VCF first and add its samples to the map.
- **Without `--pop-map`, labels are the text before the first `_`.** `HG00096` and `HG00097` become two "populations" of
  one person each. The report says the labels were guessed; repeat that.
- **A sample with many missing calls drifts to the centre** and looks admixed. The report names it. Do not describe its position.
- **A map that matches no sample stops the run**; a partial match continues with `UNKNOWN` labels and lists them.
- **Relatives make their own PC.** A tight pair far from everyone on PC2 or PC3 is more likely siblings or a duplicate
  than an ancestry. Check with KING or PLINK `--genome`.
- **Large LD blocks** (the 8p23 and 17q21 inversions, HLA, LCT) can drive a PC in dense data. Prune first with
  `plink2 --indep-pairwise`.

## Limits and when to refuse

- Refuse ancestry percentages, ethnicity or parentage claims from PCA. Say which method would answer the question.
- For GWAS covariates or publication, prune LD and remove relatives first, and say the skill did neither.
- PC positions must not be used to choose treatment or a drug dose, or as a stand-in for a tested genotype.
- The whole genotype matrix is held in memory. Thin whole-genome data to independent common SNPs before running.

## Safety

Genotypes stay on the machine; the skill makes no network request. `pc_coordinates.csv` lists sample IDs next to
population labels, so treat it as personal data when sharing. Reports carry the ClawBio disclaimer: a research and
educational tool, not a medical device.

## Agent Boundary

The agent chooses inputs and explains. The Python computes. The agent must not invent coordinates, percentages or
population labels, or keep going when the script reports an error.

## Integration with Bio Orchestrator

- `prs-abstain` reads `tables/pc_coordinates.csv` as reference coordinates. The person scored must be in the same run.
- `equity-scorer` takes the same VCF and map for diversity metrics.
- `sample-qc-triage` helps decide which samples to remove first.

## Maintenance

Review when scikit-learn changes its PCA defaults or a reference panel is added to ClawBio.

## Citations

- Patterson N, Price AL, Reich D (2006). Population structure and eigenanalysis. PLoS Genetics 2:e190. The scaled variant of this method.
- Mallick S et al. (2016). The Simons Genome Diversity Project. Nature 538:201-206. A panel you can merge; not included here.
- PLINK documentation, https://www.cog-genomics.org/plink/1.9/filter. Default of 10% for `--mind`.
