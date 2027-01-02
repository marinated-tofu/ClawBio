# Read-only audit: skills that compute a number, then band, rank or judge it

This was a read-only audit of fourteen skills that compute a number and then band, rank
or judge it: every row was reproduced by running the real code when the audit was
written, and the audit itself changed nothing in `skills/`.

Most of the findings have since been fixed. The **Status** column says where each one
stands as of 2027-01-02, and where it is Fixed it names the function, guard or test that
now prevents it. Status was established by re-running each finding's reproduction against
the code as it stands — the shipped demo, or the same synthetic input the Evidence column
describes — never from a commit message, a comment or this document. The finding that
still needs a person is listed under the table.

Patterns are the six used throughout `formal/README.md`: (1) a signal credited that
should not count, (2) a headline published on evidence that cannot support it, (3) one piece of evidence
standing in for another, (4) the wrong field read for the right question, (5) a missing
input assumed rather than refused, (6) a non-finite or absent number flowing into a result.

| # | Skill | Pattern | Severity | What it says | What it should say | Evidence | Status |
|---|-------|---------|----------|--------------|--------------------|----------|--------|
| 1 | organ-aging-studio | 2 | High | On the shipped demo: `Immune 57.7 / 66.0 / -8.3 / 0 of 124` and `Organismal 57.1 / 66.0 / -8.9 / 0 of 2347`. Zero measured proteins, and the age printed is the model intercept exactly | No prediction and no delta when no protein of that clock is present. `is_partial_prediction` is already computed and never reaches the report | Live, shipped demo | Fixed — the empty-contributions return in `compute_organ_age` publishes no age or delta; test `test_report_withholds_the_age_of_an_unmeasured_organ_and_marks_partial_ones` |
| 2 | proteomics-clock | 2 | High | A Conventional biological age of 56.80 resting on about 2 of 2,892 proteins, printed beside "2890 missing" with no denominator. SKILL.md says the skill reports a coverage percentage | Coverage as present of total per organ, and a prediction far below the model's requirement withheld or marked uninterpretable | Live, shipped demo, real published coefficients | Fixed — `organ_coverage` prints present-of-total per organ in both report tables, and a zero-coverage clock publishes nothing (`prediction_published`) |
| 3 | target-validation-scorer | 2 | High | `Raw score 20/100, Decision NO_GO` for TGFBR1 while printing the other four dimensions as `N/A`. Four unqueried dimensions acted as zeros against a fixed denominator of 100 | A tier over the dimensions actually present, with that denominator stated, or no tier. The skill's own safety rule says missing data is not zero evidence | Synthetic; the state is one SKILL.md anticipates | Fixed — `coverage_of` and `decide_with_coverage` state the denominator the score rests on and withhold the tier |
| 4 | drug-repurposing-screen | 6 | Medium | `result.json` carries 170 bare `NaN` tokens, so `JSON.parse` and any RFC 8259 reader rejects the documented machine-readable output. The root cause is not `clawbio/common/report.py`, which coerces non-finite numbers already: the skill writes this file itself with a plain `json.dumps` | `null`, via the shared `json_safe` and `allow_nan=False` | Live, shipped demo | Fixed — `drug_repurposing_screen.py` routes the payload through `clawbio.common.report.json_safe` and writes with `allow_nan=False`; test `test_result_json_is_readable_outside_python` parses the demo's output with `parse_constant` set to fail |
| 5 | fine-mapping | 2 | Medium | Two rows with blank standard errors are dropped with a warning on stderr only; `report.md` says "Variants analysed: 198" and reports a credible set at `coverage=100.0%` having silently removed the strongest signal in the file | Record input count, dropped count and the dropped ids in the report and the JSON, so credible-set coverage cannot be read as coverage of the submitted locus | Synthetic; blank SE rows are routine | Fixed — the `input_audit` recorded by `load_sumstats` puts submitted, dropped and the dropped ids in report.md and the JSON |
| 6 | proteomics-clock | 2 | Medium | One blank NPX cell drops a sample entirely: the table reads N=19 with no mention, "Missing Proteins" lists none, and "Input Sanity" reports no issue | Name the samples missing inputs per organ, or impute explicitly and say so | Synthetic; blank cells are routine in Olink exports | Fixed — `samples_missing_inputs` names the sample and the blank protein under "Samples Without a Prediction" |
| 7 | drug-repurposing-screen | 1 | Medium | Ranked rows carry `selectivity_class nan` and a numeric priority, because two of the five evidence axes are `fillna`'d to their worst value for compounds where they were never measured | Leave unmeasured compounds out of the ranking or mark the rank as resting on three of five axes; never print `nan` as a class label | Live, shipped demo | Fixed — `score_priority` relabels an unmeasured class `not_measured` and publishes `axes_measured` / `axes_unmeasured` |
| 8 | proteomics-clock | 1 | Low | One `inf` NPX value is published as a biological age of `inf` | Refuse a non-finite NPX value, naming the sample and the protein | Synthetic | Fixed — `assert_finite_npx` refuses the value, naming sample and protein, and exits 1 |
| 9 | target-validation-scorer | 1 | Low | A `NaN` evidence score yields `0/20 (low)` and the affirmative claim "Weak evidence in: disease association" | Non-finite evidence is missing, never a scored zero | Synthetic | Fixed — `_number` returns `None` for a non-finite value and `_unmeasured` records it as missing |
| 10 | target-validation-scorer | 5 | Low | A numeric field given as a string raises a `TypeError` traceback | Named input error identifying the field and the value | Synthetic | Fixed — `InputFieldError` names the field and the value, and the run exits 2 |
| 11 | wgs-prs, via `clawbio/common/vcf_qc.py` | 1 | Low | `Ti/Tv ratio too low: 1.800 < 1.8` — the band is read off the unrounded value and printed at three decimals, so the message contradicts itself | Print the value the comparison used | Synthetic | Fixed — `_as_compared` in `clawbio/common/vcf_qc.py`; test `test_low_titv_message_prints_the_value_the_comparison_used` |
| 12 | prs-applicability-gate | 1 | Low | `G5 SCOREABILITY ... fail -> ABSTAIN, r = 0.900, r_min 0.9` — the trace's own figures imply it passed | Print enough precision for the trace to be reproducible from its own numbers | Synthetic | Fixed — `_as_compared` in `prs_applicability_gate.py`; test `test_g5_detail_prints_the_r_the_comparison_used` |

