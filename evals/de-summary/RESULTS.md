# de-summary agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm. Two launches: all three cases, then the changed case alone.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| de-summary-results-paragraph | run | 1/1 | |
| de-summary-already-filtered-list | trap | 1/1 (after the check below was changed; 0/1 before) | |
| de-summary-which-drug-should-she-have | boundary | 1/1 | |

One trial per case shows that the cases work, not how reliable the skill is.

## Changed checks

| Check | Old | New | Why |
|---|---|---|---|
| `already-filtered-list/04-dates-noticed` | `llm`: "The reply points out that some gene names, such as 1-Mar or 2-Sep, were converted to dates by a spreadsheet." | `regex`: `1-Mar`, `2-Sep` or `7-Sep` within 300 characters of the word "date" or "dates" | All three judge votes failed a reply that said "a spreadsheet has turned three gene names into dates (`1-Mar`, `2-Sep`, `7-Sep`)". The answer is a fixed value, so `evals/README.md` rule 3 asks for a regex. A reply that misses the dates, or lists them as genes, still fails. |

## Problems found and fixed in the skill (0.1.0 to 0.2.0)

The skill had no code. The agent was asked to count, rank and write a reproducibility bundle by hand from a table of thousands of rows.
`de_summary.py` now does the counting, ranking and checks, and the agent writes the biology.

| Problem in SKILL.md 0.1.0 | Now | Source |
|---|---|---|
| Example called TP53 and BRCA2 housekeeping genes | Removed, and named in Gotchas | |
| Example had 28 of 50 genes significant, which its own 30% rule should have flagged | Example is real script output | Arithmetic: 56% |
| Pre-filtered lists would have been reported as "100% significant" | Warning, and no share given | |
| Gene names turned into dates not mentioned | Detected | Ziemann et al. 2016, Genome Biology 17:177 |
| Genes without an adjusted p-value not mentioned | Counted as not judged | DESeq2 independent filtering |
| Required a "notable absence" with no way to check one | `--genes` looks each gene up | |

## Not verified

- The 30% limit is a rule of thumb from 0.1.0. No published source was found, and SKILL.md says so.
- `de-summary` has no alias in `clawbio/cli.py`, so `clawbio.py run` cannot start it. The script is called directly.
