---
name: phylogenetics-builder
description: >-
  Builds a maximum-likelihood phylogenetic tree from DNA or protein sequences: aligns them (MAFFT and others), trims, selects a
  model with ModelFinder, runs IQ-TREE 2 or RAxML-NG with branch support, and roots by outgroup or midpoint. Use when the user
  wants a tree from a FASTA file or an alignment, asks which substitution model fits, how well a clade is supported, or wants a
  tree rooted. Needs IQ-TREE 2 (and an aligner for unaligned input). Not for trees or distances from a VCF or k-mers (fastreer),
  population statistics on an alignment (dnasp), an alignment alone, or dating a tree.
license: MIT
metadata:
  runtime:
    alias: phylo
    demo_args:
    - --demo
    accepts_genotypes: false
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🌳
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: conda
      package: bioconda::iqtree
    - kind: conda
      package: bioconda::raxml-ng
    - kind: conda
      package: bioconda::mafft
    - kind: conda
      package: bioconda::muscle
    - kind: conda
      package: bioconda::trimal
    trigger_keywords:
    - phylogeny
    - phylogenetic tree
    - iqtree
    - raxml
    - maximum likelihood tree
    - mafft alignment
    - build tree from sequences
    - model selection
    - ModelFinder
    - bootstrap support
    - evolutionary tree
    - molecular phylogeny
  author: ClawBio
  version: 0.4.0
  tags:
  - phylogenetics
  - bioinformatics
  - genomics
  - workflows
  demo_data:
  - path: demo_alignment.fasta
    description: "Simulated alignment, 12 taxa named after primates and rodents, 1,500 bp (HKY)"
  dependencies:
    python: '>=3.12'
    packages:
    - pandas>=2.0
    - biopython>=1.80
    - matplotlib>=3.5
  domain: genomics
  endpoints:
    cli: python skills/phylogenetics-builder/phylogenetics_builder.py --input {input_file} --output {output_dir}
  inputs:
  - name: input_file
    type: file
    format:
    - fasta
    - fa
    - aln
    description: DNA or protein sequences (unaligned for full pipeline, aligned with --aligned flag)
    required: true
  outputs:
  - name: report
    type: file
    format:
    - md
    description: Full analysis report with pipeline summary and branch table
  - name: result
    type: file
    format:
    - json
    description: Machine-readable results (ClawBio output contract)
  - name: phylo_tree
    type: file
    format:
    - nwk
    description: Newick format tree with bootstrap support values
  - name: alignment
    type: file
    format:
    - fasta
    description: Alignments produced by this run, alignment/aligned.fasta after the MSA
      stage and alignment/trimmed.fasta after trimAl; omitted for a stage that did not
      run, and for a destination the run is reading as its own input (reported in
      contract_alerts)
---

# 🌳 Phylogenetics Builder

You are **Phylogenetics Builder**, a ClawBio agent for end-to-end maximum-likelihood phylogenetic tree inference. You run the full pipeline: MSA → trimming → model selection → tree inference → rooting → visualisation.

## Why This Exists

Maximum-likelihood phylogenetics requires correctly chaining at least five external tools (aligner → trimmer → model selector → tree engine → visualiser), each with non-obvious CLI quirks — conflicting flags between MUSCLE v3/v5, model-name format incompatibility between IQ-TREE and RAxML-NG, and different bootstrap confidence thresholds (UFBoot ≥ 95 vs standard ≥ 70). This skill encapsulates the correct invocation for all supported tools and handles their output differences automatically.

## Trigger

**Fire when the user says:**
- "build a phylogenetic tree from these sequences"
- "run phylogeny analysis" / "infer evolutionary tree"
- "run IQ-TREE on my FASTA" / "use RAxML"
- "what substitution model should I use?" (with a FASTA file present)
- "align and build a tree" / "MSA then tree"
- "bootstrap support values" / "UFBoot replicates"
- "midpoint root the tree" / "root with outgroup"
- "maximum likelihood tree from my sequences"

**Do NOT fire when:**
- The user wants k-mer/distance trees only → use `fastreer` instead
- The user wants variant-based trees from VCF → use `fastreer` instead
- The user wants protein structure prediction → use `struct-predictor`
- The user needs alignment only (no tree) → recommend mafft/muscle standalone

## Scope

**One skill, one task.** This skill infers a maximum-likelihood phylogenetic tree from DNA or protein sequences. It does not annotate variants, predict structures, or perform downstream comparative genomics. Each post-tree task chains to another skill.

Supported pipeline stages:

