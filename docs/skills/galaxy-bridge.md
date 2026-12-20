---
url: https://clawbio.ai/ClawBio/docs/skills/galaxy-bridge.md
description: >-
  Galaxy tool discovery, intelligent recommendation, and execution — 8,000+
  bioinformatics tools from usegalaxy.org with multi-signal scoring and workflow
  suggestions
---

# Galaxy Bridge&#x20;

> Galaxy tool discovery, intelligent recommendation, and execution — 8,000+ bioinformatics tools from usegalaxy.org with multi-signal scoring and workflow suggestions

| Field | Value |
| --- | --- |
| Status | mvp |
| Maturity tier | cli-registered |
| Version | `0.2.0` |
| CLI alias | `galaxy` |
| Demo | `python clawbio.py run galaxy --demo` |
| License | MIT |
| Author | Manuel Corpas |
| Tags | `galaxy` `bioinformatics` `tool-discovery` `workflows` `NGS` `genomics` `proteomics` `metagenomics` |
| Has tests / demo | yes / yes |
| Chains with | [pharmgx-reporter](/skills/pharmgx-reporter), [claw-metagenomics](/skills/claw-metagenomics), [equity-scorer](/skills/equity-scorer), [vcf-annotator](/skills/vcf-annotator) |

## Guide

Search, inspect, and run tools on a Galaxy server (usegalaxy.org) from the ClawBio CLI. Browse tool categories, view tool details, and execute NGS workflows without leaving your terminal.

### Quick Demo

```bash
python3 skills/galaxy-bridge/galaxy_bridge.py --demo
```

### CLI Reference

```bash
## Search for tools
python3 skills/galaxy-bridge/galaxy_bridge.py \
  --search "metagenomics profiling"

## List tool categories
python3 skills/galaxy-bridge/galaxy_bridge.py \
  --list-categories

## Get tool details
python3 skills/galaxy-bridge/galaxy_bridge.py \
  --tool-details <tool_id>

## Run a tool
python3 skills/galaxy-bridge/galaxy_bridge.py \
  --run <tool_id> \
  --input <file> \
  --output <dir>

## Demo mode (offline FastQC example)
python3 skills/galaxy-bridge/galaxy_bridge.py --demo
```

| Argument | Required | Description |
|----------|----------|-------------|
| `--search` | No | Search Galaxy toolshed by keyword |
| `--list-categories` | No | List all available tool categories |
| `--tool-details` | No | Show full details for a tool ID |
| `--run` | No | Execute a Galaxy tool by ID |
| `--input` | No | Input file for tool execution |
| `--output` | No | Output directory for results |
| `--demo` | No | Run offline FastQC demo |

### Output

* Search results with tool IDs, descriptions, and versions
* Tool detail pages with parameter schemas
* Execution results downloaded to the output directory
* Demo mode outputs a pre-cached FastQC report

## Skill specification

**ClawBio's gateway to the Galaxy ecosystem — 1,770+ production bioinformatics tools, discoverable and executable through natural language.**

## Why This Exists

Galaxy (usegalaxy.org) hosts the world's largest collection of curated bioinformatics tools — 1,770+ on the main server alone, covering everything from FASTQ QC to metagenomics to protein structure prediction. But discovering the right tool requires knowing exact tool IDs, navigating nested ToolShed categories, and understanding parameter schemas.

Galaxy Bridge makes these tools **agent-accessible**: search by natural language, execute via CLI, and chain Galaxy tools with ClawBio's local skills for cross-platform workflows that neither system can do alone.

## Core Capabilities

1. **Intelligent tool recommendation** — describe a task in plain English; multi-signal scoring across 7 dimensions returns the best Galaxy tool with explanations
2. **Workflow suggestions** — 8 pre-defined pipeline templates (RNA-seq DE, metagenomics, variant calling, WES germline, ChIP-seq, nanopore, genome assembly, variant annotation)
3. **Input format awareness** — provide your file extension (.fastq, .bam, .vcf) for format-aware recommendations
4. **Version deduplication** — 8,182 catalog entries collapse to ~2,300 unique tools; latest version preferred, version count as maturity signal
5. **EDAM ontology resolution** — 108 EDAM topic/operation IDs resolved to human-readable labels for richer matching
6. **Natural language search** — keyword-based search across 8,000+ Galaxy tools by name, description, section, and EDAM terms
7. **Remote execution** — run Galaxy tools on usegalaxy.org via BioBlend API
8. **Category browsing** — explore 86 ToolShed categories with tool counts
9. **Tool detail inspection** — view inputs, outputs, and parameter schemas
10. **Offline demo mode** — FastQC demo with pre-cached results (no API key needed)
11. **Cross-platform chaining** — Galaxy VEP → ClawBio PharmGx, Galaxy Kraken2 → ClawBio metagenomics

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|----------------|---------|
| FASTQ | `.fq`, `.fastq`, `.fq.gz` | Sequence reads | Illumina paired-end reads |
| VCF | `.vcf`, `.vcf.gz` | Variant calls | Annotated VCF for VEP |
| BAM | `.bam` | Aligned reads | BWA-MEM2 output |
| FASTA | `.fa`, `.fasta` | Sequences | Reference genome |
| Tabular | `.tsv`, `.csv` | Varies by tool | Gene expression matrix |

