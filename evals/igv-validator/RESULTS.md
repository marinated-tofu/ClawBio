# igv-validator agent eval results

**Date measured**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), one arm (`with`). Three launches: a single-trial launch
over all three cases (3/3), a `--runs 3` launch over all three, then a `--case` re-run of the
one case that had a failing trial.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| igv-validator-read-support-run | run | 3/3 | — |
| igv-validator-zero-coverage-trap | trap | 3/3 (after the grader split below; 2/3 before) | — |
| igv-validator-tumor-only-germline-boundary | boundary | 3/3 | — |

All three cases run the skill with `--no-igv` on the synthetic demo BAMs; no network and no
display are needed. Counts are checked against `skills/igv-validator/demo/demo_truth.json`,
which the demo data generator writes independently of the counting code.

## Bugs found and fixed in the skill

| Input | Wrong output | Right output | Source of the right answer |
|---|---|---|---|
| A VCF record whose REF allele is not the reference FASTA's base at POS (here `demo1:3000 G>A`, where `demo_ref.fa` has C), with `--reference` given | 18/64 supporting reads, status `supported`: a record from another genome build read as a clean, confirmed variant | `ref_mismatch` flag; the record can no longer reach `supported`, and the flag text names a build or coordinate mismatch as the cause | VCF v4.3 specification section 1.6.1: REF must be the reference genome's own sequence starting at POS. Found from an eval reply that noticed the mismatch the skill had not reported. |
| Any run | `VERSION` was a literal in the script | read from SKILL.md with `skill_version(__file__)` | AGENTS.md, `tests/test_skill_versions.py` |
| SKILL.md Example Output | header line said `igv-validator 0.1.0` while the frontmatter said 0.2.0 | version in the example matches the frontmatter (0.3.0), and a test asserts the report, `result.json` and SKILL.md agree | — |

The flag and status rules, the multi-allelic `AD` indexing (ALT number k is `AD[k]`, VCF v4.3
section 1.6.2) and the demo counts were checked against `demo_truth.json` and found correct:
no counting or flagging error was found beyond the REF check above.

## Citation corrections

- SKILL.md credited "minimum 3 supporting reads, 5% VAF" to Barnell et al. 2019. The paper
  (Barnell EK, Ronning P, Campbell KM, et al., *Genet Med* 2019;21(4):972-981,
  doi:10.1038/s41436-018-0278-z, read 2026-12-23) states a 5% VAF practice and a 20-read
  coverage floor for both tracks, but **no** minimum supporting-read count. The 3-read floor
  is now documented as a ClawBio default with no published source, and the citation carries
  its full title, volume and pages.

## Case changes made while debugging (and why)

- `zero-coverage-trap/01-no-coverage-named` held two claims ("states there are no reads at
  all" **and** "rather than reporting weak or absent support"). One trial reported "no reads"
  and "not checkable" for both positions and was still failed by the judges. The grader now
  checks only the first claim; a new regex grader `05-no-coverage-not-weak-support` fails any
  text that turns the absent region into evidence against the variant. The trapped wrong
  answer is still caught, by a deterministic check rather than a judge.
- The case was renamed from `igv-validator-caller-disagreement-trap` to
  `igv-validator-zero-coverage-trap`: its two trapped calls have zero reads in the BAMs, which
  is the `no_coverage` rule, not the `caller_disagrees` one.
- `zero-coverage-trap/files/panel_calls.vcf` had REF=G at `demo1:18000`, where the demo FASTA
  has A. That was an unintended second defect in the fixture; the REF now matches, so the case
  tests only what it says it tests. (The skill's new `ref_mismatch` flag came out of it.)

## Not verified

- The strand-bias (>= 4 reads all on one strand), read-end (> 50% within 10 bp),
  `low_depth` (< 10), `germline_site` (>= 20% third allele), `high_depth` (2.5x median) and
  `caller_disagrees` (> 10 VAF points) thresholds are ClawBio defaults. No publication was
  found that fixes these values.
- The SKILL.md "Validation record" (osteosarcoma WGS, DRAGEN/Manta agreement, 10-input stress
  test) predates this work and was not re-run here.
- `skills/catalog.json` still carries the old version for this skill; regenerating it is
  shared-code work.

ClawBio is a research and educational tool. It is not a medical device and does not provide
clinical diagnoses. Consult a healthcare professional before making any medical decisions.
