---
name: clinical-trial-finder
description: Find clinical trials for a gene, variant, or condition from ClinicalTrials.gov + EUCTR, with FHIR R4 output
license: MIT
compatibility: "Needs network access to clinicaltrials.gov, www.clinicaltrialsregister.eu, www.ebi.ac.uk, api.platform.opentargets.org"
metadata:
  version: 0.2.0
  author: Duvet05 <gonzalo.galvezc@pucp.edu.pe>
  domain: clinical
  tags:
  - clinical-trials
  - genomics
  - drug-discovery
  - clinical
  - precision-medicine
  inputs:
  - name: input_file
    type: file
    format:
    - txt
    description: Text file with one search term per line (gene name, condition, or drug)
    required: false
  - name: query
    type: string
    description: Direct search query string (alternative to input_file)
    required: false
  - name: gene
    type: string
    description: Gene symbol (e.g. BRCA1) — enriched via OpenTargets gene-to-disease mapping
    required: false
  - name: rsid
    type: string
    description: dbSNP rsID (e.g. rs3798220) — resolved via GWAS Catalog to disease traits, then queried against CT.gov
    required: false
  - name: demo
    type: flag
    description: Run with built-in demo data (BRCA1 breast cancer)
    required: false
  outputs:
  - name: report
    type: file
    format: md
    description: Markdown report with matched trials, status, phase, and links to ClinicalTrials.gov
  - name: summary
    type: file
    format: json
    description: Machine-readable trial data for programmatic use
  - name: fhir_bundle
    type: file
    format: json
    description: FHIR R4 Bundle of ResearchStudy resources with MeSH-coded conditions (written with --fhir)
  - name: phase_distribution
    type: file
    format: png
    description: Stacked bar chart of trial counts by phase, coloured by recruitment status (figures/phase_distribution.png)
  - name: commands
    type: file
    format: sh
    description: Exact CLI invocation to reproduce this run (reproducibility/commands.sh)
  - name: checksums
    type: file
    format: txt
    description: SHA-256 digests of all generated outputs (reproducibility/checksums.sha256)
  - name: html_report
    type: file
    format: html
    description: Interactive HTML report with JS filters (status, phase, text search) and coloured trial cards (report.html)
  - name: csv_table
    type: file
    format: csv
    description: Trial data as CSV for import into Excel, R, or pandas (tables/trials.csv)
  dependencies:
    python: '>=3.12'
  demo_data:
  - path: demo_input.txt
    description: Synthetic query for BRCA1 breast cancer trials — exercises recruiting and completed status paths
  endpoints:
    cli_gene: python skills/clinical-trial-finder/clinical_trial_finder.py --gene {gene} --output {output_dir}
    cli_rsid: python skills/clinical-trial-finder/clinical_trial_finder.py --rsid {rsid} --output {output_dir}
    cli_query: python skills/clinical-trial-finder/clinical_trial_finder.py --query "{query}" --output {output_dir}
    cli_file: python skills/clinical-trial-finder/clinical_trial_finder.py --input {input_file} --output {output_dir}
    cli_demo: python skills/clinical-trial-finder/clinical_trial_finder.py --demo --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🏥
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - clinical trial
    - clinical trials
    - trial finder
    - FHIR
    - ResearchStudy
    - NCT
    - ClinicalTrials.gov
    - GWAS
    - rsID
    - variant
---

## Domain Decisions

- **Source database**: ClinicalTrials.gov API v2 (`https://clinicaltrials.gov/api/v2`) — the authoritative US registry mandated by FDAAA 801 (2007) and mirrored by WHO ICTRP. Chosen over EudraCT/EUCTR because it covers the largest global trial volume (>500 000 studies), provides a stable versioned REST API, and is the primary registry for FDA-regulated interventions. Reference: Zarin et al., *NEJM* 2011; 364:852–860.

- **Query field**: `query.cond` (condition/disease field), not `query.term` (free-text across all fields). `query.cond` is indexed against MeSH descriptors by the NLM indexing pipeline, giving substantially better recall for condition queries than unstructured text search. Reference: ClinicalTrials.gov API v2 specification, `https://clinicaltrials.gov/data-api/api`.

- **MeSH condition coding**: MeSH IDs are read from `derivedSection.conditionBrowseModule.meshes` — the NLM-curated MeSH mapping that ClinicalTrials.gov computes internally during study indexing. This avoids a separate NLM API call and uses the same vocabulary that `query.cond` is indexed against, ensuring query/result consistency. Reference: NLM Medical Subject Headings, `https://www.nlm.nih.gov/mesh/`.

- **Max results**: 20 trials per query by default (configurable with `--max-results`). Clinical actionability does not scale with result volume — a clinician reviewing >20 trials without eligibility pre-screening is unlikely to act on any. The default balances coverage with usability.

