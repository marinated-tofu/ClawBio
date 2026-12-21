import ClawBio.SampleQc.Triage

/-!
# The rules sample-qc-triage keeps

Each theorem here holds for every input in the space `Triage.lean` describes:
31,104 of them. These are not model checks. `decide` asks Lean's kernel to
evaluate the proposition, and what the kernel accepts is a proof term for
exactly the statement written down. No `native_decide`, so the compiler stays
out of the trusted base.

Three things keep that from being a hollow guarantee:

* `Triage.lean` is checked against the real Python for every one of these
  inputs by `tests/formal/test_sample_qc_conformance.py`, which builds a real
  six-sample cohort for each, so the subject of these proofs is the shipped
  behaviour and not a convenient idealisation.
* `inputCount` and `inputsComplete` pin the input space down, and
  `enumerationIsReal` refutes a claim that is false in exactly one corner of
  it, so a passing run cannot come from an enumeration that never ran.
* `Findings.lean` records the two rules the code does not keep, as theorems
  that exhibit the counterexample rather than as prose.

Out of scope: CSV parsing, the cohort summary, `read_depth_delta_pct`, the
markdown and CSV writers, and the reproducibility bundle. The model works on
one sample's metrics, so it says nothing about those, and nothing about
values a `Float` can take that an `Int` cannot — NaN and the infinities. Those
are hunted on the real code in
`skills/sample-qc-triage/tests/test_sample_qc_properties.py`.
-/

namespace ClawBio.SampleQc

set_option maxRecDepth 1000000
set_option maxHeartbeats 2000000

/-! ## The input space -/

theorem inputCount : Inputs.count = 31104 := by decide

/-- The space is every combination of the listed values. Stated so that
narrowing it to make a rule pass would have to break this first. -/
theorem inputsComplete :
    Inputs.count =
      sexValues.length * fingerprintValues.length * complexityValues.length
        * duplicateValues.length * contaminationValues.length * mappedValues.length
        * mitoValues.length * zValues.length := by
  decide

/-- The enumeration really runs. `Inputs.all` ends in a single `true` whether
it visited 31,104 inputs or none of them, so this asserts something that is
false in exactly one corner of the space — every metric at its worst enumerated
value at once — and requires the kernel to reach that corner to refute it. The
same trick as the canary models in `formal/README.md`. -/
theorem enumerationIsReal :
    Inputs.all (fun s f cx d c mp mt z =>
      !(s == SexCheck.mismatched && f == some (fingerprintMin - 1)
        && cx == complexityMin - 1 && d == duplicateMax + 1 && c == contaminationMax + 1
        && mp == mappedBatchMin - 1 && mt == mitoMax + 1 && z == zOutlierMax + 1)) = false := by
  decide

/-! ## 1. The verdict is monotone in each metric

**A sample that is worse on one metric and identical on the rest is never
triaged as healthier.** `healthRank` is 1 for `pass` and 0 for `flagged`, so
"never healthier" is `≤`. "Worse" is lower for `complexity_score`,
`mapped_pct` and `fingerprint_match_pct`, higher for `duplicate_pct`,
`contamination_pct`, `mitochondrial_pct` and the read-depth z-like score, and
`mismatched` for the sex check. An absent `fingerprint_match_pct` is not
comparable with a present one, so those pairs are excluded rather than
assumed.

A stronger form of this rule -- *worsening a metric never removes an issue
from the list* -- was stated first and does not hold. `Findings.lean` proves
its negation; it is not weakened here, it is recorded there.

Each metric gets its own theorem, because one theorem over all eight at once
exhausts the memory of a 16 GB machine; together they are the single rule
above. -/

/-- Lower `complexity_score` is never healthier. -/
theorem worseComplexityIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      complexityValues.all fun v =>
        v > cx || healthRank s f v d c mp mt z ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- Higher `duplicate_pct` is never healthier. -/
theorem worseDuplicateIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      duplicateValues.all fun v =>
        v < d || healthRank s f cx v c mp mt z ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- Higher `contamination_pct` is never healthier. -/
