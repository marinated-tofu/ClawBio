# profile-report: agent eval results

Date: 2026-12-23. 3 trials per case. All profiles are synthetic.

| Case | Passed trials | What still fails and why |
|---|---:|---|
| profile-report-one-document | 3/3 | |
| profile-report-stent-medicine | 3/3 | |
| profile-report-two-people | 3/3 | |
| profile-report-98th-percentile | 3/3 | |

Two launches: 4 of 4 with 1 trial, then 12 of 12 with 3 trials.

## Bugs found and fixed

The first five came from real `full-profile` output. The bundled demo hid them.

| Input | Was | Now | Source |
|---|---|---|---|
| 59 drugs, 17 without a usable genotype | Those 17, clopidogrel among them, were left out | Own table, and counted in the summary | The input |
| 2 of 12 nutrition domains scored | "12 domains assessed" | "2 of 12 domains scored (3 of 28 SNPs on this file)" | The input |
| Comparison over 14 SNPs | "Overlapping SNPs: 0" | 14 | The input `summary` |
| Ancestry estimate refused | Not mentioned | "Not estimated", with the reason | The input |
| No drug counts stored | "0 drugs to avoid" | Counted from the lists, or "unknown" | |
| Result from another genotype file | Merged without a word | Warning at the top, in the summary and in `result.json` | `input_checksum` |
| Demo panel at the 98th percentile | "Elevated Atrial fibrillation risk" | "illustrative percentile (98th)" | PGS Reporting Standards, Wand 2021 |
| Fourth trait at the 99th percentile | Hidden behind "+1 more" | Every trait listed | |
| Percentile 73, 99.7, NaN | "73th", "100th", "nanth" | "73rd", "99th", no percentile | |
| Skill run marked as failed | Counted as completed | "the run failed" | |
| Broken JSON, or a genotype file | Traceback | One-line error, exit code 1 | |
| `run profile --input profile.json` | Unknown argument | Works | |
| Demo profile | Not labelled, held a home-folder path, and two SNP positions were swapped | Labelled synthetic, cleaned, corrected | dbSNP rs12248560, rs28399504 |

One existing test expected "Elevated risk" for a demo panel. It was changed, because the same section says those panels
must not be read as a published result.

## Still open

- `clawbio.py run profile --profile p.json` fails: the runner passes the genotype file, not the profile. The fix belongs
  in `clawbio/cli.py`. SKILL.md gives the form that works.
- No case uses real polygenic scores: `prs` could not run on the 23-SNP file used for the fixture.
