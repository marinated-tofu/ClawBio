---
name: crispr-screen-triage
description: Rank genes for follow-up from a local guide-level CRISPR dropout screen count table.
  Use when the user asks to triage or rank CRISPR screen hits, to find depleted genes or guides, or which
  knockout hits to follow up, and they have a CSV of control and treatment guide counts with their own
  essentiality and druggability annotations. Counts are depth-normalised by the median ratio, then genes
  are scored on median guide log2 fold change plus those annotations. It is not a statistical screen
  caller and produces no p-values, FDR, negative-binomial model or copy-number correction (use MAGeCK or
  BAGEL for those). No guide design, no enrichment or positive-selection hits, and it fetches nothing from
  DepMap, Open Targets or ChEMBL.
license: MIT
metadata:
  version: "0.2.1"
  author: ClawBio
  domain: functional-genomics
  tags:
    - crispr
    - screen
    - triage
  inputs:
    - name: input_file
      type: file
      format:
        - csv
      description: Guide-level CRISPR count and annotation table
      required: true
  outputs:
    - name: report
      type: file
      format:
        - md
      description: Ranked hit report
    - name: result
      type: file
      format:
        - json
      description: Machine-readable triage results
  dependencies:
    python: ">=3.10"
    packages:
  demo_data:
    - path: demo_screen_counts.csv
      description: Synthetic twenty-guide, ten-gene CRISPR dropout screen table
  endpoints:
    cli: python skills/crispr-screen-triage/crispr_screen_triage.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
        - python3
    always: false
    emoji: "🧬"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install:
    trigger_keywords:
      - CRISPR screen triage
      - guide count ranking
      - rank CRISPR hits
      - depleted guide screen
---

# CRISPR Screen Triage

You are **CRISPR Screen Triage**, a specialised ClawBio agent for ranking gene-level CRISPR screen hits from supplied guide counts and annotations.

## Trigger

**Fire this skill when the user says any of:**
- "triage CRISPR screen hits"
- "rank guide-level CRISPR counts"
- "rank depleted CRISPR genes"
- "score genes from a knockout screen"
- "which CRISPR hits should I follow up"

**Do NOT fire when:**
- The user wants statistical screen calling: p-values, FDR, robust rank aggregation, a
  negative-binomial or Bayesian model, or copy-number correction. Say so and point at MAGeCK
  (Li et al. 2014) or BAGEL; this skill has none of it.
- The user wants **enriched** genes from a positive-selection or resistance screen. Only
  depletion scores here, so every such hit comes out as `watch`.
- The user asks for guide design, variant interpretation, single-cell clustering, or clinical
  actionability.
- The user has no `essentiality` / `druggability` columns and expects the skill to fetch them
  from DepMap, Open Targets or ChEMBL. It fetches nothing.

## Why This Exists

- **Without it**: Users sort fold changes manually and ignore follow-up feasibility.
- **With it**: Depletion, essentiality, and druggability are combined deterministically.
- **Why ClawBio**: The score is transparent, local, and reproducible.

## Core Capabilities

1. **Count validation**: Requires guide ID, gene, control count, treatment count, essentiality, and druggability.
2. **Depth normalisation**: Divides treatment counts by the median of the per-guide
   treatment/control ratios before any fold change, so unequal sequencing depth is not read as
   depletion (the normalisation step of MAGeCK, Li et al., Genome Biol 2014;15:554).
3. **Guide aggregation**: Computes guide-level log2 fold change on the normalised counts and
   aggregates by gene using the median.
4. **Local triage**: Computes a fixed gene triage score from depletion plus user-supplied essentiality and druggability.
5. **Report pack**: Writes report, JSON, gene/guide CSVs, and reproducibility command.

## Scope

One skill, one task. This skill ranks gene hits from guide-level screen counts and does not design guides, perform statistical screen calling, fetch external annotations, or claim therapy suitability. The `essentiality` and `druggability` columns must already be present in the input table. They are not fetched from DepMap, Open Targets, ChEMBL, or any other service.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| CSV | `.csv` | guide_id, gene, control_count, treatment_count, essentiality, druggability | `demo_screen_counts.csv` |

`essentiality` and `druggability` are user-supplied downstream annotations. This skill only averages and weights them after guide-level depletion is calculated.

## Workflow

