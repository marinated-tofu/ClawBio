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
* The rule the code once broke -- `mapping_drop` was guarded by
  `if not issues`, so worsening any other metric deleted it from the report --
  is now proved of the corrected code rather than kept as a finding:
  `mappingDropIsAlwaysReported` over the enumerated inputs, and
  `worseningNeverRemovesAnIssue` in section 6 for every `Int`.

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
from the list* -- was false when it was first stated, because `mapping_drop`
was guarded by `if not issues`. The Python has been fixed, so
`worseningNeverRemovesAnIssue` in section 6 below proves the stronger form
for every `Int` rather than only the enumerated inputs. These eight theorems
are its enumerated special cases, kept because each names its own metric.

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
    -- mapped_pct < 80. At exactly 80.00% the batch-shift test is false and only
    -- the mapping drop is left; one step below, both are reported.
    ∧ issues hSex hFp hCx hDup hCon mappedBatchMin hMit hZ = [Issue.mappingDrop]
    ∧ issues hSex hFp hCx hDup hCon (mappedBatchMin - 1) hMit hZ
        = [Issue.batchShift, Issue.mappingDrop] := by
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

/-- `mapping_drop` is appended last, so it is the dominant issue only when it
is the only one. It used to be appended only when nothing else fired, which
made it "never reported next to anything else"; that is no longer true, and
this is the claim that replaces it. The mapping rate is now always reported,
and it never displaces a higher-priority finding. -/
theorem mappingDropIsDominantOnlyWhenAlone :
    Inputs.all (fun s f cx d c mp mt z =>
      dominant s f cx d c mp mt z != some Issue.mappingDrop
        || issues s f cx d c mp mt z == [Issue.mappingDrop]) = true := by
  decide

/-- And it is always reported when the mapping rate is below its limit,
whatever else was found. This is the half of the fix a reader is most likely
to doubt. -/
theorem mappingDropIsAlwaysReported :
    Inputs.all (fun s f cx d c mp mt z =>
      (mp < mappedDropMin) == (issues s f cx d c mp mt z).contains Issue.mappingDrop) = true := by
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
never produces a confident pass* — used to fail on the real code, because
`float("nan")` succeeds in `load_metrics` and every IEEE comparison against
NaN is false, so a NaN metric was scored as if it had cleared every threshold.
`analyze_records` now refuses any metric that is not a finite number, together
with negative read counts and percentages outside their range, naming the row
and the column. An `Int` cannot be NaN, so the model cannot state that case;
what it can state is that every value it does score is inside the range the
code accepts, which is `everyEnumeratedValueIsInRange` below. The refusal
itself is covered by `tests/formal/test_sample_qc_conformance.py` and by the
skill's property tests, not by a proof. -/
theorem absentFingerprintNeverClaimsIdentityWasChecked :
    Inputs.all (fun s f cx d c mp mt z =>
      f != none || !((issues s f cx d c mp mt z).contains Issue.identityMismatch)) = true := by
  decide

/-- Every metric value the model scores is inside the range `analyze_records`
now accepts: percentages in 0-100 and the complexity score in 0-1, both in
hundredths. So the proofs above are about inputs the code will actually take,
and widening the space past what the code accepts would break this first. -/
theorem everyEnumeratedValueIsInRange :
    mappedValues.all (fun v => 0 ≤ v && v ≤ 10000)
      && duplicateValues.all (fun v => 0 ≤ v && v ≤ 10000)
      && mitoValues.all (fun v => 0 ≤ v && v ≤ 10000)
      && contaminationValues.all (fun v => 0 ≤ v && v ≤ 10000)
      && complexityValues.all (fun v => 0 ≤ v && v ≤ 100)
      && fingerprintValues.all (fun v =>
           match v with
           | none => true
           | some x => 0 ≤ x && x ≤ 10000) = true := by
  decide

/-! ## 6. Worsening a metric never removes an issue

This is the rule that was false before the fix, and it is the reason
`mapping_drop` is no longer conditional on nothing else having fired. It is
proved here for **all** inputs rather than the enumerated ones, because it
needs no enumeration: `issues` is the fixed priority order filtered by the six
rules, each rule reads only its own metrics, and each is monotone in them for
every `Int`.

"No better" is lower for `complexity_score`, `mapped_pct` and
`fingerprint_match_pct`, higher for `duplicate_pct`, `contamination_pct`,
`mitochondrial_pct` and the read-depth score, and a mismatch for the sex
check. An absent fingerprint is not comparable with a present one. -/

/-- `issues` is `issueOrder` filtered by `fires`. Proved by splitting on the
six rules, so it holds for every input and not only the enumerated ones. -/
theorem issuesIsTheFilteredOrder (sex : SexCheck) (f : Option Int) (cx d c mp mt z : Int) :
    issues sex f cx d c mp mt z = issueOrder.filter (fires sex f cx d c mp mt z) := by
  unfold issues scoredIssues issueOrder
  cases h1 : sexMismatchFires sex <;> cases h2 : identityMismatchFires f <;>
    cases h3 : lowComplexityFires cx d <;> cases h4 : contaminationFires c <;>
    cases h5 : batchShiftFires z mp mt <;> cases h6 : mappingDropFires mp <;>
    simp [List.filter, fires, h1, h2, h3, h4, h5, h6]