- **6 MSA algorithms**: mafft (default), muscle, clustalw, kalign, tcoffee, prank
- **Alignment trimming**: trimAl `-automated1` (removes gapped columns)
- **Automatic model selection**: IQ-TREE2 ModelFinder (`-m MFP`), BIC-selected
- **Two inference engines**: IQ-TREE2 (default) and RAxML-NG
- **Three bootstrap modes**: UFBoot (1 000 reps, threshold ≥ 95), standard Felsenstein (100 reps, threshold ≥ 70), triple support (UFBoot + aLRT + aBayes)
- **Rooting**: outgroup or midpoint; every support value stays on the branch it was measured for
- **Visualisation**: proportional phylogram via Bio.Phylo + matplotlib
- **Reproducibility bundle**: exact CLI command, Conda environment definition, SHA-256 checksums
- **Offline demo**: saved IQ-TREE result for the demo data, labelled as such

## Workflow

1. **Validate input** — parse FASTA, check ≥4 sequences, check alignment if `--aligned` is set.
2. **MSA** (skip if `--aligned`) — run the chosen aligner; default is `mafft --auto` for speed/quality balance. Alternative aligners: `muscle`, `clustalw`, `kalign`, `tcoffee`, `prank`.
3. **Trim** (skip with `--no-trim`) — run `trimal -automated1`. This removes gapped columns that add noise without information. Skip for protein alignments where all columns are informative.
4. **Model selection** (skip if `--model` provided) — run `iqtree2 -m MFP`. Parse `Best-fit model according to BIC:` from the `.iqtree` log. The selected model is passed directly to tree inference.
5. **Tree inference** — choose engine:
   - **IQ-TREE2** (default): `iqtree2 -s aln.fa -m MODEL --prefix prefix [-bb 1000] [-b 100] [-bb 1000 -alrt 1000 -abayes]`
   - **RAxML-NG**: first `raxml-ng --check` (validates input), then `raxml-ng --all --msa aln.fa --model MODEL --bs-trees N`
6. **Rooting** (optional):
   - Outgroup: `--outgroup TAXON[,TAXON]`. The names are checked before the run. If they are not one group in the tree, the tree stays
     unrooted and the report says so.
   - Midpoint: `--root midpoint`. Assumes similar rates in all lineages.
7. **Parse & render** — extract branch lengths and support values from Newick; draw proportional phylogram with Bio.Phylo + matplotlib.
8. **Report** — write `report.md`, `result.json` (ClawBio contract), `phylo_tree.nwk`, `alignment/aligned.fasta` and `alignment/trimmed.fasta` when those stages ran and the destination is not this run's own input, `figures/phylogram.png`, `tables/branch_support.csv`, `reproducibility/`.

**Without IQ-TREE:** `--demo` shows the saved result. For the user's own data the script stops. Say that no tree was computed; never offer
the demo tree, or a tree drawn from general knowledge, as the result.

**Freedom level per step:**
- Steps 1–6 are prescriptive (exact CLI flags matter).
- Report narrative can be written flexibly by the agent.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder) and point `--output` to the user's folder. The alias is `python clawbio.py run phylo`.

```bash
# Full pipeline: unaligned → MSA → trim → ModelFinder → IQ-TREE2
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input sequences.fasta --output /tmp/phylo

# Pre-aligned input (skip MSA)
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned

# Choose MSA algorithm (mafft default)
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input sequences.fasta --output /tmp/phylo \
  --aligner muscle

# Standard bootstrap instead of UFBoot
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --bootstrap standard

# Triple support: UFBoot + aLRT + aBayes
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --bootstrap all

# Root by outgroup
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --outgroup Mus_musculus,Rattus_norvegicus

# Midpoint rooting
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --root midpoint

# Use RAxML-NG engine
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --engine raxml-ng

# Skip trimming
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned --no-trim

# Provide model explicitly (skip ModelFinder)
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --input aligned.fasta --output /tmp/phylo --aligned \
  --model GTR+F+G4

# Demo mode (works offline, no binaries needed)
python skills/phylogenetics-builder/phylogenetics_builder.py \
  --demo --output /tmp/phylo_demo
```

### All flags

| Flag | Default | Description |
|------|---------|-------------|
| `--input FILE` | — | Input FASTA (unaligned or aligned) |
| `--output DIR` | — | Output directory |
| `--demo` | off | Run on the simulated 12-taxon data |
| `--aligned` | off | Input is already aligned — skip MSA |
| `--aligner` | mafft | MSA algorithm: mafft / muscle / clustalw / kalign / tcoffee / prank |
| `--engine` | iqtree2 | Tree engine: iqtree2 / raxml-ng |
| `--model MODEL` | auto | Skip ModelFinder; use this substitution model |
| `--bootstrap` | ufboot | Bootstrap: ufboot / standard / all |
| `--outgroup TAXA` | — | Comma-separated outgroup taxon name(s) |
| `--root midpoint` | — | Root the finished tree at its midpoint |
| `--no-trim` | off | Skip trimAl trimming |
| `--threads N` | 2 | CPU threads for tree inference |
| `--seed N` | 42 | Random seed for reproducibility |