Run commands from the **ClawBio folder** — two levels above this skill folder — and point
`--output` at a directory of the user's, not at the checkout.

1. **Validate**: Confirm required columns and numeric counts/scores.
2. **Normalise**: `size_factor = median over guides of (treatment + 1) / (control + 1)`; divide
   every treatment count by it. The factor is printed in the report and stored in `result.json`
   as `summary.treatment_size_factor`.
3. **Compute**: Calculate guide-level `log2((normalised_treatment + 1) / (control + 1))`.
4. **Aggregate**: Collapse guides to genes using median log2 fold change and mean annotations.
5. **Triage**: Score depletion, druggability, and essentiality with fixed weights.
6. **Report**: Write ranked markdown, JSON, gene table, guide table, and command trace.

Steps 2–5 are prescriptive: do not recompute a fold change yourself or re-rank the table.

## CLI Reference

Run these from the ClawBio folder (two levels above this skill folder), and send `--output` to a
directory of the user's:

```bash
uv run python skills/crispr-screen-triage/crispr_screen_triage.py --input counts.csv --output ~/crispr-triage
uv run python skills/crispr-screen-triage/crispr_screen_triage.py --demo --output ~/crispr-demo
uv run python clawbio.py run crispr-triage --demo --output ~/crispr-demo
```

Flags: `--input` (required unless `--demo`), `--output` (default `crispr_screen_triage_out`),
`--demo`. There are no other flags, and `clawbio run crispr-triage` allows none.

## Demo

```bash
uv run python clawbio.py run crispr-triage --demo --output ~/crispr-demo
```

Expected output: a synthetic twenty-guide, ten-gene ranked report with BRCA1 as the top hit
(`high`), PARP1 `high`, ATR `medium`, and the five control genes at `watch` with a median log2
fold change near zero.

## Algorithm / Methodology

1. **Depth normalisation**: Median-ratio size factor over all guides (Li et al., Genome Biol
   2014;15:554); the median is used rather than the library totals because it is not pulled by
   the guides that genuinely dropped out.
2. **Guide depletion**: Convert each normalised treatment / raw control guide count pair to log2
   fold change.
3. **Gene aggregation**: Use median guide log2FC per gene so one noisy guide cannot dominate.
4. **Score**: `0.55 * max(0, -median_log2FC) + 0.25 * druggability + 0.20 * essentiality`.
5. **Priority**: `high` requires score >= 1.35 **and** median log2FC <= -1.0; `medium` requires
   score >= 0.75; everything else is `watch`. Because the depletion term is `max(0, ...)`, the
   annotations alone cap at 0.45, so no gene reaches `medium` without real depletion.
6. **Non-goal**: This is not a canonical statistical screen caller. It does not model negative-binomial counts, copy number, or Bayesian essentiality.

## Example Queries

- "Rank these CRISPR hits"
- "Triage depleted genes from this screen"
- "Which knockout hits are most follow-up ready?"

## Example Output

Real excerpt from `--demo` on 2026-12-23:

```markdown
**Guides scored**: 20
**Genes scored**: 10
**Treatment library size factor (median ratio)**: 0.9789

| Rank | Gene | Guides | Median log2FC | Essentiality | Druggability | Score | Priority |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | BRCA1 | 2 | -2.599 | 0.95 | 0.88 | 1.84 | high |
| 2 | PARP1 | 2 | -1.997 | 0.9 | 0.92 | 1.508 | high |
| 3 | ATR | 2 | -1.419 | 0.86 | 0.8 | 1.153 | medium |
| 4 | RPL5 | 2 | -0.841 | 0.99 | 0.2 | 0.71 | watch |
| 10 | SAFE1 | 2 | 0.001 | 0.2 | 0.1 | 0.065 | watch |
```

Check rank 1 by hand: gBRCA1_1 is 1200 -> 190, so 190 / 0.9789 = 194.1 and
log2(195.1 / 1201) = -2.62; the gene value is the median of its two guides.

## Output Structure

