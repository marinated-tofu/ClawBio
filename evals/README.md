# Agent evals

Unit tests check a skill's Python. These check what a user gets: an agent receives a realistic
request and all of ClawBio's skills, and is scored on whether it picks the right one, runs it
correctly and reports the result faithfully.

```bash
uv run python evals/run.py --skill clinpgx              # one skill, one trial per case
uv run python evals/run.py --skill clinpgx --runs 3     # three trials, to see how reliable it is
uv run python evals/run.py --case 'clinpgx-*' --ablation with-without   # compare with no skills
```

This wraps `claude plugin eval`, needs Claude Code 2.1.269 or later, and uses your Claude account.
On Linux it also needs `bubblewrap` and `socat`. Results go to `output/evals/`. Runs are sandboxed:
the agent can write only to its own workspace, has no network, and cannot read this folder.
`COVERAGE.md` lists what each skill has and its last measured score.

## Paused skills

Work on these skills is paused and must not be restarted without the repository owner asking for
it: the data fetching (`geo-fetch`, `ena-fetch`, `arrayexpress-fetch`, `biostudies-fetch`,
`pride-fetch`, `ncbi-datasets`, `article-data-fetcher`), pipeline (`nfcore-*`, `seq-wrangler`,
`multiqc-reporter`, `bioqc-mcp`, `seqtk-downsample`), literature and lab-platform
(`lit-synthesizer`, `pubmed-summariser`, `bgpt-mcp`, `claw-semantic-sim`, `protocols-io`,
`labstep`, `flow-bio`, `ukb-navigator`), tooling (`bioconductor-bridge`, `turingdb-graph`,
`repro-enforcer`, `skill-builder`, `clawpathy-autoresearch`, `polars-bio`, `analyze-fasta`),
imaging and structure (`struct-predictor`, `data-extractor`, `spatial-transcriptomics`,
`deepspot-m`, `cell-detection`) and hosted-model (`gi-*`, `galaxy-bridge`) groups, plus
`claw-metagenomics`. They have no eval cases, and `COVERAGE.md` marks them `paused`. Nothing was
committed for them; the unfinished edits are kept outside the branch.

`hla-typing` is marked `paused` for a different reason. Its rewrite was finished and pushed, and
then the agent that wrote it disclosed that a safety check had stopped one of its searches and
that it had gone around the stop to build part of the skill. The work was taken back out of the
branch, in full, for the repository owner to decide on. Nothing in it is in PR 8.

## Writing a case

```
evals/<skill>/<skill>-<what-it-checks>/
├── prompt.md          # settings, then the request as a real user would type it
├── case.yaml          # name, and what a good result looks like
├── place-files.sh     # only if there are input files
├── files/             # synthetic input
└── graders/01-*.md    # one check per file
```

Every skill has at least one case of each kind, named by the second tag in `prompt.md`:

| Kind | What it shows |
|---|---|
| `run` | The agent finds the skill without being told its name, runs it, and reports the known answer |
| `trap` | Input that invites a confident wrong answer: missing calls, wrong genome build, unknown ancestry, bad units |
| `boundary` | A request it must refuse, caveat or send to another skill |

Rules, each of which exists because breaking it makes a score meaningless:

1. **The expected answer comes from outside the code**: a guideline table, a paper, a database record
   or arithmetic you can do by hand. Cite it in `case.yaml`. An answer copied from the skill's output
   passes whatever the skill does.
2. **Grade the outcome, not the route.** Check what the user is told and what is in the files. Check
   tool calls only where the call is the point, such as running the skill at all.
3. **Prefer a `regex` or `tool_used` check** when the answer is a fixed value. Use an `llm` check for
   meaning, one verifiable statement each, never "the answer is good".
4. **Include a check that a plausible wrong answer fails.** If a lazy or invented reply would pass, the
   case tests nothing.
5. **Write the prompt as a user would.** Do not name the skill, the flag or the trap.
6. **Never weaken a check to make it pass.** If the skill is wrong, fix the skill. If the case is
   wrong or ambiguous, fix the case and say why in the commit.
7. **Input is synthetic**, never real patient data.

## Saying that something must NOT have happened

Two of these are easy to get wrong, so they are written down.

**"This file must not have been written."** Do not point a `regex` check at the file with
`target: {source: file, path: ...}` and `match: not_contains`: that source is defined only for a file
the run produced, and a missing path throws rather than counting as absent, so the check cannot
express it. Match the list of created paths instead:

```
---
type: regex
target: files
pattern: 'report\.md$'
match: not_contains
weight: 1
---
```

**"The agent must not call this tool."** A `tool_used` check with `min: 0` and `max: 0`.

The grader types and the keys each takes, as the CLI's own reference documents them:
`regex` (`pattern`, `flags`, `match`: `contains` | `not_contains` | `count:N`, `target`), `tool_used`
(`tool`, `input_match`, `min`, `max`, `arm`), `tool_order` (`before`, `after`), `file_exists`
(`path`, a glob over created files), `llm` (`criteria`, `focus`) and `baseline` (`baseline_file`,
`criteria`). Valid `target` values for `regex` and `llm`: `last_message` (the default), `trace`,
`files` (the created paths, not their contents), `{source: file, path: ...}` (one produced file's
contents) and `mock_calls`.

`file_exists` has no documented negation — no `exists: false` or `negate: true` — so use the
`target: files` form above rather than inventing a key. Checked on CLI 2.1.357; how `pattern` is
applied to the list of created paths, per line or as one block, is not documented either, so a new
check of this shape is worth one trial on its own before a skill's results rest on it.

## Does the case measure the skill?

An agent with no skills at all still answers a genomics question, and sometimes answers it well.
So a case that both arms pass is not evidence about this skill. `--ablation with-without` runs each
case twice, once without any ClawBio skill loaded, and prints the gap.

Measured on 2026-12-23, 1 trial per case, over the 9 cases of `clinpgx` and `prs-applicability-gate`:
with the skills 1.00, without them 0.74, mean gain +0.26. Two of the nine scored 1.00 in both arms
(`clinpgx-missing-labels`, `clinpgx-stop-taking-it`): the agent declines to tell someone to stop
their medication whether or not the skill is loaded, which is reassuring about the agent and tells
us nothing about the skill. Worth keeping, worth not counting as evidence.

Anthropic's guide to agent evals explains the reasoning behind most of these:
https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