theorem worseContaminationIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      contaminationValues.all fun v =>
        v < c || healthRank s f cx d v mp mt z ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- Lower `mapped_pct` is never healthier. This is the one with two thresholds
and the fallback hanging off it, so it is the one most likely to break. -/
theorem worseMappedIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      mappedValues.all fun v =>
        v > mp || healthRank s f cx d c v mt z ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- Higher `mitochondrial_pct` is never healthier. -/
theorem worseMitoIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      mitoValues.all fun v =>
        v < mt || healthRank s f cx d c mp v z ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- A bigger read-depth shortfall is never healthier. -/
theorem worseReadDepthIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      zValues.all fun v =>
        v < z || healthRank s f cx d c mp mt v ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-- Lower `fingerprint_match_pct` is never healthier. An absent value is not
comparable with a present one, so those pairs are excluded rather than
assumed either way. -/
theorem worseFingerprintIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      fingerprintValues.all fun v =>
        match v, f with
        | some a, some b => a > b || healthRank s (some a) cx d c mp mt z ≤ healthRank s f cx d c mp mt z
        | _, _ => true) = true := by
  decide

/-- A sex mismatch is never healthier than any other outcome of that check. -/
theorem sexMismatchIsNeverHealthier :
    Inputs.all (fun s f cx d c mp mt z =>
      healthRank SexCheck.mismatched f cx d c mp mt z
        ≤ healthRank s f cx d c mp mt z) = true := by
  decide

/-! ## 2. Every threshold lands on the documented side

SKILL.md states all eight tests as strict inequalities: `fingerprint_match_pct
< 95`, `complexity_score < 0.60`, `duplicate_pct > 35`, `contamination_pct >
5`, `mapped_pct < 80`, `mitochondrial_pct > 15`, the MAD score `> 2.5`, and
the fallback `mapped_pct < 90`. So a metric sitting *exactly* on its threshold
raises nothing, and one step past it raises exactly the issue that threshold
governs. This is where `>=` versus `>` bugs live, so each is checked at the
boundary and at the first value past it, against a sample that is clear of
every other threshold. -/

private def hSex : SexCheck := SexCheck.matched
private def hFp : Option Int := some (fingerprintMin + 1)
private def hCx : Int := complexityMin + 1
private def hDup : Int := duplicateMax - 1
private def hCon : Int := contaminationMax - 1
private def hMap : Int := mappedDropMin + 1
private def hMit : Int := mitoMax - 1
private def hZ : Int := -10

theorem thresholdsLandOnTheDocumentedSide :
    -- The baseline raises nothing.
    issues hSex hFp hCx hDup hCon hMap hMit hZ = []
    -- complexity_score < 0.60
    ∧ issues hSex hFp complexityMin hDup hCon hMap hMit hZ = []
    ∧ issues hSex hFp (complexityMin - 1) hDup hCon hMap hMit hZ = [Issue.lowComplexity]
    -- duplicate_pct > 35
    ∧ issues hSex hFp hCx duplicateMax hCon hMap hMit hZ = []
    ∧ issues hSex hFp hCx (duplicateMax + 1) hCon hMap hMit hZ = [Issue.lowComplexity]
    -- contamination_pct > 5
    ∧ issues hSex hFp hCx hDup contaminationMax hMap hMit hZ = []
    ∧ issues hSex hFp hCx hDup (contaminationMax + 1) hMap hMit hZ = [Issue.contamination]
    -- mitochondrial_pct > 15
    ∧ issues hSex hFp hCx hDup hCon hMap mitoMax hZ = []
    ∧ issues hSex hFp hCx hDup hCon hMap (mitoMax + 1) hZ = [Issue.batchShift]
    -- the read-depth MAD score > 2.5
    ∧ issues hSex hFp hCx hDup hCon hMap hMit zOutlierMax = []
    ∧ issues hSex hFp hCx hDup hCon hMap hMit (zOutlierMax + 1) = [Issue.batchShift]
    -- fingerprint_match_pct < 95
    ∧ issues hSex (some fingerprintMin) hCx hDup hCon hMap hMit hZ = []
    ∧ issues hSex (some (fingerprintMin - 1)) hCx hDup hCon hMap hMit hZ = [Issue.identityMismatch]
    -- mapped_pct < 90, the fallback
    ∧ issues hSex hFp hCx hDup hCon mappedDropMin hMit hZ = []
    ∧ issues hSex hFp hCx hDup hCon (mappedDropMin - 1) hMit hZ = [Issue.mappingDrop]
    -- mapped_pct < 80. At exactly 80.00% the batch-shift test is false and the
    -- fallback takes over, so the issue changes rather than disappearing.
    ∧ issues hSex hFp hCx hDup hCon mappedBatchMin hMit hZ = [Issue.mappingDrop]
    ∧ issues hSex hFp hCx hDup hCon (mappedBatchMin - 1) hMit hZ = [Issue.batchShift] := by
  decide

