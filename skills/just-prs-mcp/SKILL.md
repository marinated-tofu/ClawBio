---
name: just-prs-mcp
description: >-
  Score one person's finished VCF against published PGS Catalog models and compare those models: which
  percentiles can be used, the spread between them, how much of each model was matched, and absolute risk
  where the evidence allows it. Use it for "polygenic score from my VCF", "score my genome with PGS000014",
  "do the diabetes scores agree?", ancestry-matched percentiles from a VCF, or a saved just-prs-mcp report.
  Live runs need the internet; the genome stays on the machine. Not for 23andMe or AncestryDNA text files
  (gwas-prs), FASTQ or offline scoring with a bundled panel (wgs-prs), deciding whether a finished score fits
  someone's ancestry coordinates (prs-abstain), or looking up one variant (gwas-lookup).
license: MIT
metadata:
  version: "0.2.0"
  author: Anton Kulaga
  domain: genomics
  tags:
    - polygenic-risk-score
    - personal-genomics
    - model-quality
  inputs:
    - name: input_vcf
      type: file
      format:
        - vcf
        - vcf.gz
        - vcf.bgz
      description: Local single-sample VCF containing genotypes
      required: true
    - name: saved_report
      type: file
      format:
        - json
      description: Trait report saved earlier by just-prs-mcp; replaces the VCF and needs no network
      required: false
  outputs:
    - name: report
      type: file
      format:
        - md
      description: Evidence-aware PRS interpretation report
    - name: result
      type: file
      format:
        - json
      description: Machine-readable model results and uncertainty signals
    - name: scores
      type: file
      format:
        - csv
      description: Per-model scores and interpretation fields
  dependencies:
    python: ">=3.12"
    packages:
      - fastmcp>=4.1.5,<5
      - typer>=0.27.3,<1
  demo_data:
    - path: examples/demo_patient.vcf
      description: Synthetic three-variant GRCh38 VCF used with a cached response
  endpoints:
    cli: uv run --extra just-prs python skills/just-prs-mcp/just_prs_mcp_bridge.py --input {input_file} --trait {trait} --output {output_dir}
  openclaw:
    requires:
      bins:
        - uvx
    always: false
    emoji: "🧬"
    homepage: https://github.com/dna-seq/just-prs-mcp
    os:
      - darwin
      - linux
    install:
      - kind: uv
        command: uv sync --extra just-prs
    trigger_keywords:
      - compute PRS from VCF
      - WGS polygenic risk score
      - evidence-aware PRS from VCF
      - just-prs
---

# just-prs MCP bridge

You are **just-prs MCP bridge**, a specialised ClawBio agent for evidence-aware
polygenic scoring of local VCF and WGS genotypes.

## Trigger

**Fire this skill when the user says any of:**
- "compute PRS from my VCF"
- "score this WGS genome for type 2 diabetes"
- "run an evidence-aware PRS report from this VCF"
- "use just-prs on my genome"
- "compare the PRS models for this trait"

**Do NOT fire when:**

| The user has | Use |
|---|---|
| A 23andMe or AncestryDNA text file | `gwas-prs` |
| FASTQ, a genome VCF that needs quality control first, or no internet | `wgs-prs` |
| A finished `prs_results.json` plus ancestry coordinates | `prs-abstain` |
| One evidence JSON for the release rules | `prs-applicability-gate` |
| A question about one variant | `gwas-lookup` |
| A VCF and no question about polygenic scores | Ask what they want to know |

## Why This Exists

- **Without it**: VCF users must manually identify PGS models, normalize data,
  run scores, inspect coverage, obtain ancestry-matched percentiles, and compare models.
- **With it**: A pinned local MCP workflow returns a curated trait-level shortlist,
  model coverage, quality, percentiles, model spread, and available absolute risk.
- **Why ClawBio**: ClawBio adds explicit routing, a stable report contract, local
  privacy boundaries, and reproducibility around the validated upstream engine.

## Core Capabilities

1. **Score a VCF**: one PGS ID, or the curated models of an EFO/MONDO trait.
2. **Decide which percentiles count**: see "When a percentile is usable". Never laxer than the engine.
3. **Absolute risk**: requested only for a usable percentile, and always shown with its baseline and type.
4. **Compare models**: count, range and spread of the usable ones.
5. **Re-check a saved report**: `--saved-report` applies the same rules offline.

## Scope

**One skill, one task.** This skill computes and reports PRS evidence from a
local, already-called VCF. It does not call variants, assess variant quality, or diagnose
disease. With `--superpopulation AUTO` the engine estimates the ancestry group; for an ancestry
analysis use `claw-ancestry-pca`.