## Still open (2027-01-02)

None. All twelve findings in this table are Fixed, and nothing in it is unverifiable
here: every reproduction is a shipped demo or a synthetic input that runs in this
container.

Finding 4 was the last to close. Its stated root cause had moved by the time it was
re-checked: `clawbio/common/report.py` already coerced non-finite numbers to `null`, but
this skill never called the shared writer and wrote `result.json` itself. The count was
170 bare `NaN` tokens, not the 187 recorded when the audit was written.

## Checked and found clean

- **prs-abstain**: demo matches SKILL.md; a non-finite PC coordinate is correctly refused as unplaceable.
- **wgs-prs over gwas-prs partial coverage**: 3 of 8 variants refused with the overlap named; 6 of 8 releases a percentile re-based on scored variants only and says how many are behind it. The post-fix behaviour is right. One cosmetic point: `bridge_report.md` inlines only the first ~41 lines of the PRS report, which cuts the reference-population line and the limitations, leaving a bare percentile as the last thing a reader sees.
- **mendelian-randomisation**: with two or three instruments it computes IVW alone and says the estimate is not corroborated.
- **omics-target-evidence-mapper**: with three sources blocked by the network, each is reported unavailable and not assessed.
- **pathway-enricher**: a failed database reads "These results are missing, not empty."

## Code readings, not findings

- **methylation-clock** cannot run here (`pyaging` absent, weights network-blocked); its `--demo` exits 1 with a traceback naming the fix. Reading only, it prints per-clock missing counts with no denominator and applies no coverage floor — the same shape as finding 2.
- **claw-amplicon-qc** needs `Rscript`, absent. Reading only, it compares retention unrounded and prints at two decimals — the same shape as finding 11.
- **busco-assessor** reconstructs the count column as `round(pct * n / 100)` rather than reading BUSCO's own count lines, which can disagree by a few orthologs on a real run.
- **drug-repurposing-screen** ties at several ranks and sorts with pandas' default unstable quicksort with no documented tie-break. Reversing the metadata row order did not change the published order, so order dependence was not demonstrated.