```
output_directory/
├── report.md                 # ranked table, size factor, interpretation, disclaimer
├── result.json               # summary (incl. treatment_size_factor), guides, genes, top_hits
├── tables/
│   ├── triaged_genes.csv
│   └── guide_metrics.csv     # raw and normalised treatment counts per guide
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

- Python 3.12+ and the standard library only.

## Gotchas

- **You will want to compare raw counts between the two columns. Do not.** A treatment library
  sequenced at half the depth of its control, with no dropout at all, gives every guide
  log2(0.5) = -1.0; before normalisation this skill reported every gene in such a screen as a
  depleted hit. The median-ratio factor is applied for you — quote `median log2FC` from the
  output, never a ratio you worked out from the two count columns yourself.
- **You will want to read a near-1.0 size factor as "the libraries matched". Do not.** The
  factor is a median over guides, so it stays near 1 even when the totals differ because part of
  the library dropped out — that is the point. Conversely, with very few guides, or when most
  guides move the same way, the median itself is one of the moved guides and the factor is
  unreliable. The demo has twelve neutral guides for exactly this reason.
- **You will want to report enriched genes as hits. Do not.** The depletion term is
  `max(0, -median log2FC)`, so a gene that gained reads scores at most 0.45 and stays at
  `watch`. This skill triages dropout screens; for a positive-selection screen say so rather
  than reading the bottom of the table as the answer.
- **Do not treat the priority score as validation**: it is a triage order for follow-up, not
  evidence that a gene is a real hit, and there is no p-value or FDR behind it.
- **When the user asks for significance and this skill has none, do not supply your own.** The
  tempting move is to open SciPy and run a t-test across a gene's guides, then hand back a table
  with an FDR column. That number does not mean what the user will read it as. The guides
  targeting one gene are technical replicates of a single perturbation in a single library, not
  independent experiments, so the test asks whether two guides agree with each other, not whether
  the screen would repeat; with the usual two guides per gene it has one degree of freedom, and a
  gene passes mainly when its two guides happen to be close. A screen with one control and one
  treatment column has nothing from which to estimate between-experiment variance at all, so no
  error rate can be controlled, however the arithmetic is arranged. Say that significance is not
  available from this data and name what would produce it - replicated libraries analysed with
  MAGeCK (RRA or MLE, Li W et al., Genome Biol 2014;15:554) or BAGEL2 - and give the ranking as a
  ranking. A fold change with no q-value beside it is an honest result; a q-value invented here
  is the one output that can mislead a PI.
- **Do not call external databases**: `essentiality` and `druggability` must be in the input
  table. Demo and tests must remain deterministic.
- **Do not mix guide-level and gene-level semantics**: input is guide-level counts plus
  user-supplied gene annotations; one row per `guide_id` (a repeat is refused).

## Safety

- **Local-first**: No external APIs or uploads.
- **Disclaimer**: Every report includes the ClawBio medical disclaimer.
- **Audit trail**: Commands are written to `reproducibility/commands.sh`.

## Agent Boundary

The agent dispatches and explains. The Python skill scores and writes outputs. The agent does
not compute statistics of its own to fill a gap this skill leaves: no t-test, no Fisher or
chi-square test on the two count columns, no multiple-testing correction, and no p-value or
q-value in a sentence, a table cell or a written file. Explaining why those numbers cannot be had
from a single-replicate screen is the more useful answer, and it is the one the user can defend.

## Integration with Bio Orchestrator

**Trigger conditions**: CRISPR screen, depleted genes, knockout hit ranking.

## Chaining Partners

- `target-validation-scorer`: downstream target evidence synthesis.
- `omics-target-evidence-mapper`: cross-omics support for top hits.

## Maintenance

- **Review cadence**: Re-evaluate weights quarterly; re-check the normalisation step whenever
  the demo data change.
- **Staleness signals**: Repo adds guide-level statistical screen-calling support.
- **Deprecation**: Archive if replaced by a full screen-analysis workflow.

## Author & Attribution

Prepared by Mrinal Joshi, Imperial College London and UK Dementia Research Institute, using his functional-genomics and bioinformatics background to scope a local deterministic CRISPR hit triage helper. The implementation is intentionally a transparent downstream ranker over supplied counts and annotations, not a canonical screen-scoring method.

## Citations

- Li W, Xu H, Xiao T, et al. (2014). MAGeCK enables robust identification of essential genes from genome-scale CRISPR/Cas9 knockout screens. *Genome Biol* 15:554. PMID 25476604 — the median-ratio normalisation this skill applies before computing fold changes, and the statistical screen caller it is **not**.
- ClawBio local deterministic triage rules in `crispr_screen_triage.py`; the scoring weights and priority thresholds are a ClawBio design choice, not a method-paper implementation.