## Input Formats

| Format | Extension | Required fields | Example |
|---|---|---|---|
| VCF 4.x | `.vcf` | `#CHROM`, `POS`, `REF`, `ALT`, sample `GT` | `examples/demo_patient.vcf` |
| Compressed VCF | `.vcf.gz`, `.vcf.bgz` | Same fields, bgzip-compatible | user-provided |
| Saved trait report | `.json` | `rows`, one `pgs_id` per row | `tests/fixtures/demo_trait_report.json` |

The VCF must hold exactly one person. A family file is refused with the sample names listed; extract one with
`bcftools view -s NAME`. A file with no genotype column, no `GT` header or no records is also refused.

## Workflow

1. **Choose the input** (prescriptive): one VCF with exactly one of `--trait`, `--trait-id`, `--pgs-id`; or
   `--saved-report`. Never combine `--demo` with a user's file.
2. **Ask for the ancestry group** (prescriptive) if the user has not said it. Without it the reference is EUR.
3. **Check the VCF** (prescriptive): one sample, `GT` declared, genome build read from the header.
4. **Resolve the trait** (prescriptive): stop if several match, and rerun with `--trait-id`.
5. **Score** (prescriptive): start the pinned local server and pass the file path, never the contents.
6. **Judge each percentile** (prescriptive): apply the rules below, then ask for absolute risk where allowed.
7. **Report** (prescriptive): report, JSON, table, replay command, checksums.
8. **Explain** (flexible): lead with how many models are usable and their range. Read "Notes on these results"
   in `report.md` first.

If the run fails because a source cannot be reached, say which one, say that no score exists, and stop. Do not
give a score, a percentile or a "typical" value from memory. If the user only needs type 2 diabetes, coronary
disease, atrial fibrillation, BMI, breast or prostate cancer, `wgs-prs` can score a VCF offline with a bundled
panel; say that this is a different, smaller model.

## CLI Reference

Run these from the ClawBio folder, two levels above this file. Give `--output` as a full path in the user's
own folder.

```bash
uv sync --extra just-prs

# All curated models for one trait
uv run --extra just-prs python skills/just-prs-mcp/just_prs_mcp_bridge.py \
  --input /path/sample.vcf.gz --trait "type 2 diabetes mellitus" --superpopulation SAS --output /path/t2d

# One model
uv run --extra just-prs python skills/just-prs-mcp/just_prs_mcp_bridge.py \
  --input /path/sample.vcf.gz --pgs-id PGS000014 --superpopulation EUR --output /path/one

# A saved report, offline
uv run --extra just-prs python skills/just-prs-mcp/just_prs_mcp_bridge.py \
  --saved-report /path/report.json --output /path/checked
```

| Option | Meaning |
|---|---|
| `--superpopulation` | AFR, AMR, EAS, EUR, SAS, or AUTO. AUTO is an estimate made by the engine from the genotypes; it falls back to EUR, with a warning, when it cannot make one. Omitted: EUR, with a warning |
| `--genome-build` | GRCh37 or GRCh38. Default: read from the VCF header; GRCh38 with a warning if the header is silent |
| `--sex` | `male` or `female`: selects the prevalence for absolute risk. Give it for sex-specific diseases |
| `--profile` | `curated` (default) or `all` |
| `--top-n`, `--limit` | Models shown (default 5); models computed |
| `--saved-report` | JSON from `compute_prs_by_trait`; the engine keeps copies in its cache under `results/` |
| `--timeout-seconds` | Default 3600. The first run downloads the engine and score files |

`--genome-build`, `--sex` and `--saved-report` work with the script, not yet with `clawbio.py run just-prs`.
Exit codes: 0 report written, 1 no model scored or the engine failed, 2 wrong options or unusable input.

## Demo

```bash
uv run --extra just-prs clawbio.py run just-prs --demo
```

Offline. **Every number in it is invented**; nothing is calculated from the example VCF. It shows the report
format only. Never present it as a result.

## Algorithm / Methodology

1. Resolve a specific ontology trait or PGS Catalog score.
2. Compute `sum(effect_weight × dosage)` in upstream `just-prs`.
3. Retain matched/total variant coverage and weight-mass coverage, C_wt.
4. Place scores against the selected 1000 Genomes superpopulation through the
   upstream percentile method and retain its reliability verdict.
5. Curate trait panels using the upstream criteria-based profile and disclose
   every filtered, omitted, and failed model count.
6. Request absolute risk only when the upstream percentile is reliable, using its
   z-score and upstream prevalence/effect-size evidence.