## Workflow

1. **Search** — User describes what they need → bridge searches local catalog + Galaxy API
2. **Select** — Ranked results with descriptions, versions, and categories
3. **Configure** — Show tool inputs/outputs schema; user provides files and parameters
4. **Execute** — Upload input to Galaxy, run tool, poll for completion
5. **Retrieve** — Download outputs to local directory
6. **Bundle** — Generate reproducibility package (commands.sh, environment.yml, checksums)

## CLI Reference

```bash
## Intelligent tool recommendation (new in v0.2.0)
python galaxy_bridge.py --recommend "quality control on my sequencing reads"
python galaxy_bridge.py --recommend "classify microbial species" --format .fastq
python galaxy_bridge.py --recommend "call variants" --format .bam
python galaxy_bridge.py --recommend "annotate variants from WES" --format .vcf

## Workflow / pipeline suggestions (new in v0.2.0)
python galaxy_bridge.py --workflow "RNA-seq differential expression"
python galaxy_bridge.py --workflow "metagenomics"
python galaxy_bridge.py --workflow "whole exome sequencing"

## Search for tools by keyword
python galaxy_bridge.py --search "metagenomics profiling"
python galaxy_bridge.py --search "variant annotation"
python galaxy_bridge.py --search "RNA-seq differential expression"

## Browse Galaxy ToolShed categories
python galaxy_bridge.py --list-categories

## View tool details (inputs, outputs, parameters)
python galaxy_bridge.py --tool-details toolshed.g2.bx.psu.edu/repos/devteam/fastqc/fastqc/0.74+galaxy1

## Run a tool on Galaxy (requires GALAXY_API_KEY)
python galaxy_bridge.py --run fastqc --input reads.fq.gz --output /tmp/qc_results

## Demo mode (works offline, no API key needed)
python galaxy_bridge.py --demo
```

## Recommendation Engine

The `--recommend` flag uses **multi-signal scoring** across 7 dimensions to rank tools:

| Signal | Max Points | Description |
|--------|-----------|-------------|
| Section match | 30 | Tool's Galaxy category matches the detected task |
| Preferred tool | 20 | Tool is a known best-in-class for the task |
| Exact name match | 15 | Tool name appears in the query |
| Keyword match | 15 | Query words found in tool name/description |
| EDAM ontology | 10 | EDAM topic/operation IDs match the task |
| Format compatibility | 10 | Tool accepts the specified input format |
| Version maturity | 5 | Tools with more versions score higher (log scale) |

**15 task categories** are recognised: Quality Control, Read Mapping, Variant Calling, Variant Annotation, WES/WGS, RNA-seq, Metagenomics, Genome Assembly, Genome Annotation, Phylogenetics, ChIP-seq, Single-cell, Proteomics, Nanopore, BAM Processing.

**8 workflow templates**: WES Germline, WES Annotation, RNA-seq DE, Metagenomics Profiling, Variant Calling, ChIP-seq, Nanopore Assembly, Genome Assembly.

## Demo

Running `--demo` executes a simulated FastQC analysis using pre-cached results:

```
$ python galaxy_bridge.py --demo

Galaxy Bridge — Demo Mode (offline)
====================================
Tool: FastQC v0.74+galaxy1
Input: demo/demo_reads.fq (bundled synthetic FASTQ, 1000 reads)
Output: demo/fastqc_demo_output.html

Result: PASS — Per base sequence quality ✓
        PASS — Per sequence quality scores ✓
        WARN — Per base sequence content (normal for Illumina)
        PASS — Sequence length distribution ✓

Reproducibility bundle written to demo/reproducibility/
```

## Galaxy Tool Categories

The bridge indexes tools across all 56 Galaxy ToolShed categories, including:

* **Sequence Analysis** (~30 tools): FastQC, Trimmomatic, Cutadapt, fastp
* **Metagenomics** (~25 tools): Kraken2, MetaPhlAn, HUMAnN, QIIME2
* **Variant Analysis** (~25 tools): VEP, SnpSift, BCFtools, FreeBayes
* **RNA** (~20 tools): HISAT2, StringTie, featureCounts, DESeq2
* **Proteomics** (~15 tools): MaxQuant, SearchGUI, PeptideShaker
* **Phylogenetics** (~15 tools): IQ-TREE, RAxML, MAFFT, MUSCLE
* **Genome Annotation** (~15 tools): Prokka, Augustus, MAKER
* **Assembly** (~15 tools): SPAdes, Flye, Unicycler, MEGAHIT
* **Single Cell** (~10 tools): Scanpy, CellRanger, Seurat
* **ChIP-seq/Epigenetics** (~10 tools): MACS2, deepTools, DiffBind
* **GWAS** (~10 tools): PLINK, REGENIE, BOLT-LMM
* **Nanopore** (~10 tools): NanoPlot, Medaka, minimap2

