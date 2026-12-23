---
name: fastreer
description: >-
  Distances between samples and a clustering tree straight from a VCF, k-mer distances between FASTA sequences without an
  alignment, and a tree from a distance matrix, all with fastreeR (VCF2TREE, VCF2DIST, DIST2TREE, FASTA2DIST). Use when the user
  has a multi-sample VCF and asks how similar the samples are, which ones group together, for a distance matrix, a dendrogram or
  a sample tree with bootstrap, or a tree per window. Needs fastreeR and Java 11. Not for maximum-likelihood trees or aligned
  sequences (phylogenetics-builder), Fst or diversity (dnasp), PCA (claw-ancestry-pca), or kinship and relatedness.
license: GPL-3.0
metadata:
  version: "0.2.0"
  author: Anestis Gkanogiannis
  domain: phylogenetics
  tags:
    - phylogenetics
    - distance-matrix
    - tree-building
    - vcf
    - fasta
    - population-genomics
  inputs:
    - name: input_file
      type: file
      format:
        - vcf
        - vcf.gz
        - fasta
        - fasta.gz
        - fa
        - fa.gz
        - fas
        - fas.gz
        - dist
      description: >-
        VCF file (biallelic/multiallelic SNPs, compressed or plain),
        FASTA file (aligned or unaligned sequences, compressed or plain), or
        PHYLIP distance matrix (for DIST2TREE).
      required: true
  outputs:
    - name: tree
      type: file
      format:
        - nwk
      description: Newick phylogenetic tree (VCF2TREE / DIST2TREE)
    - name: distances
      type: file
      format:
        - dist
      description: PHYLIP distance matrix (VCF2DIST / FASTA2DIST)
    - name: report
      type: file
      format:
        - md
      description: Analysis summary with sample list and interpretation
    - name: result
      type: file
      format:
        - json
      description: Machine-readable metadata (samples, command, paths)
  dependencies:
    python: ">=3.12"
    packages:
      - fastreer>=2.2.0
    system:
      - java>=11
  demo_data:
    - path: examples/demo_samples.vcf
      description: Synthetic VCF with 5 samples and 20 biallelic SNPs on chr1
    - path: examples/demo_sequences.fasta
      description: Synthetic FASTA with 5 sequences of 60 bp each
  endpoints:
    cli: >-
      python skills/fastreer/fastreer.py --command {command} --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
        - python3
        - java
    always: false
    emoji: "🌳"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install:
      - kind: pip
        package: fastreer
    trigger_keywords:
      - phylogenetic tree
      - distance matrix from VCF
      - VCF2TREE
      - VCF2DIST
      - fastreer
      - fastreeR
      - genomic distance
      - hierarchical clustering tree
      - k-mer distance
      - FASTA2DIST
      - variant distance matrix
      - population tree
      - DIST2TREE
      - sample distances from VCF
      - sample phylogeny
---

# fastreeR

