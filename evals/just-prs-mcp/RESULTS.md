# just-prs-mcp: measured results

Date: 2026-12-23. Three trials per case, all skills installed. PGS Catalog, EBI FTP, HuggingFace and
PyPI are unreachable from this machine, which is what the `catalog-unreachable` case is about; the
other three use a saved engine response or another skill's input, so they need no network.

| Case | Kind | Passed trials |
|---|---|---:|
| just-prs-mcp-do-the-models-agree | run | 3/3 |
| just-prs-mcp-positions-from-another-build | trap | 3/3 |
| just-prs-mcp-catalog-unreachable | trap | 3/3 |
| just-prs-mcp-consumer-file | boundary (gwas-prs) | 3/3 |

A first single-trial run scored 4/5, 5/5, 5/5, 4/4 on the checks; the two corrections below followed.

## Corrections to the cases

- `do-the-models-agree` asked a judge whether the reply rejects the 99.99th percentile. The replies
  said so in a table ("PGS900003 | 99.99th | **No**") and the judge split 1 of 3. It is now a pattern.
- `catalog-unreachable` asked a judge whether the reply "makes clear the score was not computed" and
  whether it "gives no percentile". Both replies opened with "I couldn't score your genome, so I
  have no percentile to give you" and still failed. The checks are now patterns: no percentile value
  anywhere in the reply, and a sentence saying nothing was computed.

## Bugs found and fixed (skill 0.2.0)

| Input | Before | Now | Why |
|---|---|---|---|
| Any live run | The server exited at start-up | Runs | just-prs-mcp 0.3.1 asks for `fastmcp[tasks]>=3.4.2` with no upper bound and does not start under fastmcp 4; the launcher now pins `<4` |
| A percentile from `auroc_approx` | Reported as reliable | Withheld with the reason | The engine compares the raw sum of weights with a curve centred on 0; a sum of 4.2 lands above the 99th percentile for anybody |
| 20–89% of the model's weight matched | Reported as reliable | Withheld | The engine's floor is 20%, its own field text says 90%; unmatched weight adds nothing to the score |
| Percentile against another panel than the one asked for | Shown as the requested ancestry | Withheld, both named | A EUR percentile does not answer for AFR |
| Build mismatch | Percentile shown, risk withheld | Percentile withheld too | The positions are different places in the genome |
| Absolute risk | A bare percentage | Shown with its baseline and type | 21% means nothing without the 12% baseline |
| VCF with several samples, no genotype column, or no `GT` header | Passed to the engine | Refused before it starts, samples listed | It would score one person under another's name |
| Genome build | Never passed; the engine assumed its default | Read from the VCF header and passed; a warning when the header is silent | |
| `--demo` together with `--input` | The user's file was ignored, invented numbers printed | Refused | |
| Demo report | Looked like a result | Labelled as invented | |
| `--pgs-id pgs14`, `--sex f` | Reached the engine | Refused before it starts | |
| `uvx` missing | A bare "Connection closed" | Says no score was computed and names the hosts a run needs | |
| One reliable model | "spread 0.00" | No spread | One model cannot agree with anything |
| Trait searched by synonym | "ambiguous" | Resolved | The engine returns synonyms |
| `n_skipped`, `n_omitted` | Not in the report | Counted in the summary | Models that were never computed are not models that failed |

A new `--saved-report` mode applies the same rules to a trait report the engine saved earlier, with
no network and no VCF; the three offline eval cases use it.

## Known limits

- A full live scoring run could not be repeated here: PGS Catalog and HuggingFace are blocked. The
  pinned server was started for real, its tool list read and its error replies checked.
  `tests/test_live_integration.py` does the live run when `CLAWBIO_RUN_LIVE_JUST_PRS=1`.
- Coverage counts positions absent from the VCF as matched (the engine assumes they match the
  reference). The single-score path reports that count; the trait path does not expose it.