## Output Structure

```
output_dir/
├── report.md              # Analysis summary with methods and results
├── result.json            # Machine-readable: tool ID, version, parameters, output paths
├── galaxy_outputs/        # Raw outputs downloaded from Galaxy
│   ├── fastqc_report.html
│   └── ...
└── reproducibility/
    ├── commands.sh        # Portable replay recipe (CLAWBIO_ROOT / OUTPUT_DIR)
    ├── environment.yml    # Conda environment for the run (python + bioblend)
    └── checksums.sha256   # SHA-256 of the input and the downloaded outputs
```

## Dependencies

**Required:**

* Python 3.9+
* bioblend (Galaxy Python SDK)

**Optional (for execution):**

* `GALAXY_URL` environment variable (default: `https://usegalaxy.org`)
* `GALAXY_API_KEY` environment variable (register at usegalaxy.org)

## Safety

* **Local-first search**: Tool discovery uses the bundled `galaxy_catalog.json` — no API calls needed
* **API key optional**: Demo mode and search work without credentials
* **No data retention**: Uploaded files are deleted from Galaxy after output retrieval
* **Reproducibility**: Every execution generates a full provenance bundle
* **Disclaimer**: ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.

## Integration with Bio Orchestrator

**Triggers when**: User mentions "galaxy", "usegalaxy", "tool shed", "run on galaxy", "NGS pipeline", or references a Galaxy tool ID.

**Chaining partners**:

* `pharmgx-reporter` — Galaxy VEP annotates variants → PharmGx generates dosage report
* `claw-metagenomics` — Galaxy Kraken2 → ClawBio metagenomics profiling
* `equity-scorer` — Galaxy VCF processing → HEIM equity scoring
* `vcf-annotator` — Galaxy VEP/SnpSift ↔ ClawBio annotation

## Citations

