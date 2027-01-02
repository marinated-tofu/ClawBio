# Which skills are worth proving, and which are not

A triage of all 112 skills, so that the absence of a proof is a recorded decision
rather than an oversight. Eight are already modelled in `formal/lean/ClawBio/`.
This file covers the other 104.

A skill is **worth modelling** when it contains a decision: code that turns
measurements into a claim a person acts on — a tier, a band, a verdict, a
priority, a flag, a refusal. Integer arithmetic in fixed units, lookup tables,
thresholds and ordering rules are all modellable by the method in
`formal/README.md`.

A skill is **not** worth modelling when it is a wrapper around another tool, a
fetcher that hands back what a service returned, a renderer, an orchestrator
that only sequences other skills, or has no implementation at all. A Lean mirror
of `geo-fetch` would prove that a GEO client returns what GEO returned.

A decision can also be real and still **unmodellable here**, when its inputs are
floating-point statistics with no exact fixed-unit counterpart: a p-value, an
FDR, a silhouette score, a MAD, a skew. The kernel cannot reduce `Float`, and
restating the rule over `Int` would be modelling a different function. Those are
marked `thin`, with the statistic named, and belong to Hypothesis and
known-answer tests instead.

**13 model · 26 thin · 65 no-logic.**

## Worth modelling

In the order they should be done: patient-facing refusals first, then clinical
calls, then research tooling.

| # | Skill | The decision | Input space |
|---|-------|--------------|-------------|
| 1 | prs-applicability-gate | Twelve gates, each `pass`/`fail`/`not_applicable` with an effect of `ABSTAIN` or `RAW_ONLY`; the worst severity decides `SUPPORTED`/`RAW_ONLY`/`ABSTAIN` and which claims about a person's score are permitted | ~4,000–8,000, gates being structurally nested |
| 2 | clinical-variant-reporter | `classify` turns the ACMG criteria tallies into `Pathogenic` … `Benign` by Richards 2015 Table 5 | ~200 distinct count tuples, plus a boundary set over the evidence thresholds |
| 3 | claw-methylation-cycle | Risk-allele counts to an MTHFR combined activity, a net methylation capacity and bands a person supplements on | 9 SNPs × 4 states; the MTHFR pair exhaustively, a boundary set elsewhere |
| 4 | clinical-variant-prioritizer | `classify` to `affected`/`actionable`/`carrier`/…, and `call_zygosity` resolving a genotype on either strand | under 1,000 |
| 5 | prs-abstain | `decide` to `REPORT`/`REFUSE_UNDETERMINABLE`/`REFUSE_DISTANT` in a fixed gate order; `gate_scores` first-failure-decides over four tiers | ~400 |
| 6 | variant-annotation | `compute_priority` to `Tier 1`…`Tier 4` and the review reasons; `classify_clinvar_bucket`'s ordered first match | ~3,600 |
| 7 | genome-compare | `_ibs_at_site` counting allele sharing, and `_interpret_ibs` naming a family relationship from it | 256 diploid pairs; 21 boundary values on the interpretation table |
| 8 | rare-high-impact-variants | Per-variant frequency banding and the refusal when no record carries a consequence annotation | ~150 |
| 9 | gwas-sumstats-harmonize | `classify_alignment` over allele quadruples, and `resolve_palindromic` | 256 quadruples × 36 frequency pairs |
| 10 | target-validation-scorer | Five integer step functions, a safety penalty, and a four-band tier with a withholding rule | 606 for the tier layer alone |
| 11 | snp-phewas | `verdict` for a pair of biobank cells: `replicates`/`discordant`/… and which dataset pairs are comparable at all | 49 pairs; 343 three-way |
| 12 | igv-validator | `flag_variant` to `supported`/`flagged`/`insufficient`/`no_coverage` from integer read counts | ~5,000 |
| 13 | ancestry-risk-profiler | The gating layer only: the coverage gate, the confidence bands off the top-two likelihood gap, and the abstention | ~2,700 |

Entries 7, 13 and 5 deliberately scope the model to the gating and banding
layer and leave the float arithmetic outside it — `genome-compare`'s EM
admixture, `ancestry-risk-profiler`'s genotype likelihood, `prs-abstain`'s
Euclidean distance. That is the `gwas-prs` precedent, where `estimate_percentile`
is unmodelled and what is proved is which distribution a percentile is entitled
to be computed against. Each module says so in its header.

## A real decision, but not provable here

The decision is genuine; its inputs are float statistics. Named so that nobody
reads the absence of a proof as an absence of risk.

