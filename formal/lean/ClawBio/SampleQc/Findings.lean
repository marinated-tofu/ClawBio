import ClawBio.SampleQc.Rules

/-!
# What sample-qc-triage does not keep

Three defects, recorded rather than patched: this directory verifies, it does
not change a skill's behaviour. Each is stated as a theorem that exhibits the
counterexample, so the record cannot go quiet. Each was also reproduced by
running the real code; the live reproductions are in
`skills/sample-qc-triage/tests/test_sample_qc_properties.py`, where they are
`xfail(strict=True)` so that a fix turns the suite red and sends someone back
here.
-/

namespace ClawBio.SampleQc

set_option maxRecDepth 1000000
set_option maxHeartbeats 2000000

/-! ## Finding 1. A zero median absolute deviation turns the read-depth check
into a raw read count

`_median_abs_deviation` ends in `or 1.0`, so when the true MAD is zero — which
happens whenever more than half the cohort shares a read count, the ordinary
case for a plate of samples sequenced to the same target — the divisor becomes
the literal 1.0. `total_reads` is in reads, so

    z_like = (read_median - total_reads) / 1.0

is the raw read *shortfall*, and the 2.5 threshold is crossed by any sample
three or more reads below the median, however large the read counts are.

Take the cohort `[9999997, 10000000, 10000000, 10000000]`. Its median is
10,000,000, its true MAD is 0, the substituted MAD is 1, and the first
sample's z-like score is 3,000,000. It is flagged `batch_shift` while the
report's own `read_depth_delta_pct` column for the same sample rounds to
-0.0%: the two halves of the report contradict each other.

The model carries the z-like score in tenths, so 3,000,000 is 30,000,000. -/
def degenerateMadZTenths : Int := (10000000 - 9999997) * 10

/-- The sample is flagged for a batch shift on a three-read difference. -/
theorem degenerateMadFlagsAnIdenticalSample :
    issues SexCheck.matched none (complexityMin + 1) (duplicateMax - 1)
      (contaminationMax - 1) (mappedDropMin + 1) (mitoMax - 1) degenerateMadZTenths
      = [Issue.batchShift] := by
  decide

/-- Three reads is the whole margin. A shortfall of two reads is a z-like
score of 2.0 and clears the check; three reads is 3.0 and does not. The
original statement here was "one read short is already an outlier", which
`decide` refuted: one read is a z-like score of 1.0. The statement is corrected
rather than the rule weakened -- the defect is the same either way, the exact
margin is three reads out of ten million. -/
theorem threeReadsShortIsAlreadyAnOutlier :
    (3 : Int) * 10 > zOutlierMax ∧ (2 : Int) * 10 ≤ zOutlierMax := by decide

/-! ## Finding 2. A metric read as `nan` produces a confident pass

`load_metrics` validates each required column with `float(raw[column])`, and
`float("nan")` succeeds, as do `float("inf")` and `float("-inf")`. Every test
in `analyze_records` compares a metric against a constant, and every IEEE
comparison against NaN is false, so a sample whose numeric metrics are all
`nan` raises no issue at all and is reported `pass` with `dominant_issue`
`none`.

An `Int` cannot be NaN, so the model cannot put NaN in a metric. What it can
do is say what NaN does to the arithmetic: it forces every comparison that
mentions the metric to be false. `issuesWithNumericsUnreadable` below is
`analyze_records` with exactly that substitution — the five numeric
comparisons gone, the string sex check and the optional-column fingerprint
check left standing, because neither touches a float. -/
def issuesWithNumericsUnreadable (sex : SexCheck) (fingerprint : Option Int) : List Issue :=
  (if sexMismatchFires sex then [Issue.sexMismatch] else [])
    ++ (if identityMismatchFires fingerprint then [Issue.identityMismatch] else [])

/-- A sample with no identity columns and every numeric metric unreadable is a
clean pass. -/
theorem unreadableNumericsPass :
    issuesWithNumericsUnreadable SexCheck.absent none = [] := by decide

/-- The substitution is faithful: forcing the numeric comparisons false gives
the same answer as a sample that sits on the clear side of every numeric
threshold. So "unreadable" and "perfect" are the same input as far as
`analyze_records` is concerned, which is the defect. -/
theorem unreadableLooksExactlyLikePerfect :
    sexValues.all (fun s =>
      fingerprintValues.all fun f =>
        issuesWithNumericsUnreadable s f
          == issues s f (complexityMin + 1) (duplicateMax - 1) (contaminationMax - 1)
               (mappedDropMin + 1) (mitoMax - 1) (-10)) = true := by
  decide

/-! ## Finding 3. Worsening one metric can delete an issue from the report

`mapping_drop` is appended only `if not issues`, so it exists only while
nothing else fired. Worsen any other metric and it is not superseded by a
worse finding, it disappears: the sample's mapping rate is unchanged and still
below 90%, but the report no longer says so and `issue_counts["mapping_drop"]`
no longer counts it.

This is the stronger form of the monotonicity rule in `Rules.lean`, stated
there and refuted here. The pass/flagged status is unaffected, so nothing is
waved through; what is lost is the reason, and the cohort-level tally of how
many samples have a mapping problem. -/
theorem worseningCanRemoveAnIssue :
    Inputs.all (fun s f cx d c mp mt z =>
      complexityValues.all fun v =>
        v > cx
          || (issues s f cx d c mp mt z).all fun j =>
               (issues s f v d c mp mt z).contains j) = false := by
  decide

/-- The smallest witness: `mapped_pct` 89.99% with everything else clear is
`mapping_drop`; drop `complexity_score` one step below 0.60 and the mapping
drop is gone from a report that still describes the same 89.99%. -/
theorem mappingDropVanishes :
    issues SexCheck.matched none (complexityMin + 1) (duplicateMax - 1)
        (contaminationMax - 1) (mappedDropMin - 1) (mitoMax - 1) (-10)
      = [Issue.mappingDrop]
    ∧ issues SexCheck.matched none (complexityMin - 1) (duplicateMax - 1)
        (contaminationMax - 1) (mappedDropMin - 1) (mitoMax - 1) (-10)
      = [Issue.lowComplexity] := by
  decide

end ClawBio.SampleQc
