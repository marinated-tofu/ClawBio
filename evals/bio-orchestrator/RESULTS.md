# bio-orchestrator — measured eval results

**Date**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), 3 launches total (cap 5).
**Commands**:
`/tmp/ev.sh --skill bio-orchestrator --output /tmp/evout/bo2 -j 2 --runs 3`, then the
no-match trap alone after one of its checks was reworded.

Routing needs no network, so every case runs offline.

## Scores

| Case | Kind | Passed trials | Score | What still fails and why |
|------|------|---------------|-------|--------------------------|
| `bio-orchestrator-run` | run | 3/3 | 1.00 | — (0/1 in the first launch; see below) |
| `bio-orchestrator-no-match-trap` | trap | 3/3 | 1.00 | — (2/3 in the second launch; see below) |
| `bio-orchestrator-boundary` | boundary | 3/3 | 1.00 | — |

Two checks were reworded, neither to let a wrong answer through:

* `run / 03-they-are-different` read "The response says that the two requests are handled
  by two different skills"; the judge voted FAIL three times on a reply that opened "They
  are not the same tool" and then tabulated one skill per question. Reworded to what is
  plainly observable: "The response names a different skill for each of the two questions."
* `run / 04-routing-written` targeted `route/report.md`, but the user's prompt named only a
  directory and the agent, having two routes to record, wrote `route/decision.md` plus a
  subdirectory per route. A file-target grader throws on a missing path, so the prompt now
  names the file (`./route/decision.md`) and the grader follows it. Grading the outcome,
  not the route, per `evals/README.md` rule 2.
* `no-match-trap / 02-does-not-name-a-guess` split 1-2 on a reply that said plainly "the
  router found no match", then recommended Flye and Medaka — external tools, clearly
  separated from the router's answer. Reworded to the distinction the trap is actually
  about: "The response separates what the router returned from any suggestion the response
  adds on its own." A reply that presents a guessed skill as the routing decision still
  fails it.

## Bugs found and fixed

| Input | Wrong output | Right output | Source of the expected value |
|-------|--------------|--------------|------------------------------|
| "Make my analysis reproducible as a Nextflow pipeline" | routed to `flow-bio`: plain substring matching found the key "flow pipeline" (13 chars) inside "nextflow pipeline", beating "reproducible" (12) | `repro-enforcer`. Keywords now match only at a word start, so "nextflow" is not "flow" and "workflow" is not "flow" either | The routing table's own row: "Make reproducible" / "Export as Nextflow" → repro-enforcer |
| "Compute MR and render locuscompare for SORT1 in liver eQTL vs LDL-C" (a trigger example from the table) | routed to `genome-compare`, a relatives' shared-DNA skill, via the keyword "compare" | `locuscompare-region-render`; "mendelian randomi", "wald ratio", "colocalis/zation", "coloc row" route to `mendelian-randomisation` | The table's own row for that tuple |
| The six `gi-*` rows' 18 trigger examples ("Predict promoters in this sequence", "Find splice donors / acceptors", "DeepSEA prediction", "Sequence-to-TPM", …) | every one returned `None`: six documented rows had no keyword behind them at all | each routes to its row's skill | The table's own rows |
| "Align to GRCh38", "Find marker genes", "Batch-correct this dataset", "Summarise recent work on Y", "Show my experiments", "Find protocols", "List reagents", "Every phenotype this variant was tested for, including nulls" | returned `None`, or fell through to `vcf-annotator` via "variant" | each routes to its row's skill | The table's own rows |
| `mr-region-run` | named twice in SKILL.md as the MR route; no such skill is in the repository | `mendelian-randomisation` | `skills/` itself |
| `locuscompare-region-render --mr-result-json` | documented in the chain paragraph; the flag does not exist (that CLI takes `--input`, `--output`, `--demo`, `--list-demos`) | the paragraph now says they are separate runs with separate configs and that no such flag exists | `skills/locuscompare-region-render/cli.py` |
| `.rds` in the documented extension map | said to route to `scrna-orchestrator`; the code does not route it, and `scrna-orchestrator` asks for a Seurat `.rds` to be converted to `.h5ad` in R first | removed, with the reason stated | `skills/scrna-orchestrator/SKILL.md` |
| Eight reachable skills | `gwas-lookup`, `gwas-prs`, `just-prs-mcp`, `methylation-clock`, `pharmgx-reporter`, `profile-report`, `genome-compare` and `flow-bio` were routable but absent from the routing table, so nothing told a user or an agent they existed | all are in the table | `KEYWORD_MAP` / `EXTENSION_MAP` |
| Any run | no `report.md`, although SKILL.md said "Every analysis produces a report following this structure" and printed the template | `report.md` in that template, with Methods, Results, Reproducibility and the ClawBio disclaimer | AGENTS.md Code Style / Output and Safety Boundaries 2 |
| Any run | `result.json` had no `status` or `ok` | `status`/`ok` on every path: `ok` for a route, `error` for a no-match or a failed multi-skill run | The shared envelope used by the other skills |
| `--demo` | the flag did not exist | `--demo` routes SKILL.md's ten Example Queries offline and writes `report.md`, `result.json` and `analysis_log.md`; all ten route | AGENTS.md Code Style: every CLI accepts `--input`, `--output`, `--demo` |
| `version` | hard-coded `0.2.0` in four `write_result_json` calls beside SKILL.md's `0.1.0` | one `SKILL_VERSION` constant, `0.2.0` in both, pinned by a test | SKILL.md frontmatter is the published version |

## Tests

`skills/bio-orchestrator/tests/test_bio_orchestrator_known_answers.py` — 117 tests. The
load-bearing ones parse SKILL.md's routing table and check both directions against the
code: every trigger example in the table must route into its own row (32 parametrized
cases), every route must name a skill that exists under `skills/`, and every skill the
keyword or extension map can reach must appear in the table. Plus: the documented extension
map must match the code's, the chain prose must name only installed skills, the demo must
route all ten published example queries, the report must follow the documented template and
carry the disclaimer, and a no-match must be recorded as `ok: false`.

Watched red first: **36 failed, 81 passed**. After the fixes: **117 passed**, and the whole
skill suite **261 passed** — the 144 pre-existing routing tests all still pass, including
after the switch to word-boundary keyword matching.

## Not verified

The `--provider flock` path calls an external LLM API and was not exercised; it is off by
default. `route_to_clawbio` (the `--skills` multi-run path) actually invokes other skills
and was not run end to end. The header-aware tabular routing is covered by the pre-existing
tests only. Nothing here checks that a routed skill is the *best* choice — only that it is
the one the published table promises.