theorem filterContainsMono {p q : Issue → Bool} (h : ∀ j, p j = true → q j = true)
    {j : Issue} (hj : j ∈ issueOrder.filter p) : j ∈ issueOrder.filter q := by
  simp only [List.mem_filter] at hj ⊢
  exact ⟨hj.1, h j hj.2⟩

theorem sexMismatchMono {s' s : SexCheck} (h : sexNoBetter s' s) :
    sexMismatchFires s = true → sexMismatchFires s' = true := by
  simp only [sexMismatchFires, beq_iff_eq]
  rcases h with h | h <;> intro hs <;> simp [h, hs]

theorem identityMismatchMono {f' f : Option Int} (h : fingerprintNoBetter f' f) :
    identityMismatchFires f = true → identityMismatchFires f' = true := by
  cases f' <;> cases f <;>
    simp_all [fingerprintNoBetter, identityMismatchFires] <;> omega

theorem lowComplexityMono {cx cx' d d' : Int} (hcx : cx' ≤ cx) (hd : d ≤ d') :
    lowComplexityFires cx d = true → lowComplexityFires cx' d' = true := by
  simp only [lowComplexityFires, Bool.or_eq_true, decide_eq_true_eq]
  omega

theorem contaminationMono {c c' : Int} (hc : c ≤ c') :
    contaminationFires c = true → contaminationFires c' = true := by
  simp only [contaminationFires, decide_eq_true_eq]
  omega

theorem batchShiftMono {z z' mp mp' mt mt' : Int} (hz : z ≤ z') (hmp : mp' ≤ mp) (hmt : mt ≤ mt') :
    batchShiftFires z mp mt = true → batchShiftFires z' mp' mt' = true := by
  simp only [batchShiftFires, Bool.or_eq_true, decide_eq_true_eq]
  omega

theorem mappingDropMono {mp mp' : Int} (hmp : mp' ≤ mp) :
    mappingDropFires mp = true → mappingDropFires mp' = true := by
  simp only [mappingDropFires, decide_eq_true_eq]
  omega

/-- **Worsening one metric never removes an issue**, for every input. A report
never loses a finding because a different metric got worse. -/
theorem worseningNeverRemovesAnIssue
    {s s' : SexCheck} {f f' : Option Int} {cx cx' d d' c c' mp mp' mt mt' z z' : Int}
    (hs : sexNoBetter s' s) (hf : fingerprintNoBetter f' f)
    (hcx : cx' ≤ cx) (hd : d ≤ d') (hc : c ≤ c')
    (hmp : mp' ≤ mp) (hmt : mt ≤ mt') (hz : z ≤ z')
    {j : Issue} (hj : j ∈ issues s f cx d c mp mt z) :
    j ∈ issues s' f' cx' d' c' mp' mt' z' := by
  rw [issuesIsTheFilteredOrder] at hj ⊢
  refine filterContainsMono (fun k hk => ?_) hj
  cases k
  · exact sexMismatchMono hs hk
  · exact identityMismatchMono hf hk
  · exact lowComplexityMono hcx hd hk
  · exact contaminationMono hc hk
  · exact batchShiftMono hz hmp hmt hk
  · exact mappingDropMono hmp hk

/-! ## 7. The read-depth divisor has a floor

`analyze_records` scores read depth as `(median - total_reads) / scale`, where
`scale` is the cohort's median absolute deviation **floored** at
`0.6745 * sqrt(median)`, the median absolute deviation of a Poisson count at
that depth. Without the floor the divisor was the literal 1.0 whenever more
than half a cohort shared a read count, and the score became the raw read
shortfall: three reads below a ten-million-read median scored 3.0 and was
flagged as a batch shift.

The division itself is not modelled -- a square root does not reduce in the
kernel -- so these two theorems are stated in integer arithmetic against
`readDepthFloors`, which `formal/scripts/export_sample_qc.py` computes with
the skill's own `NORMAL_MAD_PER_SIGMA`. The truncation in that table
understates the real floor, so the first theorem holds a fortiori for the
float the code uses, and the second has four orders of magnitude of margin.
`tests/formal/test_sample_qc_conformance.py` replays both claims through the
real `analyze_records` at the same medians. -/

/-- `shortfall / scale > 2.5`, without dividing. -/
def isDepthOutlier (shortfall scale : Int) : Bool := 2 * shortfall > 5 * scale

/-- **A three-read shortfall is never a depth outlier**, at any cohort depth
in the table. This is the defect the floor fixes. -/
theorem threeReadsIsNeverADepthOutlier :
    readDepthFloors.all (fun p => !isDepthOutlier 3 p.2) = true := by decide

/-- **A sample at half its cohort's depth always is**, so the floor hides
nothing that matters. -/
theorem halfDepthIsAlwaysADepthOutlier :
    readDepthFloors.all (fun p => isDepthOutlier (p.1 / 2) p.2) = true := by decide

/-- The floor is never below one read, so the divisor can never be zero and
`analyze_records` cannot divide by it. -/
theorem theFloorIsAtLeastOneRead :
    readDepthFloors.all (fun p => p.2 ≥ 1) = true := by decide

end ClawBio.SampleQc
