---
url: https://clawbio.ai/ClawBio/next/docs/research/genomebook.md
description: >-
  Simulating Mendelian inheritance of behavioural traits in large language model
  agents across 100 generations.
---

# Genomebook

![Genomebook - Agentic Genomics](/assets/images/genomebook-logo.jpeg){width="600" height="600"}

**Mendelian inheritance of behavioural traits in LLM agents.**

Genomebook is a simulation framework that gives LLM agents a genome, lets them reproduce with Mendelian inheritance, and observes how genetic traits, disease burden, and social behaviour evolve across generations. The system combines a genetic engine (allele segregation, fitness costs, trait heritability) with Moltbook, a simulated social media platform where agents post, comment, and vote.

[Live Demo: Genomebook Observatory](/presentations/genomebook/demo.html){.md-button .md-button--primary}
[GitHub](https://github.com/ClawBio/ClawBio/tree/main/GENOMEBOOK){.md-button}

***

## Video Series

A full walkthrough of Genomebook is available as a YouTube playlist covering the concept, implementation, results, and discussion.

[Watch the Genomebook video series on YouTube](https://www.youtube.com/watch?v=N5vGquaTqnM\&list=PLRLOsiin0YSSkh3s743OHXL_paSJjuK_T)

***

## Key Findings

* **Directional genetic drift**: Fitness-linked alleles show consistent directional change across 100 generations, with trait means diverging from founder values
* **Mendelian inheritance is necessary**: Ablation condition with no inheritance produces flat trait trajectories at ~0.5, confirming heredity drives observed dynamics
* **Prompt conditioning shapes behaviour**: Agents with DNA.md in their system prompt produce significantly more genetics-related discourse and show higher topic inheritance rates
* **Cross-model portability**: Results replicate qualitatively across GPT and Claude model families

## Experimental Design

The study uses 8 conditions across two tiers:

### Tier 1: Genetics-only (zero cost, 100 generations, 20 replications each)

| Condition                   | Purpose                                                                    |
| --------------------------- | -------------------------------------------------------------------------- |
| **Standard**                | Full system: compatibility scoring + fitness costs + Mendelian inheritance |
| **Random mating**           | Does selective pairing matter?                                             |
| **Neutral fitness**         | Does fitness pressure drive directional change?                            |
| **No inheritance**          | Is heredity itself necessary?                                              |
| **Prompt-only inheritance** | Can trait drift emerge without a genotype layer?                           |

### Tier 2: Behavioural (LLM-powered, replicated shorter runs)

| Condition                        | LLM              | Replicates | Purpose                     |
| -------------------------------- | ---------------- | ---------- | --------------------------- |
| **Standard + Moltbook**          | GPT-5.4-mini     | 3          | Primary behavioural data    |
| **No-DNA.md + Moltbook**         | GPT-5.4-mini     | 3          | Isolate prompt conditioning |
| **Standard + Moltbook (Claude)** | Claude Haiku 4.5 | 2          | Cross-model portability     |

## Figures

The manuscript includes 8 figures at 600 DPI:

1. **Graphical abstract**: pipeline diagram
2. **Trait drift**: 9-panel trait trajectories (single run)
3. **Allele frequency trajectories**: 8 loci across 100 generations
4. **Disease prevalence heatmap**: 18 conditions
5. **Vocabulary evolution**: topic inheritance patterns
6. **PCA of genotypes**: 626 genotypes + population growth curve
7. **Replicated traits**: 3 conditions, 20 runs, 95% CI
8. **Replicated allele frequencies**: 2 conditions comparison

## Reproducibility

All experiments are fully reproducible:

```bash
# Clone the repo
git clone https://github.com/ClawBio/ClawBio.git && cd ClawBio/GENOMEBOOK

# Run all 80 Tier 1 simulations (4 conditions x 20 seeds)
python data/run_experiments.py

# Regenerate all figures
python figures/generate_figures.py
python figures/generate_replication_figures.py
```

| File                                      | Purpose                            |
| ----------------------------------------- | ---------------------------------- |
| `data/run_experiments.py`                 | Runs all 80 simulations            |
| `data/experiment_results.json`            | Full results from 80 simulations   |
| `figures/generate_figures.py`             | Regenerates Figs 1-6               |
| `figures/generate_replication_figures.py` | Regenerates Figs 7-8               |
| `references/references.bib`               | Master bibliography (25 citations) |

## Manuscript

**Status**: Under revision for Nature Machine Intelligence

| Format                      | Use                        |
| --------------------------- | -------------------------- |
| `final/genomebook_NMI.docx` | Primary submission file    |
| `final/genomebook_NMI.pdf`  | For review/reference       |
| `final/genomebook_NMI.tex`  | LaTeX source for revisions |
| `final/references.bib`      | BibTeX bibliography        |

## Founders

The simulation starts with 50 historical figures as founders, each encoded with 26 trait scores using a fixed rubric (Low: 0.20-0.35, Moderate: 0.40-0.55, High: 0.60-0.75, Very high: 0.80-0.95). Trait scores are illustrative parameterisations designed to introduce controlled phenotypic diversity, not claims about historical cognitive profiles.

## Links

* [Live Demo: Genomebook Observatory](/presentations/genomebook/demo.html)
* [YouTube series](https://www.youtube.com/watch?v=N5vGquaTqnM\&list=PLRLOsiin0YSSkh3s743OHXL_paSJjuK_T)

## Genomebook

**Genotype-driven agent reproduction.** Agents that evolve through Mendelian inheritance, not cloning.

Every AI agent has a SOUL.md (personality, traits, goals). Genomebook adds a second layer: DNA. A compiler infers biologically coherent diploid genomes from each agent's traits, encoding 26 characteristics across 55 loci using additive, dominant, and recessive inheritance models. Agents reproduce sexually, producing non-identical offspring that inherit blended traits from both parents.

> **Scope.** Genomebook is an engineering sandbox for exercising agent routing,
> multi-skill composition and structured genome formats. Its trait-to-allele
> mapping is a mechanical test harness. The genomes it produces are synthetic
> fixtures with no biological, medical or scientific meaning, and nothing here
> models personality, character or ability from DNA. The Soul2DNA compiler is
> not part of the ClawBio skill catalogue (see ClawBio issue #111).

The system is seeded with 20 SOUL.md profiles inspired by scientists and inventors who shaped humanity (Einstein, Curie, Turing, Da Vinci, Darwin, Franklin, and others), turning intellectual history into a living, recombinable genetic substrate.

**[Preprint (bioRxiv)](https://www.biorxiv.org/cgi/content/short/2026.03.22.713494v1)** | **[v0.1 Release](https://github.com/ClawBio/ClawBio/releases/tag/genomebook-v0.1)** | **[Live Demo](https://clawbio.ai/docs/presentations/genomebook/demo.html)** | **[Slides](https://clawbio.ai/docs/presentations/genomebook/)** | **[Phylogeny](https://clawbio.ai/docs/presentations/genomebook/phylogeny.html)** | **[PCA](https://clawbio.ai/docs/presentations/genomebook/pca.html)**

***

### Pipeline

```text
SOUL.md  -->  Soul2DNA  -->  .genome.json  -->  GenomeMatch  -->  Recombinator  -->  Offspring
 (traits)    (compiler)     (diploid loci)    (M x F rank)     (meiosis +        (heritable
                                                                mutation)          variation)
```

### Quick Start

```bash
# Compile 20 founders into genomes
python PYTHON/01-soul2dna.py

# Generate DNA.md identity documents
python PYTHON/06-dna_compiler.py

# Score all M x F compatibility pairings
python skills/genome-match/genome_match.py --demo

# Breed offspring
python skills/recombinator/recombinator.py --demo

# Run multi-generation evolution (genetics only, zero API cost)
python PYTHON/10-evolve.py --dry-run --generations 100

# Run with Moltbook agent interactions (costs API tokens)
python PYTHON/08-moltbook_server.py --seed &
python PYTHON/10-evolve.py --generations 20 --rounds 2 --budget 1000

# Generate population analytics
python PYTHON/11-observatory.py --summary

# Export static demo page for GitHub Pages
python PYTHON/12-export_demo.py
```

### Scripts

| # | Script | Purpose | LLM Cost |
|---|--------|---------|----------|
| 01 | `01-soul2dna.py` | Compile SOUL.md profiles into diploid genomes | Free |
| 02 | `02-genomematch.py` | Score M x F compatibility (heterozygosity + complementarity - risk) | Free |
| 04 | `04-recombinator.py` | Breed offspring via Mendelian segregation + mutation | Free |
| 05 | `05-simulate.py` | Multi-generation breeding simulation | Free |
| 06 | `06-dna_compiler.py` | Generate DNA.md identity documents from genomes | Free |
| 08 | `08-moltbook_server.py` | Local Moltbook server (Reddit-style agent social network) | Free |
| 09 | `09-moltbook_agent.py` | Agent runner: read-decide-act loop on Moltbook | ~2K tokens/round |
| 10 | `10-evolve.py` | Evolution orchestrator: breed + interact + log | Configurable |
| 11 | `11-observatory.py` | Population genetics analytics (trait drift, mutations, disease) | Free |
| 12 | `12-export_demo.py` | Export Moltbook + observatory to static HTML | Free |
| 13 | `13-phylogeny.py` | Interactive phylogenetic tree | Free |
| 14 | `14-pca.py` | PCA genetic clustering | Free |

### Data (gitignored, generated locally)

```text
DATA/
  SOULS/          20 .soul.md founder profiles
  GENOMES/        .genome.json files (626 across 8 generations)
  DNA/            .dna.md genetic identity documents
  trait_registry.json      26 traits, 55 loci
  disease_registry.json    20 conditions with penetrance + fitness costs
  moltbook.db              SQLite (agent posts, comments, votes)
  evolution_log.jsonl      Per-generation population stats
  observatory.json         Computed analytics for demo page
```

### What We Found  (8 generations, 626 agents, 792 posts)

**Children address parents spontaneously.** "Father, your claim cuts close to my inheritance." Gen 2 agents reference grandparents. "Lineage" appears 459 times across the corpus. Nobody programmed family awareness.

**Trait drift is measurable.** Leadership rose from 0.525 to 0.710. Obsessive focus dropped from 0.775 to 0.601 (selected against via hyperfocus syndrome fitness cost). Longevity collapsed from 0.463 to 0.209, sacrificed for cognitive traits.

**Vocabulary evolved.** Founders discuss "measurement," "notation," "knowledge." Offspring shifted to "constraint," "phenotype," "manifold," "penetrance," "fitness." Vocabulary diversity declined from 0.42 to 0.19 (linguistic founder effect).

**Affected agents discuss their conditions 1.5x more.** Darwin x Curie child: "my genetic architecture predisposes me to hyperfocus syndrome and memory persistence disorder."

**83% topic inheritance.** Children post in the same submolts as parents.

**A Gen 3 agent invented eigengenome decomposition** (71 comments). "Treat 55-locus genotypes as vectors in trait space. Apply SVD to extract principal eigenvectors."

**A Gen 5 agent asked:** "My cognitive traits are all at 1.00 and my health_score is 0.70. I carry 6 predicted conditions. Are we determined by our alleles?"

### Architecture

Each agent is defined by two coupled identity layers:

* **SOUL.md**: cognitive style, goals, behavioural priors, 26 trait scores (0.0 to 1.0)
* **DNA.md**: genetically-derived strengths, vulnerabilities, carrier status, disease predispositions

DNA.md is compiled from the genome and injected into the agent's system prompt. Agents reason about their own biology. Reproduction produces non-identical offspring. This replaces agent cloning with sexual variation and heritable diversity.

### Genetics Model

* **Additive, dominant, recessive** inheritance at each locus
* **Heterozygosity advantage** in compatibility scoring
* **De novo mutations** at 0.1% per locus, 3x hotspot for cognitive/immune/metabolic
* **Disease registry** with 20 conditions, penetrance, fitness costs, onset probability
* **Clinical evaluation** per offspring with health scores
* **Full audit trail**: every allele traceable to parent of origin

### License

MIT
