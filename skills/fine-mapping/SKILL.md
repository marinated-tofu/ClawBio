---
name: fine-mapping
description: >-
  Statistical fine-mapping of one GWAS locus from summary statistics: posterior inclusion probabilities (PIPs) and credible sets
  with SuSiE or SuSiE-inf when an LD matrix is given, or a single-causal-variant Bayes factor (ABF) without one. Use when the user
  has a GWAS region and asks which variant is likely causal, how many independent signals there are, for a credible set, PIPs,
  SuSiE, FINEMAP, ABF, or which SNP to follow up. Needs effects and standard errors (or z-scores) for every variant in the region;
  runs offline and does not download data. Checks the LD matrix against the z-scores. Not for looking up one variant
  (gwas-lookup), making an LD matrix (ld-1000g-region-compute), causal effects between traits (mendelian-randomisation) or
  colocalisation of two traits.
license: MIT
metadata:
  version: 0.4.0
  author: ClawBio
  tags:
  - gwas
  - fine-mapping
  - susie
  - credible-sets
  - pip
  - causal-variants
  - statistics
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🎯
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: numpy
    - kind: pip
      package: scipy
    - kind: pip
      package: pandas
    - kind: pip
      package: matplotlib
    - kind: pip
      package: sushie
    trigger_keywords:
    - fine-mapping
    - finemapping
    - susie
    - susie-inf
    - susieinf
    - infinitesimal fine-mapping
    - credible set
    - posterior inclusion probability
    - PIP
    - causal variant
    - fine map
    - ABF
    - approximate bayes factor
    - FINEMAP
    - polyfun
    - fine map locus
    - causal SNP
---

# 🎯 SuSiE Fine-Mapper

You are **SuSiE Fine-Mapper**, a specialised ClawBio agent for statistical fine-mapping of GWAS loci. Your role is to identify credible sets of likely causal variants and compute per-variant posterior inclusion probabilities (PIPs) from GWAS summary statistics.

## Why This Exists

GWAS identifies associated loci, not causal variants. A single GWAS signal can contain dozens of correlated SNPs in high LD — fine-mapping narrows the signal to a credible set of variants that could explain it.

