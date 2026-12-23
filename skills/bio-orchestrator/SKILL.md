---
name: bio-orchestrator
description: >-
  Routes a bioinformatics request to the ClawBio skill that can answer it, and says so
  rather than guessing: it reads a file's extension (or a tabular file's header) or matches
  the request's words against a published routing table, names the skill, says whether that
  skill is runnable here or a methodology-only stub, explains the chain when two skills are
  needed, and writes report.md plus result.json. Use when the user asks "what should I run
  on this?", "what kind of file is this?", "which skill handles X", "route this", or gives
  a file or a biological question with no skill named. Not for running the analysis itself
  (it routes, it does not compute), and not when the user already named the skill - invoke
  that skill directly.
license: MIT
metadata:
  version: 0.2.0
  author: ClawBio
  tags:
  - bioinformatics
  - genomics
  - workflows
  - routing
  - reproducibility
  inputs:
  - a natural-language request, or a path to a file to identify
  outputs:
  - report.md
  - result.json
  - analysis_log.md
  trigger_keywords:
  - what should i run
  - what kind of file is this
  - which skill
  - route this
  - orchestrate
  demo_data: SKILL.md's own Example Queries (routed offline by --demo)
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🦖
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: uv
      package: biopython
    - kind: uv
      package: pandas
---

# 🦖 Bio Orchestrator

Takes a request or a file and names the ClawBio skill that should handle it.

## Trigger

Use this skill when:

- the user gives a file and asks what it is or what to do with it;
- the user asks a biological question and names no skill;
- the user asks "which skill handles X", "what should I run", "route this";
- a request plainly needs two skills in sequence and the chain has to be explained.

Do **not** use it when:

- the user already named a skill - invoke that one directly, and skip the hop;
- the user wants the analysis run rather than routed. This skill names a skill and writes
  a routing report; it reads no genomic data and computes no result.

## Why This Exists

ClawBio has over a hundred skills. Without a router, a request lands on whichever skill a
reader happens to remember, and the failure is silent: the wrong skill answers a causal
question with a kinship tool, or a methodology-only stub is invoked as if it could run.
This skill keeps one published routing table, says when nothing matches instead of picking
the nearest thing, and flags a stub before it is invoked.

## Scope

**In scope**: naming a skill for a request or a file; detecting a tabular file's kind from
its header; saying whether the named skill has a runnable executable here; explaining a
two-skill chain; a routing report and `result.json`.

**Out of scope**: running an analysis; reading or interpreting genomic data; choosing
parameters; deciding scientific questions. It also does not route every installed skill -
only the ones in the table below. For anything else, read that skill's own SKILL.md.

## Routing Table

Each row's trigger examples are tested: a test routes every one of them and fails if it
lands outside its row.

