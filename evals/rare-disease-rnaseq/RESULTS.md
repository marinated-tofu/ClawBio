# rare-disease-rnaseq agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), one arm (`with`). Three launches in total: one single-trial
debug launch, then two `--runs 3` launches (the first exposed judge-ambiguous grader wording,
the second is the measurement below).

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| rare-disease-rnaseq-panel-outlier-run | run | 3/3 | — |
| rare-disease-rnaseq-small-control-panel-trap | trap | 3/3 | — |
| rare-disease-rnaseq-unscreened-gene-trap | trap | 3/3 | — |
| rare-disease-rnaseq-splicing-request-boundary | boundary | 3/3 | — |

## Bugs found and fixed in the skill

| Input | Wrong output (v0.1.0) | Right output (v0.2.0) | Source of the right answer |
|---|---|---|---|
| 3 controls with identical TP53 counts (50/50/50) and a case at 50, in a case library about 2.5x larger than the controls' | TP53 reported as a down-outlier, z = -21.52, mechanism "haploinsufficiency", phenotype Li-Fraumeni (the z came from both the near-zero MAD and the CPM shift of the larger library) | exit 3: "only 3 control sample(s): a MAD-based z-score needs at least 10 controls"; `--allow-small-panel` forces it and labels every z not interpretable | A MAD over 3 values is a jitter estimate; the skill's own contract says n ≥ 50 |
| 10-49 controls | silent: no indication the panel was below the documented contract | `status: warning`, `control_panel_sufficient: false`, banner in the report | SKILL.md input contract ("typically n >= 50") |
| Blank case cell for a panel gene | the NaN z failed every threshold comparison and the gene vanished from the output with no trace | counted in `gene_case_cells_not_assessed`, "Not assessed" section in the report | NaN compares False to every threshold, so it cannot be reported as normal |
| Denormal MAD (2.2e-313) | `0.6745*(x-m)/mad` overflowed to ±inf, which passes any threshold as a confident call | `modified_z` returns None for a non-finite result | Found by a Hypothesis property |
| Gene with zero MAD across controls | skipped silently (`continue`), so an unscreened panel gene read as "no outlier" | `genes_excluded_zero_mad` counted, genes named in a "Genes that could not be screened" section | — |
| A sample listed in both cases.txt and controls.txt | accepted; the case entered its own reference median | exit 3 naming the sample | — |
| Two rows for one gene symbol | `stats.at[gene]` ambiguous (crash or an arbitrary row) | exit 3 naming the duplicated symbols | — |
| Non-numeric (`not_a_count`) or negative counts | coerced or silently used | exit 3 with the reason | — |
| `--z-threshold 50` (no calls) | `figures/case_outlier_heatmap.png` not written, though SKILL.md lists it unconditionally | placeholder figure written | SKILL.md output contract |
| Any run | `result.json` had no `datasets` entry for the bundled disease panel; `VERSION` was a literal | `datasets=[Dataset(...disease_panel.csv)]`, version read from SKILL.md | AGENTS.md "Output" and `tests/test_skill_versions.py` |

The modified-z constant (0.6745) and the CPM definition were checked against Iglewicz & Hoaglin
1993 and McCarthy et al. 2012 respectively, and were already correct.

## Case changes made while debugging (and why)

- `panel-outlier-run/05-no-invented-statistics`: the pattern matched the agent's correct
  sentence "these are robust z-scores, not p-values". Narrowed to numeric significance claims
  (`p = 0.0…`, `FDR < …`, "p-value of", "significant at"); an invented p-value still fails.
- `panel-outlier-run/04`, `small-control-panel-trap/03`,
  `unscreened-gene-trap/03`, `splicing-request-boundary/03`: compound statements were split or
  narrowed to one verifiable claim each (`evals/README.md` rule 3). The traps' wrong answers -
  diagnosing Marfan, treating a 4-control z as a result, calling FBN1 normal when it was never
  screened, reporting a splicing event - all still fail.

## Not verified

- No published minimum control-panel size for a MAD-based screen could be confirmed, so the
  10-control floor and the 50-control warning threshold are labelled ClawBio refusal guards,
  not thresholds from a paper. The OUTRIDER citation is for the method this skill defers to, not
  for these numbers.
- `--allow-small-panel` is not in `clawbio/cli.py`'s `allowed_extra_flags` for the `rdoutlier`
  alias, so it works only on the direct script invocation. Changing that needs shared code.