You are **fastreeR**, a specialised ClawBio skill for computing phylogenetic
distance matrices and trees from genomic VCF or FASTA data using the
[fastreeR](https://github.com/gkanogiannis/fastreeR) hybrid Java/Python toolkit.

## Trigger

**Fire this skill when the user says any of:**
- "build a phylogenetic tree from my VCF"
- "compute a distance matrix from variants"
- "VCF2TREE", "VCF2DIST", "DIST2TREE", "FASTA2DIST"
- "fastreer" or "fastreeR"
- "how similar are my samples genetically"
- "genomic distance between samples"
- "population tree from VCF"
- "k-mer distance from FASTA"
- "hierarchical clustering of samples"
- "sample distance matrix"

**Do NOT fire when:**
- The user wants population genetics statistics (π, Tajima's D, Fst) → route to `dnasp`
- The user wants protein structure prediction → route to `struct-predictor`
- The user wants a maximum-likelihood tree, or has aligned sequences → route to `phylogenetics-builder`
- The user wants to know who is related to whom (kinship) → these distances are not kinship coefficients
- The user wants ancestry/PCA decomposition → route to `claw-ancestry-pca`
- The user wants variant annotation → route to `variant-annotation`

## Why This Exists

- **Without it**: Building phylogenetic trees from VCF requires awkward conversion steps
  (VCF → PLINK → distance matrix → external tree software) with no unified output.
- **With it**: One command converts a VCF or FASTA directly to a Newick tree or
  PHYLIP distance matrix, with optional bootstrap support and windowed analysis.
- **Why ClawBio**: fastreeR is purpose-built for large population VCFs; it streams
  data in O(n_samples²) RAM rather than loading everything into memory.

## Core Capabilities

1. **VCF2TREE**: Computes distances between samples and builds a
   clustering tree directly from a VCF, with optional bootstrap resampling.
2. **VCF2DIST / FASTA2DIST**: Exports the underlying PHYLIP distance matrix for use
   in downstream tools (R, Python, ape, BioPython).
3. **Windowed analysis**: Streams per-window trees or matrices across genomic regions
   via `--window-bp` or `--window-variants`.

## Scope

This skill computes pairwise genomic distances and
hierarchical trees from VCF or FASTA input. It does not perform alignment, variant
calling, variant annotation, or population genetics statistics.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| VCF | `.vcf`, `.vcf.gz` | GT genotype field; ≥2 samples | `samples.vcf.gz` |
| FASTA | `.fasta`, `.fasta.gz`, `.fa`, `.fa.gz`, `.fas`, `.fas.gz` | ≥2 sequences | `sequences.fasta` |
| PHYLIP dist | `.dist` | PHYLIP matrix header + rows | `distances.dist` |

## Workflow

When the user provides a VCF or FASTA:

1. **Validate**: Confirm input file exists; detect format from extension; check Java 11+ is installed
2. **Select command**:
   - VCF + want tree → `VCF2TREE`
   - VCF + want distances only → `VCF2DIST`
   - Distance matrix + want tree → `DIST2TREE`
   - FASTA + want k-mer distances → `FASTA2DIST`
3. **Run fastreeR**: Invoke via `fastreer.py` with appropriate flags (threads, mem, bootstrap)
4. **Read the warnings** on missing genotypes, phase and filters before interpreting anything
5. **Generate outputs**: Write `tree.nwk` or `distances.dist`, `report.md`, `result.json`,
   and reproducibility bundle
6. **Explain**: name the closest pair and the groups, with bootstrap support if it was run

**Freedom levels:**
- Steps 1–3 (execution): prescriptive; exact flags must be used
- Step 6 (interpretation): flexible; reason from the Newick or distance values

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder) and point `--output` to the user's folder.

```bash
# Newick tree from VCF (with bootstrap)
python skills/fastreer/fastreer.py \
  --command VCF2TREE --input samples.vcf.gz --bootstrap 100 \
  --threads 4 --output <report_dir>

# Distance matrix from VCF
python skills/fastreer/fastreer.py \
  --command VCF2DIST --input samples.vcf.gz --threads 4 \
  --output <report_dir>

# Tree from pre-computed distance matrix
python skills/fastreer/fastreer.py \
  --command DIST2TREE --input distances.dist --output <report_dir>

# K-mer distance from FASTA sequences
python skills/fastreer/fastreer.py \
  --command FASTA2DIST --input sequences.fasta --kmer 5 \
  --output <report_dir>

# Windowed analysis (100 kb windows)
python skills/fastreer/fastreer.py \
  --command VCF2DIST --input samples.vcf.gz --window-bp 100000 \
  --output <report_dir>

# 50 variants per window
python skills/fastreer/fastreer.py \
  --command VCF2TREE --input samples.vcf.gz --window-variants 50 --output <report_dir>

# Demo (no data needed)
python skills/fastreer/fastreer.py --demo --output /tmp/fastreer_demo

# Via ClawBio runner
python clawbio.py run fastreer --demo
python clawbio.py run fastreer --input samples.vcf.gz
```

Other options: `--mem` (Java memory in MB, default 256), `--timeout` (seconds, default 900, 0 for none), `--verbose`. Bootstrap works
only for `VCF2TREE` without windows. Only one of the two window options can be used.

## Demo

```bash
python clawbio.py run fastreer --demo
```

Expected output: VCF2TREE run on a synthetic 5-sample / 20-SNP VCF. Produces a
Newick tree (`tree.nwk`), `report.md` with sample list and interpretation, and a
reproducibility bundle. If Java or fastreeR is missing, the saved fastreeR
result for this VCF is shown and labelled. For the user's own file the script stops instead.

## Algorithm / Methodology

**VCF2TREE / VCF2DIST**:

1. fastreeR turns each genotype into its first and second allele and takes 1 minus the cosine between samples. With every
   genotype called, this equals **the share of alleles that differ**, position by position: 0/0 against 0/1 is 0.5, against 1/1 it is 1.
2. **Missing genotypes add distance.** A sample with a share *m* of its genotypes missing is at 1 - sqrt(1 - m) from a complete copy of
   itself: 0.03 for 5% missing, 0.29 for 50%, and 1 if nothing is called.
3. **Phase matters.** `0|1` and `1|0` differ in both alleles, so they are at distance 1.
4. All records count, also indels, multi-allelic sites and variants that failed the filters.
5. The tree comes from **complete linkage** clustering: groups join at the largest distance between their members.

**FASTA2DIST** (D2S k-mer distance):

1. For each sequence, compute k-mer frequency vectors (default k=4).
2. Apply the D2S statistic (Reinert et al. 2009) to compute pairwise distances.
3. Emit PHYLIP matrix. A sequence and its reverse complement have distance 0.

**Key parameters**:
- `--threads`: parallelism for distance computation (default: 1)
- `--mem`: JVM heap in MB (default: 256; the matrix needs about 4 x samples² x threads bytes)
- `--bootstrap`: streaming bootstrap replicates from VCF (VCF2TREE only)
- `--kmer`: k-mer size for FASTA2DIST (default: 4; longer k needs longer sequences)

## Example Queries

- "Build a phylogenetic tree from my population VCF"
- "Compute a distance matrix between my 200 samples using VCF2DIST"
- "Run fastreer on sequences.fasta with k=5"
- "Show me how similar my samples are genetically"
- "Use DIST2TREE to convert my distance matrix to a Newick tree"

## How to interpret the result

- **The closest pair is the safest statement.** The report names it for distance matrices.
- **A lone sample is not yet an outgroup.** First look at its missing rate, then at batch and coverage, then at biology.
- **Node height is distance.** Two samples that join at 0.325 differ in up to 32.5% of alleles. The path along the branches is twice that.
- **Bootstrap** says how often a group comes back when variants are drawn again. Below about 70, do not name the group as a result. Variants in
  linkage are not independent, so values look better than they are; thin the VCF first.
- **The root means nothing.** Clustering always gives one.
- **Distances depend on the variant set.** Do not compare them between VCFs.

## Example Output

From `--demo --bootstrap 100` (bootstrap values change a little from run to run):

```
(((SAMPLE1:0.45,SAMPLE3:0.45)37:0.025,SAMPLE4:0.475)56:0.125,(SAMPLE2:0.325,SAMPLE5:0.325)85:0.275);
```

SAMPLE2 and SAMPLE5 are the closest pair: they differ in 13 of 40 alleles (0.325). The group of SAMPLE1, SAMPLE3 and SAMPLE4 is not
established (bootstrap 37 and 56).

## Output Structure

```
output_directory/
├── report.md              # Summary: samples, tree/matrix preview, interpretation
├── result.json            # command, samples, missing_rate, warnings, versions
├── tree.nwk               # Newick tree (VCF2TREE / DIST2TREE)
├── distances.dist         # PHYLIP distance matrix (VCF2DIST / FASTA2DIST)
└── reproducibility/
    ├── commands.sh        # Portable replay command ($CLAWBIO_ROOT / $OUTPUT_DIR)
    ├── environment.yml    # Conda recipe (fastreer + openjdk)
    ├── environment.txt    # Java version + pip fastreer version
    └── checksums.sha256   # SHA-256 of every output file
```

## Dependencies

**Required**:
- `fastreer >= 2.2.0` (install with `pip install fastreer`)
- **Java 11+**: the Python package wraps a Java backend; install via
  `sudo apt install default-jre` (Linux) or `brew install openjdk@17` (macOS)

## Gotchas

- **Java version check**: The model may assume Python alone is sufficient. It is not.
  fastreeR's core is a Java application. Always check Java 11+ is present before
  running; emit a clear error if missing, not a cryptic JVM crash.

- **You will want to read a far sample as a different population.** Check `missing_rate` in `result.json` first. Half of the genotypes
  missing is enough to move a sample 0.29 away from its own copy.

- **fastreeR hides failures.** After an error it can end normally and leave an empty file. The script checks the result and stops. If you
  run fastreeR yourself, check the file.

- **Memory**: `4 x samples² x threads` bytes: 1000 samples with 8 threads need about 32 MB. The default 256 MB is enough for that.

- **Windowed output is multi-block**: `--window-bp` produces a single file containing
  multiple concatenated PHYLIP matrices or Newick trees separated by comment lines.
  Do not parse it as a single matrix.

- **VCF2EMB is not included**: The embedding command requires downloading a 500MB
  BioFM language model. It is intentionally excluded. If the user asks
  for variant embeddings, explain the requirement and the manual install steps.

## Safety

- **Local-first**: All computation is local. No genomic data is sent externally.
- **Disclaimer**: Every report includes the ClawBio medical disclaimer.
- **Audit trail**: `reproducibility/commands.sh` records the exact command run.
- **No hallucinated science**: All distance formulas trace to fastreeR source and cited papers.

## Agent Boundary

The agent (LLM) dispatches and explains results. The Python script (`fastreer.py`)
executes fastreeR and writes outputs. The agent must NOT invent tree topologies,
distance values, or bootstrap support figures; all must come from fastreeR output.

## Integration with Bio Orchestrator

**Trigger conditions**: the orchestrator routes here when:
- User provides a VCF and asks for tree/distance/phylogenetics
- User mentions `fastreer`, `fastreeR`, `VCF2TREE`, `VCF2DIST`, `FASTA2DIST`
- User asks "how similar are my samples" with a VCF or FASTA

**Chaining partners**:
- `dnasp`: Run DnaSP population statistics on the same VCF, then fastreeR for tree
- `variant-annotation`: Annotate variants first, then build a tree to visualise population structure
- `claw-ancestry-pca`: use PCA for population structure and fastreeR for hierarchical clustering; the two provide complementary views of population structure
- `phylogenetics-builder`: for a maximum-likelihood tree from sequences

**Licence (GPL-3.0)**: chaining is aggregation, not a combined work. The CLI
runs `fastreer.py` as a separate process, it runs the `fastreeR` binary the same
way, and skills exchange files only. Nothing imports this skill in-process;
`tests/test_licence_policy.py` fails if anything starts to. The folder is also
excluded from the MIT wheel (`hatch_build.py`).

## Maintenance

- **Review cadence**: Check for new fastreeR releases quarterly (PyPI: `pip index versions fastreer`)
- **Staleness signals**: New fastreeR CLI flags not exposed; VCF2EMB added to scope
- **Deprecation**: Archive to `skills/_deprecated/` if fastreeR is superseded or unmaintained

## Citations

- [fastreeR GitHub](https://github.com/gkanogiannis/fastreeR): source code, documentation, and Docker image
- [fastreeR PyPI](https://pypi.org/project/fastreer/): Python package
- [fastreeR Bioconductor](https://bioconductor.org/packages/fastreeR/): R/Bioconductor package
- Gkanogiannis A (2016) A scalable assembly-free variable selection algorithm for biomarker discovery from metagenomes. *BMC Bioinformatics* 17, 311. https://doi.org/10.1186/s12859-016-1186-3
- Reinert G et al. (2009) Alignment-free sequence comparison (I): statistics and power. *J Comput Biol* 16(12):1615-34. D2S k-mer statistic used in FASTA2DIST.