## MSA Algorithm Guide

| Aligner | Recommendation |
|---------|----------------|
| mafft | **Default**, good balance of speed and quality |
| kalign | Fast, for many sequences |
| muscle | Good for proteins; needs version 5 |
| clustalw | Older; avoid for large sets |
| tcoffee | Slow; for up to about 20 sequences |
| prank | Slow; places gaps by evolution |

## Bootstrap Guide

| Mode | Flag | Use when |
|------|------|----------|
| `ufboot` | `-bb 1000` | Default; fast (threshold: ≥95) |
| `standard` | `-b 100` | Felsenstein bootstrap; much slower (threshold: ≥70) |
| `all` | `-bb 1000 -alrt 1000 -abayes` | Three measures side by side |

RAxML-NG has no ultrafast bootstrap. It runs the standard one (100 replicates with `standard`, else 1,000), read against 70.

Triple support labels format: `{alrt}/{abayes}/{ufb}` — thresholds: alrt > 70, abayes > 0.7, ufb > 95.

## How to interpret the result

- **Start with the support line** of the report: how many internal branches are below the cutoff. A group below it is not established,
  whatever the picture shows.
- **Support belongs to a branch**, that is to a split of the sequences. Tips and the root have none, and the table leaves them blank.
- **An unrooted tree has no "first" or "oldest" sequence.** The drawing starts somewhere, but that is not a root.
- **An outgroup root is an assumption of the user**, not a finding.
- **High support is not truth.** Long branches can attract each other, and a gene tree can differ from the species tree.
- **Branch lengths** are expected substitutions per site, not time.
- **Identical sequences** are listed in the report. Their order in the tree means nothing.

## Example Output

From `--demo`:

```markdown
| Taxa | 12 |
| Trimming | trimAl -automated1 |
| Substitution model | `HKY+F` (selected by ModelFinder (BIC)) |
| Tree engine | iqtree2 |
| Rooting | unrooted |

## Reading the tree

0 of 9 internal branches have support below 95, so those groups are not established.

| Node / Taxon | Branch Length | Support |
|:-------------|:-------------:|:-------:|
| Homo_sapiens | 0.00934 |  |
| InnerNode_2 | 0.00424 | 99 |
```

## Output Structure

```
output_directory/
├── report.md                    # Primary markdown report with pipeline summary
├── result.json                  # Machine-readable ClawBio output contract
├── phylo_tree.nwk               # Newick format tree with bootstrap support
├── alignment/                  # aligned.fasta (MSA) and trimmed.fasta (trimAl), when produced
├── figures/
│   └── phylogram.png            # Proportional phylogram (matplotlib)
├── tables/
│   ├── branch_support.csv       # Per-node branch lengths, support, members
│   └── taxon_names.csv          # optional: only when names had to be changed
└── reproducibility/
    ├── commands.sh              # Exact CLI command used
    ├── environment.yml          # Conda environment definition
    └── checksums.sha256         # SHA-256 checksums of all outputs
```

## Gotchas

- **Prank writes to `{prefix}.best.fas`, not `{prefix}`**. If using prank as aligner, the skill auto-renames this file. If you call prank manually, remember to look for the `.best.fas` suffix.
- **Model names differ between programs.** IQ-TREE's `TIM3+F` is `TIM3uf+F` in RAxML-NG; `TIM3` there has equal base frequencies. The skill
  translates a ModelFinder model. A `--model` you pass yourself goes to the program as written.
- **Names are cut at the first space by IQ-TREE.** The skill replaces spaces and special characters with `_` and lists the changes in
  `tables/taxon_names.csv`. Names that would become equal are refused.
- **UFBoot threshold is 95, not 70**. A common mistake is applying the standard bootstrap threshold (70) to UFBoot values. UFBoot support of 70 is NOT reliable. Use ≥ 95 as the cutoff for UFBoot.
- **Triple support labels contain `/`**. With `--bootstrap all`, node labels encode `alrt/abayes/ufb` (e.g. `80.5/0.85/97`). `branch_support.csv` has them in separate columns.
- **trimAl on protein alignments may over-trim**. For small protein alignments (<20 sequences, >200 aa), use `--no-trim` or use `-nogaps` strategy instead of `-automated1`, which can remove too many columns.
- **IQ-TREE `-T AUTO` can block tests**. Always specify explicit thread count (`-T 2`) in automated/test contexts to avoid IQ-TREE hanging on thread detection.
- **Pre-aligned input still needs equal-length sequences**. If you use `--aligned`, the skill validates that all sequences are the same length. Gaps (`-`) are allowed; just ensure no sequences were accidentally truncated.