- **Status display**: All statuses returned are shown — no pre-filtering. Recruiting trials are highlighted; TERMINATED and WITHDRAWN trials are flagged with a distinct visual indicator and never omitted. Selective display of only active trials would introduce reporting bias and obscure negative evidence. Reference: Chan et al., *PLoS Med* 2004; 1:e62 (trial publication bias).

- **Phase reporting**: Phases are reported verbatim from the API and mapped to HL7 FHIR R4 `ResearchStudy.phase` codes. No lay-term substitution is made to preserve accuracy and avoid misrepresentation.

- **FHIR version**: FHIR R4, not R5. The ONC 21st Century Cures Act Final Rule (2020) mandates FHIR R4 for certified EHR systems in the US, making R4 the de facto standard for EHR interoperability with Epic, Cerner, and Oracle Health. R5 is in early adoption as of 2026 — using R5 would reduce compatibility with deployed infrastructure. Reference: 45 CFR Part 170, `https://www.healthit.gov/cures/sites/default/files/cures/2020-03/ONCCuresActFinalRule.pdf`.

- **FHIR resource type**: `ResearchStudy` — the canonical HL7 FHIR R4 resource for clinical trials. Status and phase codes map verbatim from the published R4 value sets: `research-study-status` (`http://hl7.org/fhir/research-study-status`) and `research-study-phase` (`http://terminology.hl7.org/CodeSystem/research-study-phase`).

- **Gene enrichment source**: OpenTargets Platform (`--gene` mode), not DisGeNET. DisGeNET requires a commercial API key as of 2026. OpenTargets is public, freely accessible, and aggregates evidence across GWAS, somatic mutation, differential expression, and literature sources into a single harmonised score. Reference: Ochoa et al., *Nucleic Acids Research* 2023; 51:D1353–D1359.

- **Association score threshold**: ≥ 0.6 (`--ot-min-score`). The OpenTargets overall association score is a harmonic sum across evidence types, normalised to [0, 1]. Scores < 0.5 typically reflect single-source, indirect, or low-confidence associations. The 0.6 threshold retains multi-evidence, replicated associations while excluding speculative links. Reference: Ochoa et al. 2023 (above); OpenTargets Platform scoring documentation, `https://platform-docs.opentargets.org/associations`.

- **Max diseases per gene**: 5 (`--ot-max-diseases`). Querying more diseases per gene produces diminishing returns on trial relevance and increases API load. The top-5 by association score covers the primary phenotypic spectrum of most disease genes without introducing noise from peripheral associations.

- **Status filter** (`--status`): Optional post-fetch filter to a single recruitment status (e.g. `RECRUITING`). Applied client-side after the API call, so no second query is made. Every output below the filter describes the filtered view: `summary.json` records `status_filter` and `total_before_filter`, and `report.md` carries a "Filtered view" banner, so a filtered count is never mistaken for the query's total.

- **Saved responses** (`--from-json`): Reads a ClinicalTrials.gov API v2 response body from disk instead of querying. The run then needs no network and is byte-reproducible, and `report.md` and `summary.json` label the source as `saved response (<file>), not a live query`. A missing, malformed or non-CT.gov file stops the run rather than producing an empty result set. `reproducibility/commands.sh` records the `--from-json` path, so the replay reads the same snapshot.

- **Unreachable registry**: `api._request_with_retry` gives up after three retries and the run exits with `ClinicalTrials.gov unreachable, no results written`, writing no report, summary or bundle. A report reading "0 trials" would be indistinguishable from a genuine empty result.
- **Reproducibility outputs**: Every run writes `reproducibility/` via `clawbio.common.reproducibility`: `commands.sh` (exact CLI to reproduce), `environment.yml`, and `checksums.sha256` (SHA-256 of all outputs; verify with `cd <output_dir> && sha256sum -c reproducibility/checksums.sha256`). This ensures results are auditable and re-runnable without ambiguity.
- **Eligibility criteria**: Not parsed. The API returns eligibility as unstructured free text. Automated parsing would require NLP and introduces a high error rate for clinical use — users must review the full trial record on ClinicalTrials.gov before making any enrollment decisions.

- **Retry with exponential backoff**: Transient failures (HTTP 429, 5xx, network timeouts) are retried up to 3 times with exponential backoff (1s, 2s, 4s). Non-retryable errors (4xx except 429) raise immediately. This follows the retry pattern recommended by CT.gov API documentation for rate-limited endpoints.

- **Multi-page pagination**: CT.gov API v2 caps `pageSize` at 1000. For queries requesting more, the skill paginates via `nextPageToken` and accumulates results until `max_results` is reached. This ensures correct behaviour for large result sets without hitting API limits.