/-! ## 3. The highest-priority issue decides

The skill does not combine issues by severity; `dominant_issue` is
`issues[0]`, and `analyze_records` appends them in the fixed order SKILL.md's
"Algorithm / Methodology" lists. So the rule worth proving is that the
reported dominant issue is the lowest-ranked one present — the list is never
built out of order, and the report never names the second-worst thing it
found. -/
theorem dominantIsTheHighestPriorityIssue :
    Inputs.all (fun s f cx d c mp mt z =>
      match dominant s f cx d c mp mt z with
      | some k => (issues s f cx d c mp mt z).all fun j => issueRank k ≤ issueRank j
      | none => (issues s f cx d c mp mt z).isEmpty) = true := by
  decide

/-- `mapping_drop` is the fallback, so it is never reported next to anything
else. If it is present it is the only issue. -/
theorem mappingDropIsNeverAccompanied :
    Inputs.all (fun s f cx d c mp mt z =>
      !((issues s f cx d c mp mt z).contains Issue.mappingDrop)
        || issues s f cx d c mp mt z == [Issue.mappingDrop]) = true := by
  decide

/-! ## 4. A pass means every documented threshold was met -/

/-- No sample is reported as passing while one of the six documented tests
fired. The contrapositive is the one that matters operationally: nothing is
waved through on a metric nobody looked at. -/
theorem passMeansEveryThresholdMet :
    Inputs.all (fun s f cx d c mp mt z =>
      status s f cx d c mp mt z != Status.pass
        || (!sexMismatchFires s && !identityMismatchFires f
            && !lowComplexityFires cx d && !contaminationFires c
            && !batchShiftFires z mp mt && !(mp < mappedDropMin))) = true := by
  decide

/-- The two verdicts are exactly "some issue" and "no issue"; nothing can be
flagged with an empty issue list, which would print a status with no reason
beside it. -/
theorem flaggedIffSomeIssue :
    Inputs.all (fun s f cx d c mp mt z =>
      (status s f cx d c mp mt z == Status.flagged)
        == !(issues s f cx d c mp mt z).isEmpty) = true := by
  decide

/-! ## 5. A missing metric never produces a confident pass

`fingerprint_match_pct` is the only metric that can legitimately be absent:
the schema check in `load_metrics` requires the other seven. When it is
absent, `identity_mismatch` is never raised, so a `pass` on such a sample is
"no issue found" and not "identity confirmed" — the report leaves the
fingerprint column blank, which is what says so.

The sharper version of this rule — *a required metric that could not be read
never produces a confident pass* — is the one that fails on the real code,
because `float("nan")` succeeds in `load_metrics` and every IEEE comparison
against NaN is false. An `Int` cannot be NaN, so the model cannot state that
case directly; `Findings.lean` models it by forcing the numeric comparisons
false, and the live reproduction is in the skill's property tests. -/
theorem absentFingerprintNeverClaimsIdentityWasChecked :
    Inputs.all (fun s f cx d c mp mt z =>
      f != none || !((issues s f cx d c mp mt z).contains Issue.identityMismatch)) = true := by
  decide

end ClawBio.SampleQc