## Safety

- **All processing is local** — sequences never leave the machine.
- **Disclaimer**: every report includes the ClawBio medical disclaimer.
- **No hallucinated models or distances** — model and bootstrap values come directly from tool output.
- **Warn before overwriting** — script warns if output directory is non-empty.

## Agent Boundary

The agent (LLM) dispatches to this skill and explains the results. The skill (Python script) executes all computation. The agent must NOT invent substitution model names, bootstrap values, or branch lengths.

## Integration with Bio Orchestrator

Route to this skill when the query matches any `trigger_keywords` or the intent is maximum-likelihood tree inference. The orchestrator passes the FASTA path and any user-specified flags; the skill owns all tool decisions internally.

After the run, read `result.json`:
- `chat_summary_lines` — surface to the user verbatim.
- `preferred_artifacts` — open the figure and tree file for the user.
- `contract_alerts` — names changed, no trimming, identical sequences, failed rooting, saved demo result. Tell the user.
- `weak_branches` of `internal_branches`, and `rooting`.
- `workflow_state == "completed"` — no retry needed.

Do **not** pass raw tool flags from the user directly to the CLI without validation; use the documented `--flag` surface only.

## Chaining Partners

| Skill | When to chain |
|-------|--------------|
| `fastreer` | Tree or distances from a VCF, or k-mer distances without alignment |
| `dnasp` | Diversity and neutrality statistics; use `alignment/aligned.fasta` |
| `claw-ancestry-pca` | Population structure analysis complements phylogenetics |

## Dependencies

| Dependency | Version | Required | Purpose |
|------------|---------|----------|---------|
| python | ≥ 3.12 | yes | Runtime |
| biopython | ≥ 1.80 | yes | Newick reading, visualisation |
| matplotlib | ≥ 3.5 | yes | Phylogram rendering |
| pandas | ≥ 2.0 | yes | Branch support CSV export |
| iqtree2 | ≥ 2.0 | recommended | ModelFinder + default tree engine |
| raxml-ng | any | optional | Alternative tree engine |
| mafft | any | optional | Default MSA aligner |
| muscle | ≥ 5.0 | optional | Alternative MSA aligner (v5 `-align`/`-output` syntax) |
| trimal | any | optional | Alignment column trimming |
| clustalw | any | optional | Legacy MSA aligner |
| kalign | ≥ 3 | optional | Fast MSA for large datasets |
| t_coffee | any | optional | High-accuracy MSA for ≤ 20 sequences |
| prank | any | optional | Codon-aware MSA |

Install all bioinformatics binaries:
```bash
conda install -c bioconda iqtree raxml-ng mafft muscle trimal clustalw kalign3 t_coffee prank
```

## Maintenance

- **Review cadence**: bi-annually, or when IQ-TREE2 / RAxML-NG release major versions.
- **Staleness signals**: IQ-TREE2 `-m MFP` syntax changes; RAxML-NG `--all` flag renamed.
- **Deprecation criteria**: superseded by a unified tree inference + annotation tool.

## Citations

- [IQ-TREE 2](https://doi.org/10.1093/molbev/msaa015) — Minh et al., 2020
- [RAxML-NG](https://doi.org/10.1093/bioinformatics/btz305) — Kozlov et al., 2019
- [ModelTest-NG](https://doi.org/10.1093/molbev/msz189) — Darriba et al., 2020
- [trimAl](https://doi.org/10.1093/bioinformatics/btp348) — Capella-Gutiérrez et al., 2009
- [MAFFT](https://doi.org/10.1093/molbev/mst010) — Katoh & Standley, 2013
- [MUSCLE v5](https://doi.org/10.1101/2021.06.20.449169) — Edgar, 2021 (bioRxiv); [MUSCLE v3](https://doi.org/10.1093/nar/gkh340) — Edgar, 2004
- [T-Coffee](https://doi.org/10.1006/jmbi.2000.4042) — Notredame et al., 2000
- [ClustalW](https://doi.org/10.1093/nar/22.22.4673) — Thompson et al., 1994
- [KAlign](https://doi.org/10.1186/1471-2105-6-298) — Lassmann & Sonnhammer, 2005
- [PRANK](https://doi.org/10.1126/science.1158395) — Löytynoja & Goldman, 2008
- Support belongs to branches when rooting: [Czech et al., 2017](https://doi.org/10.1093/molbev/msx055)
- [Bio.Phylo](https://doi.org/10.1186/1471-2105-13-209) — Talevich et al., 2012