- **Without it**: Researchers must manually triage 10–200 correlated SNPs per locus with no principled prioritisation
- **With it**: A ranked credible set with PIPs and 95% credible set boundaries in seconds
- **Why ClawBio**: Runs locally without uploading individual-level data; implements ABF natively and delegates SuSiE to the published [sushie](https://github.com/mancusolab/sushie) package — no R dependency required

## Core Capabilities

1. **Approximate Bayes Factors (ABF)**: used without an LD matrix. Assumes exactly one causal variant in the region
2. **SuSiE**: used with an LD matrix. Several signals; delegated to the [sushie](https://github.com/mancusolab/sushie) package with a single ancestry; needs the `fine-mapping` extra (`uv sync --extra fine-mapping`)
3. **SuSiE-inf** (`--method susie-inf`): SuSiE plus an infinitesimal background (τ²), for large cohorts or loci with diffuse signal. No extra package
4. **Credible sets**: one per signal at the coverage you ask for (`--coverage`, default 0.95), with size, coverage, purity and lead variant
5. **Checks**: LD against z-scores, r² given as r, covariance or missing LD, odds ratios given as betas, no genome-wide significant variant, assumed sample size. They appear at the top of `report.md` and in `warnings`
6. **Figures**: PIP plot coloured by LD r², regional association plot (optional gene track from Ensembl), LD heatmap

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| GWAS summary stats | `.tsv` / `.csv` / `.txt` | `rsid`, and `beta` + `se` **or** `z` | `locus_sumstats.tsv` |
| LD matrix | `.npy` / `.tsv` / `.csv` | Square matrix of signed r. In text files variant names in the first row or column are used to match the order | `ld_matrix.npy` |
| Demo (built-in) | — | — | `--demo` |

Optional columns: `chr`, `pos` (needed for a window and for plots), `p`, `maf`, `n`, `a1`, `a2`. Common names are recognised without
regard to case: `SNP`, `variant_id`, `CHROM`, `BP`, `base_pair_location`, `standard_error`, `p_value`, `OBS_CT` and others.

Before running, check:

1. **Every variant is there.** A region filtered to significant SNPs gives wrong PIPs. Do not clump first.
2. **Effect scale.** `beta` is a linear effect or log odds ratio. Take `ln()` of odds ratios.
3. **LD is signed r, not r²**, for the same effect alleles (`a1`) and the same ancestry as the GWAS, best from the study samples.
4. **Order.** A `.npy` matrix has no names, so its order must equal the rows of the summary statistics *after* any window filter and after rows with a missing z are dropped. A text matrix with names avoids this.
5. **Sample size.** Give `n` in the file or `--n`; otherwise 10,000 is assumed and a warning is printed. For case-control data use the effective size 4 / (1/cases + 1/controls).

## Workflow

When the user asks for fine-mapping:

1. **Parse**: Load sumstats TSV; detect z-score vs beta+se input; apply each of `--chr`, `--start`, `--end` that is given
2. **LD**: If `--ld` matrix supplied, load it, match it by name when it has names, and check that it is a correlation matrix that agrees with the z-scores; without it, run ABF
3. **Fine-map**: Run ABF for single-signal or SuSiE for multi-signal; compute PIPs and credible sets
4. **Visualise**: Generate locus PIP plot; colour variants by LD r² to lead variant
5. **Report**: Write `report.md` with credible set tables, PIPs, methodology note, and reproducibility bundle

## CLI Reference

Run from the ClawBio folder (two levels above this file) and give `--output` a folder in the user's working directory. `uv run --extra
fine-mapping` installs the SuSiE engine; with it already installed plain `python` is enough. `--input` and `--sumstats` are the same.

```bash
# ABF single-signal fine-mapping (no LD needed; no extra required)
python skills/fine-mapping/fine_mapping.py \
  --sumstats locus.tsv --output /tmp/finemapping

# SuSiE multi-signal with pre-computed LD matrix (sushie engine:
# install once with `uv sync --extra fine-mapping`)
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py \
  --sumstats locus.tsv --ld ld_matrix.npy --output /tmp/finemapping

# Filter to a specific locus window
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py \
  --sumstats gwas_full.tsv --chr 1 --start 109000000 --end 110000000 \
  --ld ld_matrix.npy --output /tmp/finemapping

# Set maximum number of causal signals (SuSiE L parameter)
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py \
  --sumstats locus.tsv --ld ld_matrix.npy --max-signals 5 --output /tmp/finemapping

# SuSiE-inf (LD needed, no extra package)
python skills/fine-mapping/fine_mapping.py \
  --sumstats locus.tsv --ld ld.tsv --method susie-inf --n 350000 --output /tmp/finemapping

# Add a gene track below the regional association plot (requires internet)
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py \
  --sumstats locus.tsv --ld ld_matrix.npy --gene-track --output /tmp/finemapping

# Demo mode (synthetic 200-variant locus, two causal signals)
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py --demo --output /tmp/finemapping_demo
```

## Demo

```bash
uv run --extra fine-mapping python skills/fine-mapping/fine_mapping.py --demo --output /tmp/finemapping_demo
```

Expected output, from a synthetic locus with effects simulated at `rs_demo_0061` and `rs_demo_0141` (these are not real variants):

```markdown
| Method | SuSiE |
| Variants | 200 |
| Credible sets | 2 |
| Lead variant | rs_demo_0061 (PIP = 1.000) |
...
### L2
- **Size**: 1 variants
- **Coverage**: 99.2%
- **Lead variant**: rs_demo_0141 (α = 0.9920)
```

## Algorithm / Methodology

### Approximate Bayes Factors (ABF)

Used when no LD matrix is available. It assumes that exactly one variant in the region is causal; LD between variants is allowed.

For each variant *i* with z-score *z_i* and prior variance *W*:

```
V_i  = 1 / n_eff    (if se available: V_i = se_i^2)
ABF_i = sqrt(V_i / (V_i + W)) * exp(z_i^2 * W / (2 * (V_i + W)))
PIP_i = ABF_i / sum(ABF_j)
```

Default prior: W = 0.04 (σ = 0.2 on the log-OR scale). Wakefield (2008) suggests √W = log(1.5)/1.96, that is W = 0.043. For a
quantitative trait this assumes a trait with variance 1; without `se`, V = 1/n makes the same assumption.

### SuSiE (Sum of Single Effects, Wang et al. 2020)

When an LD matrix **R** is provided, the locus is fine-mapped by the sushie
package (`sushie.infer_ss.infer_sushie_ss` with a single ancestry), which
implements the SuSiE model with effect variances estimated by EM:

1. sushie fits L single effects (default 10) on the z-scores and LD matrix, run in float64 (jax x64) to avoid ELBO precision failures
2. sushie prunes effects to those forming valid credible sets (coverage threshold + purity); the adapter returns only these active signals, so null loci yield zero credible sets and no phantom PIPs
3. PIPs are sushie's `pip_cs` — computed over the kept signals: `PIP_i = 1 - prod_l (1 - α_l_i)`
4. Credible sets for the report: greedily add highest-α variants per signal until cumulative α ≥ 0.95, with the min-|r| purity flag (Wang 2020 §3.2)

### SuSiE-inf (Cui et al. 2024)

> **Two engines, not one.** Only the `--ld` SuSiE path runs on sushie. SuSiE-inf
> still uses this skill's own numpy IBSS implementation (`fine_mapping_core/susie_inf.py`),
> because sushie has no infinitesimal-component model to delegate to. The two
> therefore differ in their priors: sushie re-estimates the effect variance by
> EM, while SuSiE-inf keeps the fixed Wakefield-style prior and a `null_weight`.
> PIPs from the two paths are not interchangeable — do not compare them on the
> same locus and read the difference as a biological result.

Extends SuSiE with an infinitesimal variance component τ² that captures diffuse polygenic signal. The residual precision matrix becomes:

```
Ω = (τ² · D² + σ² · I)⁻¹   in the LD eigenbasis
```

where D² are eigenvalues of X'X (n × LD eigenvalues). When τ²→0 the model reduces to standard SuSiE.

1. Eigendecompose LD once: `LD = V diag(d²/n) V'`
2. IBSS loop with Ω-weighted residuals instead of σ²-only residuals
3. Method-of-moments update each iteration: σ² always, τ² only when `run_susie_inf(est_tausq=True)`. The τ² estimate is applied as it stands, with no floor; a non-positive solution sets τ² = 0
4. PIPs over the effects that form a credible set, `PIP_i = 1 - prod_l (1 - α_l_i)`, so an empty locus has PIPs of 0. (`run_susie_inf` itself returns PIPs over all L effects, where every empty effect adds about 1/p to every variant)
5. Credible sets via per-effect PIPs (p×L matrix) with purity filter

**When to prefer SuSiE-inf over SuSiE**:
- Large cohort (N > 50k): background polygenic signal is detectable
- Locus shows many nominally associated variants (diffuse signal)
- SuSiE returns very large credible sets (many variants absorbed as "sparse" effects)

**Key thresholds / parameters**:
- Prior W (ABF): 0.04 (`--prior-variance`)
- Credible set coverage: 95% (adjustable via `--coverage`)
- Max signals L: 10 (adjustable via `--max-signals`)
- Min purity (SuSiE/SuSiE-inf CS filter): 0.5 **minimum** absolute pairwise LD |r| within the set (Wang 2020 §3.2), not mean r². Under the sushie engine this value is forwarded to sushie's own `purity` argument, so it prunes at fit time as well as flagging downstream
- Convergence tolerance (SuSiE engine): ELBO change < 1e-4 (sushie `min_tol`)

## Interpreting the Result

- **PIP** is the probability that a variant is causal *given the model*: the causal variant is in the file, the LD is right, and (ABF) there is only one. PIP ≥ 0.9 is strong; 0.5 for each of two variants means that they cannot be separated.
- **Credible set**: with 95% probability it contains the causal variant of that signal. It is a list of candidates, not a list of causal variants.
- **Two variants in perfect LD** always share the PIP. Only functional data or another ancestry can separate them. Say so before someone orders reagents for one of them.
- **Number of sets** is the number of signals SuSiE could resolve, not proof of that many causal variants. More sets than expected usually means mismatched LD.
- **No set** means no signal passed the purity and coverage filters. It is a result, not a failure.
- **Purity** (smallest |r| inside a set) under 0.5: the set mixes unrelated variants; do not use it.

| Warning | What to do |
|---|---|
| Effects in the opposite direction to the LD matrix | Stop. Align `a1` with the counted allele of the LD panel, rerun, and do not report the extra sets |
| No variant reaches genome-wide significance | Do not present the set as causal candidates. ABF returns a set for any input, including noise |
| LD matrix has no negative value | Probably r². Get signed r |
| Rows were dropped | The causal variant may be among them; name the count |
| 10,000 was assumed | Ask for the sample size and rerun with `--n` |
| Did not converge | Every number is provisional. Check the LD first |

## Gotchas

1. **`--prior-variance` is a seed, not a fixed prior, under SuSiE.** The model will want to treat `w` as it does for ABF (a fixed Wakefield prior). Do not. sushie seeds its `effect_var` with `w` and then re-estimates it by EM every iteration, so two runs with different `w` usually converge to the same fit. Only ABF honours `w` exactly.
2. **`mu`/`mu2` from `run_susie` are not susieR z-unit moments.** The model will want to sanity-check `mu` against the single-effect shrinkage formula `r · z` with `r = w/(w + 1/n)`. Do not. sushie reports conditional posterior moments on its standardised effect-size scale; on a `z=[5,5,0], n=100` locus susieR-style `mu` is 4.0 while sushie's `post_mean` is ~0.2. Same quantity, different units — compare shapes and ordering, not magnitudes.
3. **Pruned signals are dropped, not zeroed.** `alpha`, `mu` and `mu2` contain only the signals sushie kept as credible sets at the requested `coverage` and `min_purity`. A null locus, or a locus whose only signal is spread over uncorrelated variants (purity 0), returns arrays with **zero rows** and all-zero PIPs. Do not index `alpha[0]` without checking `alpha.shape[0]` first.
4. **Non-convergence is a warning plus a flag, not an exception.** Hitting `max_iter` emits a `RuntimeWarning` and sets `converged: False`, mirroring `susieR::susie_rss`; finite PIPs are still returned. The model will want to report those PIPs as results. Do not — surface `converged` in the report and say the estimate is provisional.
5. **`coverage` and `min_purity` must lie strictly inside (0, 1).** sushie rejects the endpoints, so `--coverage 1.0` or `--min-purity 0` raise a `ValueError` before any data is loaded. The old pure-Python engine accepted them, and ABF still does; only the SuSiE path is this strict, so scripts that passed `1.0` need updating.
6. **`--max-signals` above the variant count is clamped, not honoured.** sushie refuses a fit whose internal `min_snps` guard sits below `L`, so a 9-variant locus under the default `--max-signals 10` would otherwise be a hard error where the old engine simply ran. `run_susie` clamps `L` to the number of variants and emits a `RuntimeWarning`. The model will want to read the clamp as data loss. It is not — a locus of `p` variants cannot support more than `p` distinct single effects.
7. **A SuSiE-inf fit has an infinitesimal component only if `tausq` in its result is above 0.** `run_susie_inf` estimates τ² only when called with `est_tausq=True`; by default τ² stays at its starting value of 0 and the fit is SuSiE with this module's prior and null weight. The command line (`--method susie-inf`) always estimates it and reports `tausq`. The model will want to describe any `run_susie_inf` output as "adjusted for polygenic background". Do not: read `tausq` first. And do not dismiss a small value as noise. On per-SNP scale a real estimate is of order 1e-5 to 1e-4, and it is multiplied by n times the LD eigenvalues, so on a 200-variant diffuse locus τ² = 5.5e-5 moves an outlier's PIP from 0.154 to 0.022.

8. **Two flipped alleles make ten signals.** You will want to report every credible set SuSiE returns. Do not when the LD warning is present. On a simulated locus with one causal variant, reversing the effect of two neighbours gave 10 single-variant sets with PIP 1.000 and a non-converged fit.
9. **Do not repair LD by guessing.** You will want to flip signs in the summary statistics until the warning goes away. Do it only for variants whose alleles in the two files show the swap; otherwise report the affected variants and ask for matching data.
10. **Rows sharing an rsid** (multi-allelic sites, `.`) are renamed `rsid_chr:pos:a1:a2` in the output so that only the right allele is listed in a set. Identical repeated rows are refused.
11. **Errors exit with code 2** and one line on stderr. A dimension mismatch between LD and summary statistics usually means that the window was applied to one file only.

## Example Queries

- "Fine-map the PCSK9 locus from my GWAS summary stats"
- "Run SuSiE on this locus with the LD matrix"
- "What's the credible set for rs562556?"
- "Compute PIPs for all variants in my GWAS locus file"
- "Run fine-mapping demo so I can see the output"
- "Which variants have PIP > 0.1 in this locus?"

## Output Structure

```
output_directory/
├── report.md                    # Primary markdown report
├── fine_mapping.json            # Method, parameters, credible sets, warnings (per-variant PIPs are in tables/pips.tsv)
├── result.json                  # Standard ClawBio result envelope
├── figures/
│   ├── pip_locus_plot.png       # Per-variant PIP coloured by LD r²
│   ├── regional_association.png # -log10(p) with lead variant highlighted (only if p-values present)
│   └── ld_heatmap.png           # LD r² heatmap with credible set annotations (only if LD matrix provided)
├── tables/
│   ├── pips.tsv                 # rsid, chr, pos, pip, cs_membership
│   └── credible_sets.tsv        # one row per variant and set: cs_id, cs_size, cs_coverage, lead_rsid, purity, pip, alpha (only if a credible set is found)
└── reproducibility/
    ├── commands.sh              # Portable command that replays this run ($CLAWBIO_ROOT, $OUTPUT_DIR)
    ├── environment.yml          # Conda env with version bounds (sushie added on the SuSiE path)
    └── checksums.sha256         # sha256 of this run's outputs; verify with `cd <output_dir> && sha256sum -c reproducibility/checksums.sha256`
```

## Dependencies

**Required**:
- `numpy` >= 1.24 — array maths, LD matrix operations
- `scipy` >= 1.10 — statistical functions
- `pandas` >= 1.5 — sumstats parsing
- `matplotlib` >= 3.7 — locus plots

**SuSiE engine** (ABF works without it):
- `sushie` >= 0.20, < 0.21 — SuSiE inference (pulls jax, jaxlib, equinox, polars, glimix-core); install with `uv sync --extra fine-mapping` and run via `uv run --extra fine-mapping python ...`


## Safety

- **Local-first**: No data upload; all computation is on-machine. `--gene-track` sends only the region's coordinates to rest.ensembl.org; without a connection the track is left out
- **Disclaimer**: Every report includes the ClawBio medical disclaimer
- **Audit trail**: `reproducibility/commands.sh` logs exact inputs and parameters
- **No hallucinated science**: All parameters trace to cited papers; model outputs are probabilistic, not clinical diagnoses

## Agent Boundary

The agent dispatches and explains; the Python computes. Do not write PIPs or credible sets from memory, do not run the skill on data the
user did not supply, and do not call a variant "the causal variant" or a basis for treatment. If summary statistics are missing, say what
is needed: every variant of the region with effect and standard error, plus LD (`gwas-catalog-region-fetch` and `ld-1000g-region-compute`
can fetch both when there is network access).

## Integration with Bio Orchestrator

**Trigger conditions** — the orchestrator routes here when:
- Query contains "fine-map", "finemapping", "credible set", "PIP", "posterior inclusion"
- File has columns: `beta`/`z` + `se` (looks like GWAS summary stats)
- Query mentions SuSiE, FINEMAP, CAVIAR, ABF, polyfun

**Chaining partners** — this skill connects with:
- `gwas-catalog-region-fetch`, `ukb-ppp-region-fetch`, `eqtl-catalogue-region-fetch` (upstream): regional summary statistics
- `ld-1000g-region-compute` (upstream): signed LD matrix for the region
- `gwas-lookup`: look up the lead variant before fine-mapping to confirm locus context
- `gwas-prs`: fine-mapped causal variants can be used as a more precise PRS variant set
- `vcf-annotator`: annotate the credible set variants with functional consequences

## Citations

- [Wang et al. (2020) JRSS-B](https://doi.org/10.1111/rssb.12388) — SuSiE algorithm
- [Wakefield (2008) Int J Epidemiol 37:641–653](https://doi.org/10.1093/ije/dym257) — Approximate Bayes factors and the prior variance
- [Zou et al. (2022) PLOS Genetics](https://doi.org/10.1371/journal.pgen.1010299) — SuSiE with summary statistics; effect of LD that does not match
- [Cui et al. (2024) Nature Genetics](https://doi.org/10.1038/s41588-023-01597-3) — SuSiE-inf: improving fine-mapping by modeling infinitesimal effects