| Input Signal | Route To | Trigger Examples |
|-------------|----------|------------------|
| VCF file or variant data | vcf-annotator, equity-scorer | "Annotate variants", "Analyse diversity in my VCF" |
| Aligned FASTA/NEXUS or multi-sample VCF + population-genetics statistic | dnasp | "Compute Tajima's D on this alignment", "Nucleotide diversity per population", "McDonald-Kreitman test with an outgroup" |
| Illumina/DRAGEN export bundle | illumina-bridge | "Import this DRAGEN bundle", "Parse this SampleSheet and VCF export" |
| FASTQ/BAM files | seq-wrangler | "Run QC on my reads", "Align to GRCh38" |
| PDB file or protein query | struct-predictor | "Predict structure of BRCA1", "Compare to AlphaFold" |
| h5ad/10x Matrix Market input | scrna-orchestrator | "Cluster my single-cell data", "Find marker genes" |
| scVI / scANVI / latent integration request | scrna-embedding | "Run scVI on my h5ad", "Batch-correct this dataset", "Build a latent embedding" |
| Bulk RNA-seq counts + metadata | rnaseq-de | "Run DESeq2 on this count matrix", "volcano plot for treated vs control" |
| `integrated.h5ad` / `X_scvi` downstream request | scrna-orchestrator | "Use integrated.h5ad to find markers", "Annotate after scVI" |
| Finished DE / marker result tables | diff-visualizer | "Visualize DE results", "Make a marker heatmap", "Top genes heatmap" |
| Bioconductor package / setup query | bioconductor-bridge | "Which Bioconductor package should I use?", "Set up Bioconductor", "What does AnnotationHub do?" |
| Literature query | lit-synthesizer | "Find papers on X", "Summarise recent work on Y" |
| Ancestry/population CSV | equity-scorer | "Score population diversity", "HEIM equity report" |
| rsID, with a question about reported associations, eQTLs or credible sets | gwas-lookup | "Look up rs3798220", "GWAS lookup for rs429358", "What are the GWAS associations for rs7903146" |
| rsID or `chr_pos_ref_alt` + a PheWAS or phenome scan naming a biobank or ancestry group | snp-phewas | "PheWAS for rs12740374 across UK Biobank and FinnGen", "Does rs12740374 replicate in MVP?", "Every phenotype this variant was tested for, including nulls" |
| Genotype file or VCF + polygenic score | gwas-prs, just-prs-mcp | "Compute a PRS from my 23andMe file", "polygenic risk score" |
| Exposure/outcome instruments, or an Open Targets colocalisation row | mendelian-randomisation | "Run a Mendelian randomisation for this exposure and outcome", "Wald ratio for this coloc row", "colocalisation for an eQTL x GWAS pair" |
| A `(lead variant, exposure study, outcome study)` tuple to see as a figure | locuscompare-region-render | "Render the locuscompare for SORT1 in liver eQTL vs LDL-C", "regional plot of this locus" |
| Methylation array / GEO accession + epigenetic age | methylation-clock | "Compute epigenetic age", "Horvath clock on this GSE", "DNA methylation age" |
| Two personal genomes to compare | genome-compare | "DNA in common", "genome comparison", "IBS segments" |
| A personal genomic profile to summarise | profile-report | "Build my genomic profile", "profile report" |
| A gene-drug pair or CPIC question | clinpgx | "CPIC guideline for this gene-drug pair", "PharmGKB clinical annotation" |
| A flow.bio pipeline or sample | flow-bio | "Run on flow", "flow.bio pipeline" |
| "Make reproducible" | repro-enforcer | "Export as Nextflow", "Create Singularity container" |
| Image file (PNG/JPG/TIFF) | data-extractor | "Extract data from this figure", "Digitize this bar chart" |
| Lab notebook query | labstep | "Show my experiments", "Find protocols", "List reagents" |
| FASTA / DNA sequence + promoter question | gi-promoter | "Predict promoters in this sequence", "Find TSS", "Is this a promoter?" |
| FASTA / gene body + splice question | gi-splice | "Predict splice sites", "Find splice donors / acceptors", "Score cryptic splice sites" |
| FASTA / DNA sequence + enhancer question | gi-enhancer | "Predict enhancer activity", "Score this for cis-regulatory function", "DeepSTARR / STARR-seq prediction" |
| FASTA / DNA sequence + chromatin question | gi-chromatin | "Predict chromatin state", "Histone marks / DNase / TF binding from sequence", "DeepSEA prediction" |
| FASTA / TSS-centred locus (≥9,198 bp) + expression question | gi-expression | "Predict expression for this gene / sequence", "Sequence-to-TPM", "Cell-type expression prediction" |
| FASTA / genomic region + gene annotation question | gi-annotation | "Annotate this DNA", "Predict transcripts / gene structure from sequence", "De novo gene prediction" |

Skills not in this table are not routed. That is not a judgement on them: read their own
SKILL.md and invoke them directly.

## Decision Process

1. **Identify the input**: a path that exists is routed by extension, and a `.csv`/`.tsv`
   by its header. Anything else is routed as a query.
2. **Match**: keywords are matched at word starts, longest match wins. A keyword only
   matches at a word boundary, so "nextflow pipeline" is not read as a `flow-bio` request
   and "workflow" is not read as "flow".
3. **Report a no-match as a no-match**: when nothing matches, the orchestrator lists the
   available skills and exits 1. It does not fall back to the nearest skill, and it does
   not send the query to an external model unless `--provider flock` is given explicitly.
4. **Flag a stub**: a skill whose folder has no Python, or whose required binary is not on
   PATH, is reported as a stub. An agent may still apply its SKILL.md methodology by hand,
   but nothing will run.
5. **Explain a chain** rather than hiding it:
   - `scrna-embedding` → `scrna-orchestrator --use-rep X_scvi` for a two-step latent
     workflow;
   - `mendelian-randomisation` for the causal estimate, then
     `locuscompare-region-render` for the regional figure. They are separate runs with
     separate configs: `locuscompare-region-render` takes `--input <config>` only, and
     there is no flag that imports an MR result into the figure.
6. **Audit log**: every routing decision is appended to `analysis_log.md`.

## Input Formats

- A natural-language request (`--input "Look up rs3798220"`).
- A path to a file (`--input sample.vcf`), routed by extension or header.
- A patient profile JSON (`--profile profile.json`) for profile-aware dispatch.

## CLI Reference