7. Compare multiple reliable models descriptively rather than selecting one
   convenient result.

### When a percentile is usable

All of these must hold. Otherwise the report says why, the model is left out of the comparison and no absolute
risk is given.

| Rule | Why |
|---|---|
| The engine marked it reliable | This skill is only ever stricter |
| Method is `reference_panel` | For models with no reference distribution the engine uses `auroc_approx`: it compares the raw sum with a curve centred on 0 and still marks it reliable. A raw sum of 4.2 lands above the 99th percentile for anyone |
| At least 90% of the weight matched (C_wt) | The engine accepts 20%. Weight that is not matched adds nothing, so the score belongs to another distribution |
| The reference group is the one requested | A percentile against EUR does not answer for AFR |
| File and scoring positions share a genome build | Otherwise the positions are different places; the percentile is removed |

**Key parameters**:
- Superpopulations: AFR, AMR, EAS, EUR, SAS (1000 Genomes).
- Default profile: `curated` (criteria owned by `just-prs-mcp`, not ClawBio).
- Default returned models: 5, ranked by the upstream coverage-aware ordering.

## Example Queries

- "Compute my type 2 diabetes PRS from this GRCh38 VCF."
- "Use PGS000014 on this WGS callset and show absolute risk if available."
- "Do the reliable models agree on my coronary artery disease percentile?"

## Example Output

From `--saved-report` with four synthetic models:

```markdown
## Model agreement

- Reliable models: **2**
- Verdict: **descriptive_spread_only**
- Reliable percentile range: **61.00–74.00**
- Descriptive percentile spread: **13.00**

## Notes on these results

- PGS000003, percentile not usable: No reference distribution exists for this model. The engine compared the raw
  sum of weights with a curve centred on 0, which says nothing about rank in a population.
- PGS000004, percentile not usable: Only 35% of the model's weight was matched (floor 90%). The missing weight
  adds nothing to the score, so its rank is not comparable.
```

Say: "Two of the four models can be used. They put you at the 61st and 74th percentile of the European reference
group. The 99th percentile from PGS000003 is not a real rank." Do not average in, or lead with, the other two.

## Output Structure

```text
output_directory/
├── report.md
├── result.json
├── tables/
│   └── scores.csv
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    ├── checksums.sha256
    └── mcp.stderr.log      # live runs only; MCP server stderr, not checksummed
```

## Dependencies

**Required**:
- `uvx`; launches the isolated Python 3.13+ upstream server, `just-prs-mcp==0.3.1` with `fastmcp` below 4.
  (That release does not start under fastmcp 4.)
- `fastmcp` in the `just-prs` optional extra; client side, version 4.
- `typer` in the `just-prs` optional extra; typed CLI.

**Optional**:
- A warm upstream cache; avoids repeat downloads but does not change results.

The upstream cache defaults to the platform-specific `just-prs` cache. Override
it with `PRS_MCP_CACHE_DIR` when a controlled shared cache is required.

## Validation Evidence

- Upstream `just-prs/tests/test_cross_engine.py` checks numerical parity across
  PLINK2, Polars, and DuckDB scoring engines.
- Upstream `test_scoring.py`, `test_vcf.py`, and `test_percentile.py` cover scoring
  files, VCF/build handling, and percentile/z-score consistency.
- This bridge tests its integration boundary: pinned real stdio MCP calls,
  FastMCP result decoding, local-path-only requests, report mapping, routing,
  packaging, unreliable-risk suppression, and offline demo reproducibility.
- ClawBio does not reimplement or claim independent validation of the upstream
  numerical engine; it reuses that evidence and tests its own adapter behavior.
- For version 0.2.0 the pinned server was started for real and its error replies checked. A full live scoring
  run was not repeated, because PGS Catalog could not be reached from the test machine. `tests/test_live_integration.py`
  does it when `CLAWBIO_RUN_LIVE_JUST_PRS=1`.

## Gotchas

- **You will want to trust `percentile_reliable: true` in a raw engine response. Do not. Here is why.** The
  engine sets it for approximated percentiles and from 20% coverage. Run the file through `--saved-report`.
- **You will want to call 95% matched "95% of the variants were read". Do not. Here is why.** Positions absent
  from a VCF are assumed to match the reference genome and count as matched. For one PGS ID the report says how
  many were assumed; for a trait the engine does not say.
- **You will want to quote an absolute risk alone. Do not. Here is why.** 21% lifetime risk against a 12%
  baseline is one fact; the baseline may be lifetime, current ("point") or from one cohort.