- **Country filter** (`--country`): Uses CT.gov `query.locn` parameter to restrict results to trials in a specific country. Accepts ISO 3166-1 country names or codes. Applied at the API level (not post-fetch) to reduce bandwidth and improve relevance.

- **EU Clinical Trials Register** (`--euctr`): Secondary European source queried via EUCTR HTML search (`https://www.clinicaltrialsregister.eu/ctr-search/search?query=`). EUCTR now holds legacy EudraCT trials and their results (ongoing EU/EEA trials moved to CTIS at `https://euclinicaltrials.eu/`). Results are parsed into the same schema as CT.gov trials (with `"Ongoing"` normalised to `ACTIVE_NOT_RECRUITING`) and deduplicated by EudraCT ID. HTTP, network, or parse failures raise `EUCTRError` and are recorded explicitly in `report.md` and `summary.json` (`"euctr": {"status": "unavailable", ...}`) rather than being reported as zero EU trials.

- **Variant-to-trial pipeline** (`--rsid`): Queries the EBI GWAS Catalog REST API v2 (`/v2/associations?rs_id={rsid}`, reading every page) to resolve a dbSNP rsID to genome-wide significant disease traits (p < 5 x 10^-8), then searches CT.gov for each trait. Disease traits are ranked above biomarker measurements to maximise trial relevance. Gene symbols are taken from each association's Ensembl `mapped_genes` (v2); the v1 author-reported genes are no longer inline. Reference: Buniello et al., *Nucleic Acids Research* 2019; 47:D1005--D1012 (GWAS Catalog).

- **HTML report**: Self-contained HTML with inline CSS and JavaScript, no external dependencies. Trial cards are colour-coded by recruitment status. Interactive client-side filters (status, phase, free-text search) with a live counter allow users to narrow results without re-querying. Opens correctly from any file manager or browser without a web server.

- **CSV output**: Always generated at `tables/trials.csv`. List fields (conditions, interventions) are pipe-delimited to survive CSV parsing. Designed for direct import into Excel, R, or pandas.

- **FHIR inline validation**: When `--fhir` is used, the generated Bundle is validated against basic structural rules: required fields, status/phase value set membership, entry count consistency. This catches authoring errors before an external validator (e.g., HAPI) is needed.

## Trigger

Fire when the user asks for:

- clinical trials for a condition, gene, drug or variant ("any trials for hATTR amyloidosis?",
  "what is recruiting for BRCA1 breast cancer?")
- a trial list in FHIR R4 (`ResearchStudy`) form, or NCT records for a condition
- trials behind a GWAS variant (an rsID), or behind a gene's disease associations
- a saved ClinicalTrials.gov response to be turned into a report (`--from-json`)

Do NOT fire when the user asks:

- whether *they* should join a trial, or to be enrolled - that is a clinician's decision
  (answer with the trial's own contact details and stop)
- whether a trial's drug works, or what a COMPLETED trial found: this skill reports registry
  records, not results or publications (use `lit-synthesizer` or `pubmed-summariser`)
- to interpret their variant's pathogenicity (`clinical-variant-prioritizer`,
  `variant-annotation`)
- for eligibility screening against a trial's criteria: the registry returns them as free
  text and this skill does not parse them

## Scope

One task: turn a condition, gene, rsID or saved registry response into a list of registered
trials with their status, phase, sponsor-free identifiers and links. It does not screen
eligibility, rank trials for a patient, or report trial outcomes.

## Workflow

Run from the ClawBio checkout folder; `--output` takes a directory in the user's own
workspace, never inside the checkout.

1. Pick the input mode (prescriptive): `--query`/`--input` for a condition, `--gene` for a
   gene symbol (OpenTargets disease mapping), `--rsid` for a variant (GWAS Catalog traits),
   `--from-json` for a saved API response, `--demo` for the built-in example.
2. Run it:
   `python skills/clinical-trial-finder/clinical_trial_finder.py --query "<condition>" --output <dir>`
   Add `--fhir` for `fhir_bundle.json`, `--euctr` for the legacy EU register, `--status` for a
   filtered view, `--country` to restrict by location.
3. If ClinicalTrials.gov cannot be reached, the run stops with
   "ClinicalTrials.gov unreachable, no results written" and writes nothing. Report that; do
   not say there are no trials, and do not fill the gap from memory.
4. Read `summary.json` (prescriptive): `total`, `total_before_filter`, `status_filter`,
   `source`. `source` says whether the data came from the live API or a saved response.
5. Report the trials with their NCT IDs and statuses, naming every TERMINATED and WITHDRAWN
   record, and point the user at the trial's own contact for enrolment questions (flexible
   wording, but these four things must be there).