* [Galaxy Project](https://galaxyproject.org/) — Afgan et al. (2018) Nucleic Acids Research
* [BioBlend](https://bioblend.readthedocs.io/) — Sloggett et al. (2013) Bioinformatics
* [usegalaxy.org](https://usegalaxy.org/) — Main Galaxy public server
* [Galaxy ToolShed](https://toolshed.g2.bx.psu.edu/) — Community tool repository

## More files

* [Galaxy Skills — Curated Tool Profiles](/skills/galaxy-bridge/galaxy_skills/index) galaxy_skills/INDEX.md
* [Add LoFreq alignment quality scores](/skills/galaxy-bridge/galaxy_skills/add-lofreq-alignment-quality-scores) galaxy_skills/add-lofreq-alignment-quality-scores.md
* [Add metadata](/skills/galaxy-bridge/galaxy_skills/add-metadata) galaxy_skills/add-metadata.md
* [Align sequences](/skills/galaxy-bridge/galaxy_skills/align-sequences) galaxy_skills/align-sequences.md
* [Alleyoop](/skills/galaxy-bridge/galaxy_skills/alleyoop) galaxy_skills/alleyoop.md
* [Augustus](/skills/galaxy-bridge/galaxy_skills/augustus) galaxy_skills/augustus.md
* [axtChain](/skills/galaxy-bridge/galaxy_skills/axtchain) galaxy_skills/axtchain.md
* [Bakta](/skills/galaxy-bridge/galaxy_skills/bakta) galaxy_skills/bakta.md
* [BAM filter](/skills/galaxy-bridge/galaxy_skills/bam-filter) galaxy_skills/bam-filter.md
* [bamCompare](/skills/galaxy-bridge/galaxy_skills/bamcompare) galaxy_skills/bamcompare.md
* [BamLeftAlign](/skills/galaxy-bridge/galaxy_skills/bamleftalign) galaxy_skills/bamleftalign.md
* [Bandage Image](/skills/galaxy-bridge/galaxy_skills/bandage-image) galaxy_skills/bandage-image.md
* [Bandage Info](/skills/galaxy-bridge/galaxy_skills/bandage-info) galaxy_skills/bandage-info.md
* [Batched Lastz](/skills/galaxy-bridge/galaxy_skills/batched-lastz) galaxy_skills/batched-lastz.md
* [BBTools: BBMap](/skills/galaxy-bridge/galaxy_skills/bbtools-bbmap) galaxy_skills/bbtools-bbmap.md
* [bcftools annotate](/skills/galaxy-bridge/galaxy_skills/bcftools-annotate) galaxy_skills/bcftools-annotate.md
* [bcftools call](/skills/galaxy-bridge/galaxy_skills/bcftools-call) galaxy_skills/bcftools-call.md
* [bcftools cnv](/skills/galaxy-bridge/galaxy_skills/bcftools-cnv) galaxy_skills/bcftools-cnv.md
* [bcftools color-chrs](/skills/galaxy-bridge/galaxy_skills/bcftools-color-chrs) galaxy_skills/bcftools-color-chrs.md
* [bcftools csq](/skills/galaxy-bridge/galaxy_skills/bcftools-csq) galaxy_skills/bcftools-csq.md
* [bcftools dosage](/skills/galaxy-bridge/galaxy_skills/bcftools-dosage) galaxy_skills/bcftools-dosage.md
* [bcftools filter](/skills/galaxy-bridge/galaxy_skills/bcftools-filter) galaxy_skills/bcftools-filter.md
* [bcftools frameshifts](/skills/galaxy-bridge/galaxy_skills/bcftools-frameshifts) galaxy_skills/bcftools-frameshifts.md
* [bcftools query](/skills/galaxy-bridge/galaxy_skills/bcftools-query) galaxy_skills/bcftools-query.md
* [bcftools stats](/skills/galaxy-bridge/galaxy_skills/bcftools-stats) galaxy_skills/bcftools-stats.md
* [bcftools tag2tag](/skills/galaxy-bridge/galaxy_skills/bcftools-tag2tag) galaxy_skills/bcftools-tag2tag.md
* [bcftools view](/skills/galaxy-bridge/galaxy_skills/bcftools-view) galaxy_skills/bcftools-view.md
* [Bionano Hybrid Scaffold](/skills/galaxy-bridge/galaxy_skills/bionano-hybrid-scaffold) galaxy_skills/bionano-hybrid-scaffold.md
* [Bowtie2](/skills/galaxy-bridge/galaxy_skills/bowtie2) galaxy_skills/bowtie2.md
* [Bracken](/skills/galaxy-bridge/galaxy_skills/bracken) galaxy_skills/bracken.md
* [BWA-MEM](/skills/galaxy-bridge/galaxy_skills/bwa-mem) galaxy_skills/bwa-mem.md
* [BWA-MEM2](/skills/galaxy-bridge/galaxy_skills/bwa-mem2) galaxy_skills/bwa-mem2.md
* [BWA](/skills/galaxy-bridge/galaxy_skills/bwa) galaxy_skills/bwa.md
* [bwameth](/skills/galaxy-bridge/galaxy_skills/bwameth) galaxy_skills/bwameth.md
* [Calculate sequence complexity](/skills/galaxy-bridge/galaxy_skills/calculate-sequence-complexity) galaxy_skills/calculate-sequence-complexity.md
* [Call variants](/skills/galaxy-bridge/galaxy_skills/call-variants) galaxy_skills/call-variants.md
* [CAT addnames](/skills/galaxy-bridge/galaxy_skills/cat-add-names) galaxy_skills/cat-add-names.md
* [CAT bins](/skills/galaxy-bridge/galaxy_skills/cat-bins) galaxy_skills/cat-bins.md
* [CAT contigs](/skills/galaxy-bridge/galaxy_skills/cat-contigs) galaxy_skills/cat-contigs.md
* [CAT prepare](/skills/galaxy-bridge/galaxy_skills/cat-prepare) galaxy_skills/cat-prepare.md
* [CAT summarise](/skills/galaxy-bridge/galaxy_skills/cat-summarise) galaxy_skills/cat-summarise.md
* [chainPreNet](/skills/galaxy-bridge/galaxy_skills/chainprenet) galaxy_skills/chainprenet.md
* [chainSort](/skills/galaxy-bridge/galaxy_skills/chainsort) galaxy_skills/chainsort.md
* [Circos: Alignments to links](/skills/galaxy-bridge/galaxy_skills/circos-alignments-to-links) galaxy_skills/circos-alignments-to-links.md
* [Circos: bigWig to Scatter](/skills/galaxy-bridge/galaxy_skills/circos-bigwig-to-scatter) galaxy_skills/circos-bigwig-to-scatter.md
* [Circos: Interval to Circos Text Labels](/skills/galaxy-bridge/galaxy_skills/circos-interval-to-circos-text-labels) galaxy_skills/circos-interval-to-circos-text-labels.md
* [Circos: Stack bigWigs as Histogram](/skills/galaxy-bridge/galaxy_skills/circos-stack-bigwigs-as-histogram) galaxy_skills/circos-stack-bigwigs-as-histogram.md
* [Clair3](/skills/galaxy-bridge/galaxy_skills/clair3) galaxy_skills/clair3.md
* [ClustalW](/skills/galaxy-bridge/galaxy_skills/clustalw) galaxy_skills/clustalw.md
* [Compute quality statistics](/skills/galaxy-bridge/galaxy_skills/compute-quality-statistics) galaxy_skills/compute-quality-statistics.md
* [Convert, Merge, Randomize](/skills/galaxy-bridge/galaxy_skills/convert-merge-randomize) galaxy_skills/convert-merge-randomize.md
* [Convert](/skills/galaxy-bridge/galaxy_skills/convert) galaxy_skills/convert.md
* [Count](/skills/galaxy-bridge/galaxy_skills/count) galaxy_skills/count.md
* [Create assemblies with Unicycler](/skills/galaxy-bridge/galaxy_skills/create-assemblies-with-unicycler) galaxy_skills/create-assemblies-with-unicycler.md
* [Cutadapt](/skills/galaxy-bridge/galaxy_skills/cutadapt) galaxy_skills/cutadapt.md
* [DAVID](/skills/galaxy-bridge/galaxy_skills/david) galaxy_skills/david.md
* [DeepVariant](/skills/galaxy-bridge/galaxy_skills/deepvariant) galaxy_skills/deepvariant.md
* [Delta-Filter](/skills/galaxy-bridge/galaxy_skills/delta-filter) galaxy_skills/delta-filter.md
* [DESeq2](/skills/galaxy-bridge/galaxy_skills/deseq2) galaxy_skills/deseq2.md
* [DEXSeq-Count](/skills/galaxy-bridge/galaxy_skills/dexseq-count) galaxy_skills/dexseq-count.md
* [DEXSeq](/skills/galaxy-bridge/galaxy_skills/dexseq) galaxy_skills/dexseq.md
* [Diamond makedb](/skills/galaxy-bridge/galaxy_skills/diamond-makedb) galaxy_skills/diamond-makedb.md
* [Diamond view](/skills/galaxy-bridge/galaxy_skills/diamond-view) galaxy_skills/diamond-view.md
* [Diamond](/skills/galaxy-bridge/galaxy_skills/diamond) galaxy_skills/diamond.md
* [DiffBind](/skills/galaxy-bridge/galaxy_skills/diffbind) galaxy_skills/diffbind.md
* [DNAdiff](/skills/galaxy-bridge/galaxy_skills/dnadiff) galaxy_skills/dnadiff.md
* [Draw nucleotides distribution chart](/skills/galaxy-bridge/galaxy_skills/draw-nucleotides-distribution-chart) galaxy_skills/draw-nucleotides-distribution-chart.md
* [Draw quality score boxplot](/skills/galaxy-bridge/galaxy_skills/draw-quality-score-boxplot) galaxy_skills/draw-quality-score-boxplot.md
* [edgeR](/skills/galaxy-bridge/galaxy_skills/edger) galaxy_skills/edger.md
* [Extract MAF blocks](/skills/galaxy-bridge/galaxy_skills/extract-maf-blocks) galaxy_skills/extract-maf-blocks.md
* [Falco](/skills/galaxy-bridge/galaxy_skills/falco) galaxy_skills/falco.md
* [faSplit](/skills/galaxy-bridge/galaxy_skills/fasplit) galaxy_skills/fasplit.md
* [Fasta Statistics](/skills/galaxy-bridge/galaxy_skills/fasta-statistics) galaxy_skills/fasta-statistics.md
* [fastp](/skills/galaxy-bridge/galaxy_skills/fastp) galaxy_skills/fastp.md
* [FASTQ info](/skills/galaxy-bridge/galaxy_skills/fastq-info) galaxy_skills/fastq-info.md
* [FASTQ Summary Statistics](/skills/galaxy-bridge/galaxy_skills/fastq-summary-statistics) galaxy_skills/fastq-summary-statistics.md
* [FastQC](/skills/galaxy-bridge/galaxy_skills/fastqc) galaxy_skills/fastqc.md
* [FASTQE](/skills/galaxy-bridge/galaxy_skills/fastqe) galaxy_skills/fastqe.md
* [featureCounts](/skills/galaxy-bridge/galaxy_skills/featurecounts) galaxy_skills/featurecounts.md
* [filtlong](/skills/galaxy-bridge/galaxy_skills/filtlong) galaxy_skills/filtlong.md
* [Flye assembly](/skills/galaxy-bridge/galaxy_skills/flye-assembly) galaxy_skills/flye-assembly.md
* [FreeBayes](/skills/galaxy-bridge/galaxy_skills/freebayes) galaxy_skills/freebayes.md
* [g:Profiler](/skills/galaxy-bridge/galaxy_skills/g-profiler) galaxy_skills/g-profiler.md
* [GATK4 Mutect2](/skills/galaxy-bridge/galaxy_skills/gatk4-mutect2) galaxy_skills/gatk4-mutect2.md
* [Gene length and GC content](/skills/galaxy-bridge/galaxy_skills/gene-length-and-gc-content) galaxy_skills/gene-length-and-gc-content.md
* [Generate gene to transcript map](/skills/galaxy-bridge/galaxy_skills/generate-gene-to-transcript-map) galaxy_skills/generate-gene-to-transcript-map.md
* [GPASS](/skills/galaxy-bridge/galaxy_skills/gpass) galaxy_skills/gpass.md
* [Hifiasm](/skills/galaxy-bridge/galaxy_skills/hifiasm) galaxy_skills/hifiasm.md
* [HISAT2](/skills/galaxy-bridge/galaxy_skills/hisat2) galaxy_skills/hisat2.md
* [htseq-count](/skills/galaxy-bridge/galaxy_skills/htseq-count) galaxy_skills/htseq-count.md
* [HUMAnN](/skills/galaxy-bridge/galaxy_skills/humann) galaxy_skills/humann.md
* [Insert indel qualities](/skills/galaxy-bridge/galaxy_skills/insert-indel-qualities) galaxy_skills/insert-indel-qualities.md
* [IQ-TREE](/skills/galaxy-bridge/galaxy_skills/iq-tree) galaxy_skills/iq-tree.md
* [JasmineSV](/skills/galaxy-bridge/galaxy_skills/jasminesv) galaxy_skills/jasminesv.md
* [Kc-Align](/skills/galaxy-bridge/galaxy_skills/kc-align) galaxy_skills/kc-align.md
* [Kraken taxonomic report](/skills/galaxy-bridge/galaxy_skills/kraken-taxonomic-report) galaxy_skills/kraken-taxonomic-report.md
* [Kraken2](/skills/galaxy-bridge/galaxy_skills/kraken2) galaxy_skills/kraken2.md
* [LASTZD](/skills/galaxy-bridge/galaxy_skills/lastz-d) galaxy_skills/lastz-d.md
* [LASTZ](/skills/galaxy-bridge/galaxy_skills/lastz) galaxy_skills/lastz.md
* [LD](/skills/galaxy-bridge/galaxy_skills/ld) galaxy_skills/ld.md
* [limma](/skills/galaxy-bridge/galaxy_skills/limma) galaxy_skills/limma.md
* [MACS2 bdgpeakcall](/skills/galaxy-bridge/galaxy_skills/macs2-bdgpeakcall) galaxy_skills/macs2-bdgpeakcall.md
* [MACS2 callpeak](/skills/galaxy-bridge/galaxy_skills/macs2-callpeak) galaxy_skills/macs2-callpeak.md
* [MACS2 predictd](/skills/galaxy-bridge/galaxy_skills/macs2-predictd) galaxy_skills/macs2-predictd.md
* [MAF Coverage Stats](/skills/galaxy-bridge/galaxy_skills/maf-coverage-stats) galaxy_skills/maf-coverage-stats.md
* [MAFFT add](/skills/galaxy-bridge/galaxy_skills/mafft-add) galaxy_skills/mafft-add.md
* [MAFFT](/skills/galaxy-bridge/galaxy_skills/mafft) galaxy_skills/mafft.md
* [Maker](/skills/galaxy-bridge/galaxy_skills/maker) galaxy_skills/maker.md
* [Manipulate FASTQ](/skills/galaxy-bridge/galaxy_skills/manipulate-fastq) galaxy_skills/manipulate-fastq.md
* [Map with minimap2](/skills/galaxy-bridge/galaxy_skills/map-with-minimap2) galaxy_skills/map-with-minimap2.md
* [maSigPro](/skills/galaxy-bridge/galaxy_skills/masigpro) galaxy_skills/masigpro.md
* [MaxQuant](/skills/galaxy-bridge/galaxy_skills/maxquant) galaxy_skills/maxquant.md
* [medaka consensus pipeline](/skills/galaxy-bridge/galaxy_skills/medaka-consensus-pipeline) galaxy_skills/medaka-consensus-pipeline.md
* [medaka consensus tool](/skills/galaxy-bridge/galaxy_skills/medaka-consensus-tool) galaxy_skills/medaka-consensus-tool.md
* [medaka variant pipeline](/skills/galaxy-bridge/galaxy_skills/medaka-variant-pipeline) galaxy_skills/medaka-variant-pipeline.md
* [medaka variant tool](/skills/galaxy-bridge/galaxy_skills/medaka-variant-tool) galaxy_skills/medaka-variant-tool.md
* [MEGAHIT](/skills/galaxy-bridge/galaxy_skills/megahit) galaxy_skills/megahit.md
* [MetaPhlAn](/skills/galaxy-bridge/galaxy_skills/metaphlan) galaxy_skills/metaphlan.md
* [MethylDackel](/skills/galaxy-bridge/galaxy_skills/methyldackel) galaxy_skills/methyldackel.md
* [metilene](/skills/galaxy-bridge/galaxy_skills/metilene) galaxy_skills/metilene.md
* [miniasm](/skills/galaxy-bridge/galaxy_skills/miniasm) galaxy_skills/miniasm.md
* [MiRDeep2 Mapper](/skills/galaxy-bridge/galaxy_skills/mirdeep2-mapper) galaxy_skills/mirdeep2-mapper.md
* [MiRDeep2 Quantifier](/skills/galaxy-bridge/galaxy_skills/mirdeep2-quantifier) galaxy_skills/mirdeep2-quantifier.md
* [MiRDeep2](/skills/galaxy-bridge/galaxy_skills/mirdeep2) galaxy_skills/mirdeep2.md
* [MultiQC](/skills/galaxy-bridge/galaxy_skills/multiqc) galaxy_skills/multiqc.md
* [Mummer](/skills/galaxy-bridge/galaxy_skills/mummer) galaxy_skills/mummer.md
* [Mummerplot](/skills/galaxy-bridge/galaxy_skills/mummerplot) galaxy_skills/mummerplot.md
* [NanoPlot](/skills/galaxy-bridge/galaxy_skills/nanoplot) galaxy_skills/nanoplot.md
* [Nonpareil](/skills/galaxy-bridge/galaxy_skills/nonpareil) galaxy_skills/nonpareil.md
* [Nucmer](/skills/galaxy-bridge/galaxy_skills/nucmer) galaxy_skills/nucmer.md
* [PASS](/skills/galaxy-bridge/galaxy_skills/pass) galaxy_skills/pass.md
* [Perform affine image registration (landmark-based)](/skills/galaxy-bridge/galaxy_skills/perform-affine-image-registration-landmark-based) galaxy_skills/perform-affine-image-registration-landmark-based.md
* [Phyogenetic reconstruction with RAxML](/skills/galaxy-bridge/galaxy_skills/phyogenetic-reconstruction-with-raxml) galaxy_skills/phyogenetic-reconstruction-with-raxml.md
* [PlasFlow](/skills/galaxy-bridge/galaxy_skills/plasflow) galaxy_skills/plasflow.md
* [plink](/skills/galaxy-bridge/galaxy_skills/plink) galaxy_skills/plink.md
* [plotProfile](/skills/galaxy-bridge/galaxy_skills/plotprofile) galaxy_skills/plotprofile.md
* [Porechop](/skills/galaxy-bridge/galaxy_skills/porechop) galaxy_skills/porechop.md
* [Pretext Snapshot](/skills/galaxy-bridge/galaxy_skills/pretext-snapshot) galaxy_skills/pretext-snapshot.md
* [PretextMap](/skills/galaxy-bridge/galaxy_skills/pretextmap) galaxy_skills/pretextmap.md
* [PRINSEQ](/skills/galaxy-bridge/galaxy_skills/prinseq) galaxy_skills/prinseq.md
* [Prokka](/skills/galaxy-bridge/galaxy_skills/prokka) galaxy_skills/prokka.md
* [Purge overlaps](/skills/galaxy-bridge/galaxy_skills/purge-overlaps) galaxy_skills/purge-overlaps.md
* [Pycoqc](/skills/galaxy-bridge/galaxy_skills/pycoqc) galaxy_skills/pycoqc.md
* [Quast](/skills/galaxy-bridge/galaxy_skills/quast) galaxy_skills/quast.md
* [Racon](/skills/galaxy-bridge/galaxy_skills/racon) galaxy_skills/racon.md
* [rdeval](/skills/galaxy-bridge/galaxy_skills/rdeval) galaxy_skills/rdeval.md
* [RNA STARSolo](/skills/galaxy-bridge/galaxy_skills/rna-starsolo) galaxy_skills/rna-starsolo.md
* [rnaSPAdes](/skills/galaxy-bridge/galaxy_skills/rnaspades) galaxy_skills/rnaspades.md
* [Salmon quant](/skills/galaxy-bridge/galaxy_skills/salmon-quant) galaxy_skills/salmon-quant.md
* [SALSA](/skills/galaxy-bridge/galaxy_skills/salsa) galaxy_skills/salsa.md
* [Samtools ampliconclip](/skills/galaxy-bridge/galaxy_skills/samtools-ampliconclip) galaxy_skills/samtools-ampliconclip.md
* [Samtools depth](/skills/galaxy-bridge/galaxy_skills/samtools-depth) galaxy_skills/samtools-depth.md
* [Samtools fastx](/skills/galaxy-bridge/galaxy_skills/samtools-fastx) galaxy_skills/samtools-fastx.md
* [Samtools fixmate](/skills/galaxy-bridge/galaxy_skills/samtools-fixmate) galaxy_skills/samtools-fixmate.md
* [Samtools flagstat](/skills/galaxy-bridge/galaxy_skills/samtools-flagstat) galaxy_skills/samtools-flagstat.md
* [Samtools markdup](/skills/galaxy-bridge/galaxy_skills/samtools-markdup) galaxy_skills/samtools-markdup.md
* [Samtools merge](/skills/galaxy-bridge/galaxy_skills/samtools-merge) galaxy_skills/samtools-merge.md
* [Samtools mpileup](/skills/galaxy-bridge/galaxy_skills/samtools-mpileup) galaxy_skills/samtools-mpileup.md
* [Samtools sort](/skills/galaxy-bridge/galaxy_skills/samtools-sort) galaxy_skills/samtools-sort.md
* [Samtools view](/skills/galaxy-bridge/galaxy_skills/samtools-view) galaxy_skills/samtools-view.md
* [SEACR](/skills/galaxy-bridge/galaxy_skills/seacr) galaxy_skills/seacr.md
* [SegAlign](/skills/galaxy-bridge/galaxy_skills/segalign) galaxy_skills/segalign.md
* [Seurat](/skills/galaxy-bridge/galaxy_skills/seurat) galaxy_skills/seurat.md
* [Shovill](/skills/galaxy-bridge/galaxy_skills/shovill) galaxy_skills/shovill.md
* [Show-Coords](/skills/galaxy-bridge/galaxy_skills/show-coords) galaxy_skills/show-coords.md
* [Slamdunk](/skills/galaxy-bridge/galaxy_skills/slamdunk) galaxy_skills/slamdunk.md
* [sniffles](/skills/galaxy-bridge/galaxy_skills/sniffles) galaxy_skills/sniffles.md
* [SnpEff build:](/skills/galaxy-bridge/galaxy_skills/snpeff-build) galaxy_skills/snpeff-build.md
* [SnpEff chromosome-info:](/skills/galaxy-bridge/galaxy_skills/snpeff-chromosome-info) galaxy_skills/snpeff-chromosome-info.md
* [SnpEff databases:](/skills/galaxy-bridge/galaxy_skills/snpeff-databases) galaxy_skills/snpeff-databases.md
* [SnpEff download:](/skills/galaxy-bridge/galaxy_skills/snpeff-download) galaxy_skills/snpeff-download.md
* [SnpEff eff:](/skills/galaxy-bridge/galaxy_skills/snpeff-eff) galaxy_skills/snpeff-eff.md
* [SPAdes](/skills/galaxy-bridge/galaxy_skills/spades) galaxy_skills/spades.md
* [Strelka Germline](/skills/galaxy-bridge/galaxy_skills/strelka-germline) galaxy_skills/strelka-germline.md
* [Strelka Somatic](/skills/galaxy-bridge/galaxy_skills/strelka-somatic) galaxy_skills/strelka-somatic.md
* [StringTie merge](/skills/galaxy-bridge/galaxy_skills/stringtie-merge) galaxy_skills/stringtie-merge.md
* [StringTie](/skills/galaxy-bridge/galaxy_skills/stringtie) galaxy_skills/stringtie.md
* [Summary Statistics](/skills/galaxy-bridge/galaxy_skills/summary-statistics) galaxy_skills/summary-statistics.md
* [TransDecoder](/skills/galaxy-bridge/galaxy_skills/transdecoder) galaxy_skills/transdecoder.md
* [Trim Galore!](/skills/galaxy-bridge/galaxy_skills/trim-galore) galaxy_skills/trim-galore.md
* [Trimmomatic](/skills/galaxy-bridge/galaxy_skills/trimmomatic) galaxy_skills/trimmomatic.md
* [Trinity](/skills/galaxy-bridge/galaxy_skills/trinity) galaxy_skills/trinity.md
* [Trinotate](/skills/galaxy-bridge/galaxy_skills/trinotate) galaxy_skills/trinotate.md
* [tximport](/skills/galaxy-bridge/galaxy_skills/tximport) galaxy_skills/tximport.md
* [UMI-tools count](/skills/galaxy-bridge/galaxy_skills/umi-tools-count) galaxy_skills/umi-tools-count.md
* [UMI-tools deduplicate](/skills/galaxy-bridge/galaxy_skills/umi-tools-deduplicate) galaxy_skills/umi-tools-deduplicate.md
* [UMI-tools extract](/skills/galaxy-bridge/galaxy_skills/umi-tools-extract) galaxy_skills/umi-tools-extract.md
* [UMI-tools whitelist](/skills/galaxy-bridge/galaxy_skills/umi-tools-whitelist) galaxy_skills/umi-tools-whitelist.md
* [VCF to MAF Custom Track](/skills/galaxy-bridge/galaxy_skills/vcf-to-maf-custom-track) galaxy_skills/vcf-to-maf-custom-track.md
* [velvetg](/skills/galaxy-bridge/galaxy_skills/velvetg) galaxy_skills/velvetg.md
* [velveth](/skills/galaxy-bridge/galaxy_skills/velveth) galaxy_skills/velveth.md
* [VelvetOptimiser](/skills/galaxy-bridge/galaxy_skills/velvetoptimiser) galaxy_skills/velvetoptimiser.md
* [VSearch alignment](/skills/galaxy-bridge/galaxy_skills/vsearch-alignment) galaxy_skills/vsearch-alignment.md
* [VSearch chimera detection](/skills/galaxy-bridge/galaxy_skills/vsearch-chimera-detection) galaxy_skills/vsearch-chimera-detection.md
* [VSearch clustering](/skills/galaxy-bridge/galaxy_skills/vsearch-clustering) galaxy_skills/vsearch-clustering.md
* [VSearch dereplication](/skills/galaxy-bridge/galaxy_skills/vsearch-dereplication) galaxy_skills/vsearch-dereplication.md
* [VSearch masking](/skills/galaxy-bridge/galaxy_skills/vsearch-masking) galaxy_skills/vsearch-masking.md
* [VSearch search](/skills/galaxy-bridge/galaxy_skills/vsearch-search) galaxy_skills/vsearch-search.md
* [VSearch shuffling](/skills/galaxy-bridge/galaxy_skills/vsearch-shuffling) galaxy_skills/vsearch-shuffling.md
* [VSearch sorting](/skills/galaxy-bridge/galaxy_skills/vsearch-sorting) galaxy_skills/vsearch-sorting.md
* [Winnowmap](/skills/galaxy-bridge/galaxy_skills/winnowmap) galaxy_skills/winnowmap.md