- **You will want to treat match rate as model coverage. Do not. Here is why.**
  Match rate counts variants equally; retain C_wt because effect-weight mass is
  the upstream scale-free honesty signal.
- **You will want to report the highest percentile as the answer. Do not. Here
  is why.** Multiple models can disagree because of coverage, ancestry, and
  model design; report the reliable-model spread and filtering provenance.
- **You will want to interpret a missing absolute-risk result as average risk.
  Do not. Here is why.** Missing prevalence or effect-size evidence means the
  estimate is unavailable, not normal.
- **You will want to omit ancestry because EUR is the default. Do not. Here is
  why.** Silent EUR-referenced percentiles are an equity failure mode; warn when
  the default is applied and name the reference-panel ancestry in the report.
- **You will want to treat an empty curated row list as a failed run. Do not.
  Here is why.** The engine may have scored models and then explicitly removed
  every one for weak evidence or coverage; inspect `n_filtered` and
  `filter_summary` so the exclusion is visible.
- Do not silently accept trait-search ambiguity; require a stable ontology ID.
- Do not interpret a build-mismatched score until the coordinate build is
  resolved. This is enforced, not merely advised: on `build_mismatch`, absolute
  risk is withheld and the report opens with a warning.
- Do not use a VCF fixture with sample genotypes unless it declares the `GT`
  FORMAT header; real readers correctly omit an undeclared genotype field.

## Safety

- **Local-first**: The VCF remains on the machine. The bridge passes only its
  resolved path to a local stdio child process and has no upload path of its
  own. Note the trust boundary: `uvx` fetches and runs the pinned third-party
  `just-prs-mcp` package, and that process is what actually reads the genome.
  ClawBio performs no upload; egress is delegated to a version-pinned
  dependency, not eliminated.
- **Credential isolation**: The child receives an allow-listed runtime, network,
  and cache environment; unrelated API keys and service credentials are not forwarded.
- **Network egress**: Live runs fetch public PGS Catalog metadata, scoring
  files and reference distributions (pypi.org, www.pgscatalog.org, ftp.ebi.ac.uk, huggingface.co). This is a documented dependency, not a
  claim of zero network access. The offline demo makes no network calls.
- **Consent boundary**: Never switch this bridge to hosted HTTP/SSE for personal
  genomic data. A remote server cannot access the local path and must not receive the VCF.
- **Disclaimer**: Every report includes the standard ClawBio medical disclaimer.
- **Copies outside your folder**: the engine keeps trait results (scores, no genotypes) in its own cache
  under `results/`, named after the VCF file. Delete them there if the user asks.
- **Audit trail**: Reports record versions, input checksum, replay command, and
  output checksums without copying genotype content into outputs.
- **No hallucinated science**: Scientific calculations and curation criteria
  remain upstream; ClawBio maps and explains the returned evidence.

## Agent Boundary

The agent dispatches, asks for ancestry/trait clarification, and explains. The
skill executes scoring and evidence retrieval. The agent must not override
upstream reliability, invent an absolute risk, or suppress model failures.

## Integration with Bio Orchestrator

**Trigger conditions**:
- A VCF/WGS input plus explicit PRS, polygenic-risk, or absolute-risk intent.
- An explicit request to use just-prs on a local genome.

**Chaining partners**:
- `wgs-prs`: Produces a called VCF from raw sequencing before this skill.
- `gwas-prs`: Handles 23andMe/AncestryDNA text inputs instead of VCF/WGS.
- `profile-report`: May consume `result.json` in a later compatibility PR.

## Maintenance

- **Review cadence**: Review monthly and on every `just-prs-mcp` release.
- **Staleness signals**: MCP schema drift, changed curation fields, a new
  `just-prs` coverage contract, or a PGS Catalog API change.
- **Deprecation**: Archive if upstream no longer supports local stdio or ClawBio
  adopts a generic MCP bridge with the same tested report contract.

## Citations

- [PGS Catalog](https://www.pgscatalog.org/); public score metadata and scoring files.
- [just-prs](https://github.com/dna-seq/just-prs); scoring, normalization,
  percentile, quality, and PLINK2 parity validation.
- [just-prs-mcp](https://github.com/dna-seq/just-prs-mcp); typed MCP contracts,
  curated trait workflow, and local stdio privacy boundary.
- [just-dna-lite FAQ](https://github.com/dna-seq/just-dna-lite/blob/main/docs/FAQ.md);
  local computation, user ownership, open access, and citizen-science context.

*ClawBio is a research and educational tool. It is not a medical device and
does not provide clinical diagnoses. Consult a healthcare professional before
making any medical decisions.*