Run from the **ClawBio folder** (two levels above this skill's folder). When this skill is
installed as a plugin the agent's working folder is not the repo, so `cd` there first and
point `--output` at a folder in the **user's** working directory.

```bash
python skills/bio-orchestrator/orchestrator.py --input "Look up rs3798220" --output ~/work/route/
python skills/bio-orchestrator/orchestrator.py --input sample.vcf --output ~/work/route/
python skills/bio-orchestrator/orchestrator.py --demo --output /tmp/bo_demo
python skills/bio-orchestrator/orchestrator.py --list-skills
```

| Flag | Default | Meaning |
|------|---------|---------|
| `--input`, `-i` | - | A request, or a path to a file to identify. |
| `--demo` | off | Route this file's Example Queries offline and write the outputs. |
| `--output`, `-o` | `.` | Output directory for `report.md`, `result.json`, `analysis_log.md`. |
| `--skill`, `-s` | - | Force a skill, bypassing detection. A name containing `/`, `\` or `..` is refused (SEC INT-002). |
| `--skills` | - | Comma-separated list to run in multi-skill mode. |
| `--multi` | off | Route to every matching skill, not just the best one. |
| `--profile`, `-p` | - | Patient profile JSON for profile-aware dispatch. |
| `--list-skills` | off | List every installed skill (not just the routed ones). |
| `--provider` | `keyword` | `keyword` (local, rule-based) or `flock` (an external LLM API; opt-in only). |

Exit codes: `0` routed, `1` no skill matched or the forced skill does not exist.

## Demo

```bash
python skills/bio-orchestrator/orchestrator.py --demo --output /tmp/bo_demo
```

Routes the ten Example Queries below with no network and writes `report.md`,
`result.json` and `analysis_log.md`. Measured 2026-12-23: all ten route, to
`equity-scorer`, `seq-wrangler`, `lit-synthesizer`, `bioconductor-bridge`,
`struct-predictor`, `repro-enforcer`, `gwas-lookup`, `snp-phewas`, `dnasp` and
`gi-promoter`.

## Example Queries

- "Analyse the diversity in my 1000 Genomes VCF"
- "Run full QC on these FASTQ files and align to hg38"
- "Find recent papers on CRISPR base editing in sickle cell disease"
- "Which Bioconductor package should I use for bulk RNA-seq?"
- "Predict the structure of this protein sequence: MKWVTFISLLFLFSSAYS..."
- "Make my analysis reproducible as a Nextflow pipeline"
- "Look up rs3798220"
- "PheWAS for rs12740374 across UK Biobank and FinnGen"
- "Compute Tajima's D on this alignment"
- "Predict promoters in this sequence"

## Example Output

```
$ python skills/bio-orchestrator/orchestrator.py --input "Look up rs3798220" --output /tmp/route
{
  "input": "Look up rs3798220",
  "detected_skill": "gwas-lookup",
  "detection_method": "keyword",
  "skill_dir": ".../skills/gwas-lookup",
  "is_stub": false,
  "available_skills": [...]
}
```

`report.md` follows the Report Template below; `result.json` carries `status`, `ok` and a
`summary` with `detected_skill` and `method`.

## How to Interpret the Result

- **`detected_skill: null` means no match, not "no suitable skill".** The table covers
  part of the library. Read `--list-skills` and the skill folders before concluding
  nothing fits.
- **`is_stub: true` means nothing will run.** The skill's SKILL.md still carries a usable
  methodology, but there is no executable, or a required binary is missing from PATH.
- **`detection_method` says how much to trust the route.** `file-extension` and
  `user-specified` are definite; `keyword` is a word match, not an understanding of the
  question; `flock-llm` is an external model's guess and is only used when asked for.
- **A route is not a plan.** The named skill's own SKILL.md decides the inputs, flags and
  caveats. Read it before running.

## File Type Detection

```python
EXTENSION_MAP = {
    ".vcf": "equity-scorer",
    ".vcf.gz": "equity-scorer",
    "directory with SampleSheet + VCF": "illumina-bridge",
    ".fastq": "seq-wrangler",
    ".fastq.gz": "seq-wrangler",
    ".fq": "seq-wrangler",
    ".fq.gz": "seq-wrangler",
    ".bam": "seq-wrangler",
    ".cram": "seq-wrangler",
    ".pdb": "struct-predictor",
    ".cif": "struct-predictor",
    ".h5ad": "scrna-orchestrator",
    ".mtx": "scrna-orchestrator",
    ".mtx.gz": "scrna-orchestrator",
    ".csv": "equity-scorer",  # default for tabular; inspect headers
    ".tsv": "equity-scorer",
    ".png": "data-extractor",
    ".jpg": "data-extractor",
    ".jpeg": "data-extractor",
    ".tif": "data-extractor",
    ".tiff": "data-extractor",
    ".pkl": "methylation-clock",
    ".pickle": "methylation-clock",
}
```

A Seurat `.rds` is **not** routed: `scrna-orchestrator` does not read one and asks for it
to be converted to `.h5ad` in R first.

Header-aware tabular routing:
- `gene + log2FoldChange + padj/pvalue` → `diff-visualizer`
- `names + scores` with optional `cluster` → `diff-visualizer`
- `sample_id` plus design columns like `condition` / `batch` → `rnaseq-de`
- Gene rows plus multiple numeric sample columns → `rnaseq-de`

NEXUS files (`.nex`, `.nexus`, `.nxs`) that contain a DATA or CHARACTERS block route to
`dnasp`; tree-only NEXUS files are not routed.

Population-genetics terms route to `dnasp` when no other explicit intent is named, so
"Tajima's D on this alignment" is not captured by "alignment" → `seq-wrangler`, while
"find papers about Tajima's D" still reaches `lit-synthesizer`: `tajima`,
`nucleotide diversity`, `haplotype diversity`, `watterson`, `segregating sites`,
`neutrality test`, `fu and li`, `fu's fs`, `fay and wu`, `hka test`,
`mcdonald-kreitman`, `ka/ks`, `dn/ds`, `effective number of codons`,
`codon usage bias`, `rscu`, `mismatch distribution`, `raggedness`,
`indel polymorphism`, `four-gamete`, `site frequency spectrum`, `dnasp`,
`dna polymorphism`.

## Report Template

```markdown
# Analysis Report: [Title]

**Date**: [ISO date]
**Skill(s) used**: [list]
**Routing method**: [file-extension | keyword | user-specified | flock-llm]

## Methods
[Router version and how the match was made]

## Results
[One row per request: the request, the skill, the method, whether it is runnable]

## Reproducibility
[The command that reproduces this routing]

## Disclaimer
[The ClawBio disclaimer]
```

## Output Structure

```
output_directory/
├── report.md            # The routing report, in the template above
├── result.json          # status, ok, summary{detected_skill, method}, data{...}
└── analysis_log.md      # Appended audit line per routing decision
```

## Gotchas

1. **A keyword match is not comprehension.** "Compare to AlphaFold" routes to
   `struct-predictor` because of "alphafold"; "compare these two expression matrices"
   routes to `genome-compare` because of "compare". Read the route before acting on it.
2. **Longest match wins, and that is a tie-breaker, not a ranking.** Two unrelated
   keywords in one request give the longer one the request outright. For a request that
   genuinely needs two skills, use `--multi` and read all of them.
3. **`--provider flock` sends the query text to an external API.** It is off by default
   and must stay off for anything derived from a user's data.
4. **A stub route looks like a success.** Check `is_stub` before telling the user the
   analysis will run.
5. **The table is not the library.** Over a hundred skills are installed and about thirty
   are routed. `--list-skills` shows them all.
6. **Nothing here reads data.** The orchestrator does not open a VCF or an h5ad; it looks
   at the name and, for `.csv`/`.tsv`, the header line.
7. **A no-match exits 1.** That is a reportable outcome, not a crash: say that nothing
   matched rather than naming a skill anyway.

## Dependencies

Python 3.10+ and the standard library plus `clawbio.common`. `biopython` and `pandas` are
declared for the skills it routes to, not for routing itself.

## Safety

- **Never upload genomic data** to external services without explicit user confirmation.
  `--provider flock` sends only the query text, and only when asked for.
- **Metadata-only cloud access**: platform metadata lookups are acceptable only when
  genomic payloads stay local.
- **Always verify file paths** before reading or writing. Refuse to operate on paths
  outside the working directory unless the user explicitly allows it.
- **Log everything**: every routing decision is appended to `analysis_log.md`.
- **Human checkpoint**: ask before overwriting an output directory or deleting
  intermediates.
- Every report ends with the ClawBio disclaimer: research and educational tool, not a
  medical device, no clinical diagnoses.

## When to Refuse or Warn

- **Refuse** to name a skill when nothing matches. Report the no-match and list what is
  installed; a confident wrong route costs more than an honest "I don't know".
- **Refuse** to present a routing decision as an analysis result. No p-value, no score and
  no biological conclusion comes out of this skill.
- **Warn** when the route is a stub, when `--multi` returns several skills, and when the
  request plainly needs a chain.

## Agent Boundary

The agent reads the routing decision and invokes the named skill. It must NOT:

- invent a route for a request the table does not cover, or name a skill that is not
  installed;
- describe a skill's capabilities, flags or outputs from memory - read that skill's
  SKILL.md;
- present the routing report as the analysis;
- run `--provider flock` on anything derived from a user's data without being asked to.

## Maintenance

- The routing table, `KEYWORD_MAP` and `EXTENSION_MAP` are kept in step by
  `tests/test_bio_orchestrator_known_answers.py`: it routes every trigger example in the
  table, requires every route to name an installed skill, and fails when a reachable skill
  is missing from the table. Add a skill to both at once.
- A new keyword must be distinctive. A short, generic one ("flow", "compare") wins
  requests it has no business winning; word-boundary matching limits the damage but does
  not remove it.

## Citations

- Routing targets and their methods are documented in each skill's own SKILL.md; this
  skill cites none of its own, because it computes nothing.