| Skill | The decision | The statistic in the way |
|---|---|---|
| dnasp | Selection and neutrality interpretations | Tajima's D, Fu & Li, Fay & Wu, Fst; p-values from an incomplete gamma and a coalescent simulation |
| mendelian-randomisation | Steiger direction, Cochran Q, Egger pleiotropy flag | IVW, bootstrapped weighted median, MAD-bandwidth mode, chi-squared tails |
| fine-mapping | Which variants enter a credible set | PIPs from SuSiE or approximate Bayes factors |
| drug-repurposing-screen | `classify_selectivity` | A median, a mean of indicators, Sarle's bimodality coefficient |
| scrna-embedding-audit | `verdict` over embedding quality | `median > k × std`, over scIB float metrics |
| rare-disease-rnaseq | Expression outlier calls | Robust z-scores over log2-CPM |
| proteomics-clock, organ-aging-studio | Whether a biological age may be published | One emptiness gate over a float linear model |
| affinity-proteomics, proteomics-de, rnaseq-de | Which proteins or genes are called | t-statistics, BH adjustment, Perseus s0, PyDESeq2 Wald |
| spatial-transcriptomics | Moran's I spatial call | Float statistics over a kNN graph |
| gwas-pipeline | Lead variants at 5e-8 | Float p-values out of REGENIE |
| claw-ancestry-pca | Population assignment | Eigendecomposition |
| archaic-introgression | Segment calling | Float log-likelihood ratio |
| celltype-specificity-profiler | Tau and bimodality, with their refusals | Reports the statistic; the refusals are property tests |
| struct-predictor, deepspot-m | Confidence banding, tile rejection | Float pLDDT; mean pixel and saturation |
| claw-metagenomics | WHO priority tier per resistance gene | Substring matching on gene names, which the kernel cannot see |
| analyze-fasta | Nucleotide versus protein | One composition threshold |
| clinical-trial-finder | Resolving one recruitment status from several | A priority order over 8 values; one ordered first match |
| just-prs-mcp | Model agreement | One count gate; note the single-model branch reports a spread of 0.0, which reads as agreement |
| locuscompare-region-render | Allele orientation, Wald ratio | The orientation is covered by entry 9; the rest is float |
| seqtk-downsample | Input validation | Not a claim about a measurement |
| vcf-annotator | `lookups_are_complete`, and whether a count may be published when a lookup service failed | A completeness fraction over counts, but the decision is about a network outcome the repository cannot reproduce |
| profile-report | Which of two genome-compare formats a block is, and what to print when a skill withheld its answer | Not a statistic: branch selection on key presence across eleven upstream skills' output shapes, which no enumeration can pin |

## Nothing to prove

65 skills. A Lean mirror would restate what another program returned.

- **Fetchers** (25): arrayexpress-fetch, article-data-fetcher, biostudies-fetch, clinpgx, ena-fetch, eqtl-catalogue-region-fetch, geo-fetch, gi-annotation, gi-chromatin, gi-enhancer, gi-expression, gi-promoter, gi-splice, gwas-catalog-region-fetch, gwas-lookup, lit-synthesizer, omics-target-evidence-mapper, pathway-enricher, pride-fetch, protocols-io, pubmed-summariser, ukb-navigator, ukb-ppp-region-fetch, xena-tcga-gene-query, labstep.
- **Wrappers around another tool** (22): bigquery-public, bioconductor-bridge, bioqc-mcp, busco-assessor, cell-detection, data-extractor, fastreer, flow-bio, galaxy-bridge, genome-match, ld-1000g-region-compute, methylation-clock, multiqc-reporter, nfcore-rnaseq-wrapper, nfcore-sarek-wrapper, nfcore-scrnaseq-wrapper, phylogenetics-builder, polars-bio, recombinator, scrna-embedding, seq-wrangler, turingdb-graph.
- **Renderers** (3): diff-visualizer, wes-clinical-report-en, wes-clinical-report-es.
- **Orchestrators** (4): bio-orchestrator, clawpathy-autoresearch, scrna-orchestrator, wgs-prs.
- **Importers and generators** (2): illumina-bridge, skill-builder.
- **No implementation** (9): bgpt-mcp, claw-amplicon-qc (R only), claw-semantic-sim, de-summary, drug-photo, hla-typing (`run_analysis` is a TODO returning `status: "skeleton"`), ncbi-datasets, nfcore-rnastructurome-wrapper, repro-enforcer.

Two of these are worth a second look by a person rather than a proof:
`hla-typing` ships a SKILL.md describing a capability its code does not have, and
`claw-amplicon-qc` has no Python at all, so no conformance test can reach it.
