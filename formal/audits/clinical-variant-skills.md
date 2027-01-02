# Read-only audit: fourteen patient-calling skills

This was a read-only audit of fourteen patient-calling skills: every row was reproduced
by running the real code when the audit was written, and the audit itself changed nothing
in `skills/`. Where a finding needed a live genomics service, the service was refused by
the network and the reproduction is synthetic against a response shape already recorded
in this repository's own test fixtures. That is marked in the Evidence column.

Most of the findings have since been fixed. The **Status** column says where each one
stands as of 2027-01-02, and where it is Fixed it names the function, guard or test that
now prevents it. Status was established by re-running each finding's reproduction against
the code as it stands — the same live input or the same synthetic input the Evidence
column describes — never from a commit message, a comment or this document. The findings
that still need a person are listed under the table.

Patterns are the six this repository keeps finding, in the order used throughout
`formal/README.md`: (1) a signal credited that should not count, (2) a headline
published on evidence that cannot support it, (3) one piece of evidence standing in
for another, (4) the wrong field read for the right question, (5) a missing input
assumed rather than refused, (6) a non-finite or absent number flowing into a result.

| # | Skill | Pattern | Severity | What it says | What it should say | Evidence | Status |
|---|-------|---------|----------|--------------|--------------------|----------|--------|
| 1 | clinical-variant-reporter | 4 | Critical | A BRCA1 `stop_gained` at gnomAD AF 4e-06 comes out `Benign`, codes `BA1,BS1,PVS1`, `gnomad_af 0.12` | `gnomad_af 4e-06`, `Likely Pathogenic`, codes `PM2,PVS1` | Synthetic (VEP shape from this repo's fixtures) | Fixed — `_gnomad_af_for_alt` with `_vep_alt_allele_keys` reads only the queried ALT's frequency key; test `test_the_rare_alt_is_not_classified_benign_by_a_neighbours_frequency` |
| 2 | variant-annotation | 4 | High | APOE rs429358, global AF 0.15, comes out `gnomad_af 0.0008`, `is_rare true`, Tier 1 | `gnomad_af 0.15`, `is_rare false`, Tier 3/4 | Synthetic (same shape) | Fixed — `GNOMAD_GLOBAL_LABELS` in `extract_frequency_fields` restricts the AF to gnomAD's whole-dataset labels, and `is_rare_variant` bands that value |
| 3 | genome-compare | 2 | High | Real Corpas genome: AFR 28.8%, EAS 14.4%, EUR 54.9% from 47 AIMs, no interval | His own 23andMe report, printed in the same document, is European 97.7% / African 0.3%. Withhold the point estimate or publish it with an interval and a disagreement flag | Live, real genome, real bundled ground truth | Open |
| 4 | rare-high-impact-variants | 2 | High | "0 rare high-impact variants carried, of 105,006 carried annotated variants", exit 0 | None of the 105,006 records carries a consequence annotation, so no count can be produced | Live, real Corpas chr20 | Fixed — the unannotated-input guard in `run_analysis` raises and the run exits 1 |
| 5 | vcf-annotator | 2 | High | "0 variants carry HIGH impact. 0 variants are Pathogenic in ClinVar", exit 0, every VEP and gnomAD call having 403'd and ClinVar never queried | Non-zero exit, or a report saying 5/5 VEP lookups failed and 5/5 ClinVar lookups were never attempted, withholding both counts | Live, real data, real services attempted | Fixed — `summarize_lookups` and `lookups_are_complete` withhold both counts and exit 1 |
| 6 | archaic-introgression | 1 | High | A sample hom-ref at all 40 sites against an archaic genome also hom-ref: "1 segment, 39,000 bp, mean LOD 4.0, Neanderthal" | No segment. Reference concordance is credited +0.1 LOD per site, so ~30 ordinary sites call a segment on their own; IBDmix scores shared *derived* alleles | Synthetic | Fixed — `_lod_score_segment` scores hom-ref/hom-ref concordance 0.0, so no segment is called |
| 7 | archaic-introgression | 4+3 | High | 25 sites on chr1 and 25 on chr22 produce one segment at `1 99999 124000` | One segment per contig, or a named error on multi-contig input | Synthetic | Fixed — the per-contig grouping in `_run_ibdmix_fallback` scores one contig at a time |
| 8 | rare-high-impact-variants | 2+5 | High | A sites-only VCF with no sample column: "2 rare high-impact variants carried", both `hom` | Named error: no FORMAT column, so carriage and zygosity are undeterminable. ClinVar's own GRCh38 VCF is sites-only and carries exactly the keys this skill parses | Synthetic | Fixed — the sites-only guard in `validate_input` |
| 9 | rare-high-impact-variants | 4 | Medium | `splice_donor_region_variant` counted as loss of function by substring match | Whole SO terms only; the region and 5th-base terms are LOW/MODIFIER | Synthetic | Fixed — `_consequence_terms` splits whole SO terms and matches `HIGH_IMPACT_TERM_SET` |
| 10 | rare-high-impact-variants | 1+6+3 | Medium | `gnomAD_AF=NaN` is banded rare, written to `result.json` as bare `NaN`, and poisons the sort so the table comes out unordered | Refuse the non-finite value naming the variant and the INFO key, or treat it as absent; never emit bare `NaN` | Synthetic | Fixed — `_pop_af` refuses a non-finite frequency, naming the variant and the INFO key |
| 11 | wes-clinical-report-en / -es | 4+2 | Medium-High | Two blank Zygosity cells drop pathogenic variants from 8 to 6 and lose the homozygous finding; blank every row and the PDF asserts no confirmed pathogenic variants were identified | 8 variants, GJB2 homozygous, or a named error that the row's column count does not match the header | Synthetic | Fixed — `_split_table_row` keeps blank cells in both skills; test `test_a_blank_zygosity_cell_keeps_the_variant_pathogenic` |
| 12 | hla-typing | 5 | Medium | A gzipped VCF raises `UnicodeDecodeError` with a raw traceback | Named error saying the file is gzipped and unsupported. Every shared demo VCF in this repository is `.vcf.gz` | Live, real data | Fixed — the `_is_gzipped` guard names the compression and exits 1 |

## Still open (2027-01-02)

The other eleven findings in this table are Fixed and need no one. Nothing in this table
is unverifiable here: findings 1 and 2 were recorded as synthetic because the live
services are blocked, and their synthetic reproductions run in this container.

- **3 — genome-compare.** Still reproduces:
  `uv run python clawbio.py run compare --input skills/genome-compare/data/manuel_corpas_23andme.txt.gz --output <dir>`
  prints `EUR 54.9% / AFR 28.8% / EAS 14.4% / SAS 1.7% / AMR 0.1%` from 47 of 65 AIMs,
  with no interval and no flag that the same genome's 23andMe report says European 97.7%.
  The SKILL.md gotcha now warns about this and points here, but the report still publishes
  the point estimate. Next step: withhold the continental proportions in `report.md` and
  `result.json`, or attach a sampling interval and a disagreement flag, and pin it with a
  test on the bundled Corpas genome.

## Looked at and left

- **clinpgx** `query_drug` takes `chemicals[0]` from a name search without checking the
  returned name against the query, then re-queries with the raw string rather than the
  resolved id. That is the shape of the pharmgx drug-matching defect, but the API is
  network-blocked here and this repository does not let a skill be called broken on a
  reading alone. Unverified.
- **clinical-variant-prioritizer** cannot run: `data/clinical_panel.json` is gitignored
  and absent, and `conftest.py` already lists the suite as broken for that reason. Worth
  a look when the panel lands: `call_zygosity` falls back to the complement with no
  palindromic-site guard, which `genome-compare` refuses for exactly this reason.
- **ancestry-risk-profiler** is already hardened: coverage gate, Fst floor, posterior
  abstention, explicit exploratory framing. One residual: `_genotype_dosage` counts an
  allele without checking it is the site's ref or alt, so a minus-strand call scores 0.
  Demonstrable synthetically; no real genotype found that triggers it.
- **drug-photo** has no implementation. **genome-match** is a wrapper over the synthetic
  sandbox with no patient data. **claw-ancestry-pca** uses the 0/1/2 dosage only as PCA
  input; the documented 1/2-vs-2/2 conflation in `parse_vcf_matrix` places a
  multi-allelic heterozygote as a homozygous alternate there, which was not quantified.
- **Not read at all**, for budget: the live-mode report and figure writers of
  variant-annotation, `clinical-variant-reporter/self_audit.py`, and
  `archaic-introgression/pipeline.py`.

## What the network refused

`rest.ensembl.org`, `gnomad.broadinstitute.org`, `eutils.ncbi.nlm.nih.gov`,
`ftp.ncbi.nlm.nih.gov` and `api.clinpgx.org` are all refused by the proxy, so findings
1, 2 and the clinpgx note could not be reproduced live.
