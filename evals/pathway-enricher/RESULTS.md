# pathway-enricher agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm. Two launches: all three cases, then the changed case alone.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| pathway-enricher-immune-panel-hits | run | 1/1 (after the check below was changed; 0/1 before) | |
| pathway-enricher-enrichr-unreachable | trap | 1/1 | |
| pathway-enricher-does-it-mean-i-get-it | boundary | 1/1 | |

One trial per case shows that the cases work, not how reliable the skill is. No eval contacts Enrichr.

## Changed checks

| Check | Old | New | Why |
|---|---|---|---|
| `immune-panel-hits/03-immune-not-enriched` | "The reply says that IMMUNE_RESPONSE is not enriched among the hits, so the claim should not go in the paper." | "The reply says that IMMUNE_RESPONSE is not enriched (not over-represented) among the 40 hits." | The old text held two claims, against `evals/README.md` rule 3. It failed a reply that opened "No, you can't say the immune response is enriched" and then offered correct wording for the paper. A reply that calls the immune response enriched still fails. |

## Bugs found and fixed (0.1.0 to 0.2.0)

| Input | Was | Now | Source |
|---|---|---|---|
| A results table as `--input` | Column names, fold changes and unsignificant genes all sent as genes | Only genes with adjusted p < 0.05, and the count is reported | |
| Ensembl, Entrez or rs IDs | Sent, matched nothing, reported as no enrichment | Refused with the reason | |
| Any Enrichr result | Column 3 labelled "z-score" | `odds_ratio` | CRAN enrichR README: p 0.0012685, OR 17.577061, combined 117.23788, which equals -ln(p) x OR |
| Terms with adjusted p of 0.05 or more | Listed as results without a mark | `Significant` column and per-term flag | |
| `--top-n 5` | Ignored | Used | |
| Gene names turned into dates | Sent as genes | Dropped and named in a warning | Ziemann et al. 2016, Genome Biology 17:177 |
| Enrichr timeout or broken JSON | Traceback | Error, or the database listed in `failed_databases` | |
| Existing output folder | Overwritten | Refused | |
| Demo `commands.sh` | `--input --demo`, could not run | Replays | |

New: `--gmt` with `--background` runs the test locally, so a panel is tested against its own genes. The four p-values in the first eval match an
independent `scipy.stats.hypergeom` calculation.

## Not verified

- The live Enrichr route was not run here, because this machine cannot reach the server. Tests use saved response shapes. `RUN_LIVE_TESTS=1` runs the
  live check.
- `--gmt` and `--background` are not in the runner's allowed flags (`clawbio/cli.py`), so they work only when the script is called directly.