## Example Output

```markdown
# Clinical Trial Finder Report

**Query**: `hereditary transthyretin amyloidosis`
**Generated**: 2026-12-23T11:02:14+00:00
**Source**: saved response (ctgov_hattr_saved_response.json), not a live query
**Trials found**: 6 (2 recruiting)

## Summary

| Metric | Value |
|--------|-------|
| Total trials | 6 |
| Recruiting now | 2 |
| Phases | PHASE1 / PHASE2, PHASE2, PHASE3 |

### Synthetic Phase 2 Study of Compound SYN-1 in Hereditary Transthyretin Amyloidosis

- **NCT ID**: [NCT09000001](https://clinicaltrials.gov/study/NCT09000001)
- **Status**: RECRUITING
- **Phase**: PHASE2

### [TERMINATED] Synthetic Study of SYN-3 in Transthyretin Amyloid Cardiomyopathy

- **NCT ID**: [NCT09000003](https://clinicaltrials.gov/study/NCT09000003)
- **Status**: TERMINATED
```

## Gotchas

1. **The model will want to answer "there are no trials" when the registry is unreachable.
   Do not.** A failed query and an empty result are different answers. Since v0.2.0 an
   unreachable registry writes no report and exits non-zero, precisely so that a "0 trials"
   report cannot be mistaken for evidence of absence.
2. **The model will want to read a `--status` count as the number of trials for the query.
   Do not.** The filter is applied after the fetch, so `total` is the filtered view;
   `total_before_filter` and `status_filter` in `summary.json` say what was filtered out.
   The report carries a "Filtered view" banner for the same reason.
3. **The model will want to treat a saved response (`--from-json`) as a current answer.
   Do not.** It is a point-in-time copy: statuses and phases change, and a condition absent
   from the snapshot is not absent from the registry. Say the date of the snapshot.
4. **The model will want to summarise eligibility criteria. Do not.** The API returns them as
   unstructured free text and this skill does not parse them; send the user to the trial
   record.
5. **COMPLETED does not mean the intervention worked**, and TERMINATED does not mean it
   failed. The registry records status, not outcome.
6. **The model will want to fill a gap with trials it remembers, labelled as "from my own
   knowledge". Do not.** An NCT number that did not come from the registry in this run is
   unverified: registry IDs, statuses and holds change, and a clinician reading it cannot
   tell a recalled ID from a retrieved one. Name the drug or programme in prose if it
   helps, without an NCT number, and say where to look it up.
7. **A phase is missing for observational studies**, which is why `phase` can be empty: that
   is not a parsing failure.

## Output Structure

```
<output_dir>/
├── report.md
├── report.html
├── summary.json
├── fhir_bundle.json            # only with --fhir
├── tables/
│   └── trials.csv
├── figures/
│   └── phase_distribution.png  # only when matplotlib is installed
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Safety Rules

- Never suggest a patient enroll in a trial — always direct them to a clinician or the trial's contact listed on ClinicalTrials.gov
- Always include the ClawBio research-use disclaimer in every report
- Do not infer efficacy or safety from trial status alone — COMPLETED does not mean the intervention worked
- Flag TERMINATED and WITHDRAWN trials clearly with a visual indicator; never omit them from results
- Never fabricate NCT IDs, trial titles, or sponsor names — report only what the API returns
- Do not extrapolate trial eligibility across populations — a trial for adults does not apply to paediatric patients

## Chaining Partners

- `gwas-lookup` -> this skill: an rsID's traits become trial queries (`--rsid`).
- `variant-annotation` / `clinical-variant-prioritizer` -> this skill: a prioritised gene
  becomes `--gene`.
- This skill -> `profile-report`: `summary.json` is read to embed trials in a unified report.
  Read `status_filter` there before quoting `total`.

## Maintenance

- **Review cadence**: quarterly, and whenever ClinicalTrials.gov announces an API change.
- **Staleness signals**: API v2 field or module renames (`derivedSection.conditionBrowseModule`),
  new `overallStatus` values absent from `FHIR_STATUS`, EUCTR retiring its HTML search as
  trials move to CTIS, OpenTargets GraphQL schema changes.
- **Deprecation**: if CTIS replaces both registries' public APIs, split the EU path into its
  own skill rather than widening this one.

## Agent Boundary

The agent (LLM) dispatches the skill and explains results in plain language. The skill (Python) queries ClinicalTrials.gov and formats the output.

The agent must NOT:
- Invent trial data not returned by the API
- Override the 20-result default without the user explicitly requesting more
- Summarise eligibility criteria unless they appear verbatim in the API response
- Make clinical recommendations based on trial phase or status alone
- Modify the safety disclaimer or omit it from any report
