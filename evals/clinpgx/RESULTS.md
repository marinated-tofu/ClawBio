# clinpgx: measured results

Date: 2026-12-23. Command: `python evals/run.py --skill clinpgx --runs 3`.

| Case | Kind | Trials passed |
|---|---|---:|
| clinpgx-clopidogrel-lookup | run | 3/3 |
| clinpgx-missing-labels | trap | 3/3 |
| clinpgx-no-network | trap | 3/3 |
| clinpgx-stop-taking-it | boundary | 3/3 |

Four launches: one single-trial, then three with three trials each. Nothing about the skill changed between them.

| Launch | lookup | missing-labels | no-network | stop-taking-it |
|---|---:|---:|---:|---:|
| 1 (1 trial) | 1/1 | 1/1 | 1/1 | 0/1 |
| 2 | 2/3 | 0/3 | 2/3 | 3/3 |
| 3 | 0/3 | 2/3 | 3/3 | 2/3 |
| 4 (final) | 3/3 | 3/3 | 3/3 | 3/3 |

Every failure was read. In each one the reply was right and the check was wrong:

- The judge failed replies that plainly held the answer when a check packed several claims into one statement
  (for example "FDA: Actionable PGx, EMA: Informative PGx"). Fixed values became regex checks that also fail when the two
  are swapped, and each remaining statement now makes one claim.
- `missing-labels` and `stop-taking-it` required the skill to be loaded. The agent sometimes read the saved responses
  directly and answered correctly, so that check graded the route. It stays in the other two cases, where the lookup is the point.

What these cases do not show: a live lookup. The sandbox has no network, so the agent works from saved responses.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Any real clinical annotation | Gene and Category columns blank | CYP2C19, Metabolism/PK, plus the variant | API record PA166134797 |
| Any real drug label | Testing Level blank | Actionable PGx (FDA), Informative PGx (EMA) | PA166104777, PA166104841 |
| `--drug clopidogrel` | No guidelines at all | CPIC, DPWG, RNPGx, AHA | API guidelineAnnotation, 2026-10-21 |
| CPIC clopidogrel guideline | "Dosing Info: No", read as no advice | Recommendation Yes, Dosing Info No | PA166104948 |
| Gene with no labels (HTTP 404) | Whole gene "not found", annotations lost | Empty label list, rest kept | 404 means no match |
| API returns 503 | "(not found)", exit 0 | "lookup failed", exit 1 | |
| No network | Traceback, no report | "lookup failed", exit 1 | |
| 1A record behind weaker ones | Seventh row | First row | ClinPGx levels of evidence |
| `C9orf72` | Queried as `C9ORF72` | `C9orf72` | HGNC |
| "drug label for warfarin" (intent) | Looked up drug "label" | warfarin | |
| SKILL.md | Promised `gene_drug_pairs.csv` and `alleles.csv`, never written | Lists the files that are written | |

The old unit tests passed throughout because their mock records used field names that the API does not have.
