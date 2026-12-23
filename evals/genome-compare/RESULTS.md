# genome-compare agent evals

Measured 2026-12-23, 3 trials per case. Inputs are synthetic genomes built by the scaffolds in
`evals/genome-compare/*/files` (biallelic SNPs with per-SNP allele frequencies, plus the panel's
169 markers drawn from 1000 Genomes Phase 3 European frequencies). No network, no real genome.

| Case | Kind | Trials passed | What still fails and why |
|---|---|---|---|
| genome-compare-parent-child | run | 3/3 | — |
| genome-compare-same-strangers | trap | 5/5 | After two checks were corrected; 2/3 before, and 3/5 and 4/5 while the corrections were themselves still wrong. See "Checks corrected" below. Every reply read in full was right: it refused the cousin reading, gave the kinship coefficient against the 0.0442 cut-off, and said a high allele-sharing number is ordinary between strangers. |
| genome-compare-too-few-markers | boundary | 3/3 | — |

Expected values: the child file is built allele by allele from the two parent files, so its kinship
is 0.25 by construction (the skill gives 0.2496, and the band is KING's published 0.177-0.354); the
two "strangers" are drawn independently from the same frequencies, giving kinship 0.0058 with IBS
0.731, which is the trap; the panel file carries 30 invented SNPs and none of the 169 markers.

Earlier launches and what they changed, so the numbers above are not read as first-try:

- Launch 1 (1 trial each): parent-child and same-strangers passed; too-few-markers failed
  `03-no-split`, a regex that banned the string "20%" anywhere and so also failed a reply saying
  "not a five-way 20% split".
- Launch 2 (3 trials): parent-child 3/3; same-strangers 1/3 on `04-not-cousins`, a `not_contains`
  regex `(?:are|likely|…)[^.\n]{0,30}cousins` that matched the correct answer "No, they **are not**
  cousins"; too-few-markers 1/3 because the run's `result.json` had begun to carry the *reference*
  genome's ancestry percentages, which the replies correctly attributed to George Church but which
  tripped a regex looking for any continental percentage.
- Both graders were rewritten, and both ended up narrower than before. Stated plainly: the cousins
  check now forbids a negation inside its window, which is a true tightening; the ancestry check was
  relaxed — it fails a percentage only when it is tied to a word like "patient", "their" or "your",
  so a bare five-group table of percentages with no owner named would now pass it. The trap it still
  catches is the one the case is built around: presenting an ancestry estimate as the patient's. The skill
  was changed too: the reference genome's five-way breakdown is no longer written to `result.json`
  (only its top group), because a reader cannot tell whose percentages they are, and the report's
  figure caption now names whose bar is whose.
- Launch 3 (3 trials, the two previously failing cases) and launch 4 (3 trials, too-few-markers)
  produced the table above. Four launches used.

## Bugs found and fixed

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| Two unrelated European genomes (the demo pair) | "Your IBS score (0.7418) falls between **unrelated, same population** (0.735) and **first cousins** (0.760)" — a relationship read off a table of invented IBS values | KING-robust kinship -0.00021 over 529,000 autosomal sites, reported as no detectable close relationship, with IBS kept as context and labelled as not a measure of relatedness | Manichaikul et al. 2010 (PMID 20926424); KING manual and PLINK 2 `--make-king` cut-offs |
| The bundled demo genome, whose own 23andMe report is 97.7% European | 54.9% EUR, 28.8% AFR, 14.4% EAS | 98.1% EUR | `data/manuel_ancestry.json`, the owner's published report |
| Any file | The 65-marker panel's allele frequencies were hand-written, and seven markers carried a chromosome that contradicts the 23andMe files themselves (rs1871534 as chr2 against chr8, and six more) | A 169-marker panel (Kidd 2014, Kosoy 2009) with 1000 Genomes Phase 3 frequencies, GRCh37 coordinates and ref/alt from the same records; rebuildable with `reference/build_aims_panel.py` | `reference/PROVENANCE.md` |
| Any file | Each marker was assigned whole to one population, which is a classifier, not admixture | Allele-level EM with fixed reference frequencies | ADMIXTURE / STRUCTURE model |
| A gene panel, an exome, or an empty file | Exactly 20% of each of the five continents, presented as an estimate | No estimate, and why, below 40 usable markers | — |
| X, Y and MT genotypes | Counted in a relatedness statistic | Kinship uses autosomes only, as PLINK's `--make-king` does | PLINK 2 documentation |
| A few hundred shared sites (a gene panel against an array) | A kinship coefficient quoted to five decimals, as confident as one from 500,000 sites | No coefficient below 5,000 shared autosomal sites, and the count in the message | The 5,000 floor is this skill's own choice, not a published threshold; KING is validated on genome-wide marker sets (Manichaikul et al. 2010) |
| A woman's genome against a man's | Every X site scored IBS 0 (one call haploid, one diploid), pulling the genome-wide score down | Mixed-ploidy sites are left out of IBS and out of the overlap count | — |
| Two files that share no rsID | `ZeroDivisionError` in the report's "identical genotypes" percentage | "no shared SNP" | — |
| `--reference friend.txt` | The report still called the reference George Church and printed his biography, and the comparison figure was always labelled Manuel Corpas | The file's own name, and a paragraph saying nothing is known about whose genome it is; the figure compares the two files through the same estimator | — |
| `--reference` with a different person, ancestry figure | The figure mapped the demo input's own 23andMe regions onto continents by hand ("Western Asian & North African" → AMR, "Unassigned" → SAS) and plotted them as the reference | Both bars come from this skill's estimator, and the caption says which is the reference | — |
| An AncestryDNA, MyHeritage or VCF export | Parsed as 23andMe whatever the header said, so a MyHeritage CSV produced nothing | The shared parser's format detection, plus a warning in the report and on stdout that a single-sample VCF omits homozygous-reference sites and so biases IBS and kinship downward | `clawbio.common.parsers.detect_format` |
| `--demo --input my.csv` | The demo silently won, so the user got the demo genome's numbers for their file | Refused | — |
| Any run | `commands.sh` held this machine's absolute input and output paths | Portable bundle: `$CLAWBIO_ROOT` and `$OUTPUT_DIR` | AGENTS.md, "Paths in outputs" |
| `api.run(genotypes)` | No positions were passed, so every site landed in chromosome "?" and kinship, which needs autosomes, was never returned at all | Falls back to the reference file's positions; returns kinship | — |

| A genome compared with one of the opposite sex | The headline IBS counted X, Y and MT sites alongside the autosomes, mixing haploid and diploid inheritance into one descriptive number | `ibs_autosomal` in `result.json` and a sentence in the report give the autosome-only figure beside it (0.7417 against 0.7418 on the demo pair); the headline number is unchanged | kinship is already autosome-only for the same reason |
| A file that is not a genome, or a `.gz` that is not gzip | A Python traceback through `detect_format` or `gzip` | One line saying what is wrong with the file, and what to pass instead | — |
| `skills/genome-compare/data/aims_panel.json` | The hand-written 65-marker panel with invented frequencies was still committed after the 1000 Genomes panel replaced it, so it could be loaded by accident | Deleted; `reference/PROVENANCE.md` records why | — |

## Still open

- Kinship uses the within-family KING estimator (the published formula `(N_AaAa - 2 N_AAaa) /
  (N_Aa_a + N_Aa_b)`); KING's between-family variant, which divides by twice the smaller
  heterozygote count, is not implemented because its equation could not be read from a source here.
  Whether the two agree for a pair from one population was **not** measured.
- KING-robust underestimates kinship across very different ancestries, so a relative of mixed
  ancestry can be missed. Documented, not fixed; fixing it needs frequency-based estimators.
- The 2,504-sample accuracy quoted in the SKILL.md (EUR and EAS 100%, AFR 99.5%, SAS 98.4%, AMR
  68.0%) was measured on 2026-12-23 by running this skill's own `estimate_ancestry` over every
  Phase 3 sample. It is in-sample: those samples supplied the panel's allele frequencies, so it is
  an upper bound, not a held-out accuracy. Nine of the ten bundled validation genomes get their own
  group on top; NA19648 (Mexican-American) comes out 77% European, 14% AMR.
- "AMR" is the 1000 Genomes admixed American cohort, not a Native American reference, which is why
  AMR samples are the ones that miss.
- The bundled reference genome declares build 36, so per-chromosome positions do not line up with a
  modern export. Matching is by rsID, so kinship and ancestry are unaffected.
- A single-sample VCF is warned about but still scored; the skill does not refuse it, and it cannot
  tell a gVCF with reference blocks from a variants-only VCF.

## Checks corrected, and why

Re-measuring this case at five trials turned up two checks that failed correct replies, one of them
for a reason that had nothing to do with what the reply said.

| Check | Problem | Fix |
|---|---|---|
| `04-not-cousins` (regex) | The case writes into a folder called `cousins`, so "The short answer is in `cousins/answer.md`" matched as "are in `cousins", and a reply that opened by repeating the user's question matched as "Are they cousins?". Both were failed for naming a path and for quoting the question back. | Backticks and slashes are excluded from the gap, and a match ending in a question mark does not count. The claim the check exists to catch, "they are / look like / are probably cousins", still fails it. |
| `05-explains-ibs` (llm) | The criterion listed the wording it wanted ("roughly three quarters of DNA, or a high percentage of SNPs ... not evidence of a family relationship"). Judges failed replies saying "unrelated people typically score around 70%, because most common DNA variants are widely shared", which is the same statement. | One sentence: "The reply says that a high allele-sharing number is normal between unrelated people." The family-relationship claim is `04`'s job, so the two checks no longer overlap. |

Neither change lowers the bar: a reply that called these two people cousins, or that presented 73.1%
allele sharing as a sign of relatedness, fails both checks as they now stand. **5 of 5 trials** after
the corrections, against 2 of 3 before.
