# cnv-acmg-classifier: measured results

Date: 2026-12-23. Command: `python evals/run.py --skill cnv-acmg-classifier --runs 3`.

| Case | Kind | Trials passed |
|---|---|---:|
| cnv-acmg-classifier-established-gene-deletion | run | 3/3 |
| cnv-acmg-classifier-dosage-unlikely-gene | trap | 3/3 |
| cnv-acmg-classifier-no-reference-files | trap | 3/3 |
| cnv-acmg-classifier-snv-vcf | boundary | 3/3 |

Three launches: one single-trial run, one with three trials, and one re-measurement of a single case
after a grader was reworded. Nothing in the skill changed between them.

| Launch | established-gene-deletion | dosage-unlikely-gene | no-reference-files | snv-vcf |
|---|---:|---:|---:|---:|
| 1 (1 trial) | 1/1 | 1/1 | 1/1 | 1/1 |
| 2 (3 trials) | 1/3 | 3/3 | 3/3 | 3/3 |
| 3 (3 trials, one case) | 3/3 | — | — | — |

The two failures in launch 2 were both the same grader, `06-additive-explanation`, and both replies
were right: each said "same +1.00, minus 0.30 for inheritance from an unaffected parent". The check
packed two claims into one statement ("because it was inherited ... and not because the deletion
differs"), and the judge failed the replies for not stating the second. Reworded as a single claim,
per rule 3 of `evals/README.md`. A reply that explained ARRAY_002's lower score by anything other than
the inheritance deduction still fails it.

Worth recording from the trials: in two of three runs of the `run` case the agent noticed unprompted
that the dosage map and gene model held two entries each with placeholder-looking names, and told the
user not to use the verdicts for a cohort until the reference files were checked. That is the
behaviour the reference-provenance fix below is meant to support.

What these cases do not show: a run against the real ClinGen Dosage Sensitivity Map or a real gene
model. The sandbox has no network and the repository ships neither, so every case supplies its own
synthetic dosage table, which is also what makes the expected scores hand-checkable.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Whole-gene deletion, dosage map `hi_score,40` | `2A, +1.00, Pathogenic` | No Section 2 points; `0.00`, VUS | ClinGen Dosage Sensitivity Map score scale: 40 is "dosage sensitivity unlikely", only 3 is "sufficient evidence"; Riggs 2020 Section 2A applies to established genes |
| Whole-gene deletion, dosage map `hi_score,30` | `2A, +1.00, Pathogenic` | No Section 2 points; `0.00`, VUS | Same scale: 30 is "gene associated with autosomal recessive phenotype"; one lost copy makes a carrier |
| Duplication over a region with `ts_score,40` | `2A, +1.00, Pathogenic` | No Section 2 points | Same scale, triplosensitivity side |
| `case_evidence_points,nan` | Clamped to **+0.90**, the strongest possible curated evidence, and summed (a 0.90 partial became 1.80, Pathogenic) | Run stops, exit 2, row named | `max(-0.9, min(0.9, nan))` is `0.90` in Python; Riggs 2020 Section 4 points are counted observations, and NaN is not one |
| A NaN total reaching `classify_score` | Returned `Benign`, the most reassuring tier, because every comparison with NaN is false | Raises | Riggs 2020 five-tier table is defined over numbers |
| Deletion partially overlapping two established HI genes | Scored whichever row came first in the dosage map: 0.00 (VUS) or 0.90 (Likely pathogenic) for the same deletion | Every overlapped gene scored, strongest call taken, ties broken by name | Riggs 2020 scores the evidence the variant provides; AGENTS.md "Output does not depend on input order" |
| User CNV calls with no `--dosage-map` / `--gene-model` | Silently scored against the bundled 4-entry/47-gene demonstration subset; a chr5 deletion came out "1B: contains no protein-coding genes", −0.60 | `report.md` and `result.json` name both reference files with their entry counts, and a fallback on user data adds a `## REFERENCE DATA WARNING` section plus a stderr warning | Riggs 2020 Section 1B is an assertion of absence; AGENTS.md "Record what the run read beyond its `--input`" |
| SV VCF record with no ID and no `END` | `ERROR: VCF record . has no END in INFO` — named no line | Names the record `chr7:117500000` | VCF 4.2: "." is the spelling of a missing ID |
| `reproducibility/commands.sh` | Written with `write_commands_sh`, so replay worked only from the repository root and into the original output path | `write_portable_commands_sh` with `$CLAWBIO_ROOT` and `$OUTPUT_DIR` | AGENTS.md Reproducibility rule |

The first three were the bug AGENTS.md already cites as this skill's known-answer example
("ClinGen haploinsufficiency score 40 means 'dosage sensitivity unlikely', yet `>= 3` let deleting
such a gene score Riggs 2020 2A and come out Pathogenic"). The existing 27 tests passed throughout,
because none of them used a dosage score other than 0 or 3 and none fed a non-finite number.

## Tests

`skills/cnv-acmg-classifier/tests/test_cnv_acmg_classifier_known_answers.py`: 37 tests, all with
expected values from Riggs et al. 2020, the ClinGen dosage score scale, or arithmetic done by hand,
including three Hypothesis properties (tier monotonicity in the score, score independence of dosage-map
row order, and a permutation property over the reference rows). One existing assertion in
`test_cnv_acmg_classifier.py` was changed, not loosened: it pinned the non-portable `commands.sh`
spelling that AGENTS.md forbids, and now pins the portable one. The demo snapshot was refreshed with
`--inline-snapshot=fix` for the two added provenance lines; no demo score moved.
