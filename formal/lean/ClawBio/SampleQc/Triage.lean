import ClawBio.SampleQc.Thresholds

/-!
# sample-qc-triage's per-sample triage, in Lean

A mirror of how `analyze_records` in
`skills/sample-qc-triage/sample_qc_triage.py` turns one sample's QC metrics
into a list of issues, a dominant issue and a pass/flagged status.

This is the scoring layer only. CSV parsing, schema validation, the cohort
summary, the markdown and CSV rendering and the reproducibility bundle are
outside it and are covered by the skill's own tests.
`tests/formal/test_sample_qc_conformance.py` builds a real six-sample cohort
for every input here and checks the real `analyze_records` agrees.

## Units

Every metric is an `Int` in hundredths of its natural unit: `mapped_pct`
80.00% is `8000`, `complexity_score` 0.60 is `60`. The one derived quantity,
the read-depth median-absolute-deviation z-like score
`(median - total_reads) / mad`, is in tenths, so 2.5 is `25`. Nothing is a
`Float`: the monotonicity theorems in `Rules.lean` are about an order, and
floating point would make them about the wrong one. The thresholds themselves
are generated from the Python by `formal/scripts/export_sample_qc.py` rather
than retyped.

## Why the enumerated space is the whole space

Every test in `analyze_records` is a single comparison of one metric against
one constant, so each metric enters the verdict only through a step function
of itself. A step function cannot change between two neighbouring boundaries,
so enumerating each threshold's exact value plus one step either side covers
every value the metric can take: any other value sits on the same side of
every threshold as one of the enumerated ones, and therefore produces the same
verdict. `inputCount` and `inputsComplete` in `Rules.lean` pin that space
down.

The read-depth score is the one quantity that is not read straight off the
row. `zValues` reaches down only to -1.0 because the conformance cohort can
only realise a z-like score that far from zero while keeping its median and
MAD fixed; every value in (-1.0, 1.0) is strictly below the only threshold,
2.5, and so is indistinguishable from the enumerated -1.0.

## Why the model is curried rather than taking a record

`analyze_records` works on a `dict`, and the natural mirror is a structure.
`Input` below is that structure, and the table emitter uses it. The scoring
functions take the eight metrics as separate arguments instead, because
Lean's kernel reduces a field projection off a structure it has just built
far more slowly than it passes an argument: over this input space the same
theorem takes about five minutes in the record form and about ten seconds in
this one. `Input.issues` and friends tie the two together.

## Sex and fingerprint

`expected_sex`/`observed_sex` are compared as strings after lower-casing and
stripping, with `unknown` and `na` treated as absent. The string surgery is
not modelled: Lean's `String` functions are well-founded recursive and do not
reduce in the kernel, so anything the proofs touch has to stay clear of them.
`SexCheck` names the four outcomes the comparison can reach, and the
conformance test supplies real labels for each. `fingerprint_match_pct` is
genuinely optional in the CSV, so it is an `Option`.
-/

namespace ClawBio.SampleQc

/-- What the optional expected/observed sex labels came to. -/
inductive SexCheck where
  | absent        -- one or both columns blank
  | unknownLabel  -- one side is `unknown` or `na`, so the check is skipped
  | matched
  | mismatched
  deriving DecidableEq, Repr

/-- The issue tags `analyze_records` appends, in the order it appends them.
That order is the skill's documented priority: SKILL.md lists sex mismatch,
identity mismatch, low complexity, contamination and batch shift as rules 1
to 5, and `mapping_drop` is the fallback that only fires when nothing else
did. -/
inductive Issue where
  | sexMismatch
  | identityMismatch
  | lowComplexity
  | contamination
  | batchShift
  | mappingDrop
  deriving DecidableEq, Repr

inductive Status where
  | pass
  | flagged
  deriving DecidableEq, Repr

/-- Its position in the order above. `dominant_issue` is `issues[0]`, so the
lowest rank present is the one the report names. -/
def issueRank : Issue → Nat
  | Issue.sexMismatch => 0
  | Issue.identityMismatch => 1
  | Issue.lowComplexity => 2
  | Issue.contamination => 3
  | Issue.batchShift => 4
  | Issue.mappingDrop => 5

-- The five scoring rules of SKILL.md's "Algorithm / Methodology", each a
-- single comparison or a disjunction of comparisons.

def sexMismatchFires (sex : SexCheck) : Bool := sex == SexCheck.mismatched

def identityMismatchFires : Option Int → Bool
  | some f => f < fingerprintMin
  | none => false

def lowComplexityFires (complexity duplicate : Int) : Bool :=
  complexity < complexityMin || duplicate > duplicateMax

def contaminationFires (contamination : Int) : Bool := contamination > contaminationMax

def batchShiftFires (zTenths mapped mito : Int) : Bool :=
  zTenths > zOutlierMax || mapped < mappedBatchMin || mito > mitoMax

/-- The issues the five scoring rules raise, in the order `analyze_records`
appends them, before the `mapping_drop` fallback. -/
def scoredIssues (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : List Issue :=
  (if sexMismatchFires sex then [Issue.sexMismatch] else [])
    ++ (if identityMismatchFires fingerprint then [Issue.identityMismatch] else [])
    ++ (if lowComplexityFires complexity duplicate then [Issue.lowComplexity] else [])
    ++ (if contaminationFires contamination then [Issue.contamination] else [])
    ++ (if batchShiftFires zTenths mapped mito then [Issue.batchShift] else [])

/-- `mapping_drop` is appended only when no other issue fired:
`if not issues and float(row["mapped_pct"]) < 90.0`. -/
def mappingDropFires (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : Bool :=
  (scoredIssues sex fingerprint complexity duplicate contamination mapped mito zTenths).isEmpty
    && mapped < mappedDropMin

/-- The `issues` list `analyze_records` builds. `scoredIssues` is bound once
rather than called again through `mappingDropFires`, which is the same value
and the same code path, but spares the kernel evaluating it twice for every
one of the 31,104 inputs in `Rules.lean`. -/
def issues (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : List Issue :=
  let scored := scoredIssues sex fingerprint complexity duplicate contamination mapped mito zTenths
  scored ++ (if scored.isEmpty && mapped < mappedDropMin then [Issue.mappingDrop] else [])

/-- `dominant_issue = issues[0] if issues else "none"`. -/
def dominant (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : Option Issue :=
  (issues sex fingerprint complexity duplicate contamination mapped mito zTenths).head?

/-- `"flagged" if issues else "pass"`. -/
def status (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : Status :=
  if (issues sex fingerprint complexity duplicate contamination mapped mito zTenths).isEmpty
  then Status.pass else Status.flagged

/-- A pass is the healthy end of the scale, so a rule can say "never
healthier". The skill has only the two verdicts, so this is 1 or 0. -/
def healthRank (sex : SexCheck) (fingerprint : Option Int)
    (complexity duplicate contamination mapped mito zTenths : Int) : Nat :=
  match status sex fingerprint complexity duplicate contamination mapped mito zTenths with
  | Status.pass => 1
  | Status.flagged => 0

-- The input space: each threshold's exact value and one step either side.

/-- 80.00% and 90.00%, the two `mapped_pct` thresholds, and a step either
side of each. -/
def mappedValues : List Int :=
  [mappedBatchMin - 1, mappedBatchMin, mappedBatchMin + 1,
   mappedDropMin - 1, mappedDropMin, mappedDropMin + 1]

def duplicateValues : List Int := [duplicateMax - 1, duplicateMax, duplicateMax + 1]

def mitoValues : List Int := [mitoMax - 1, mitoMax, mitoMax + 1]

def contaminationValues : List Int := [contaminationMax - 1, contaminationMax, contaminationMax + 1]

def complexityValues : List Int := [complexityMin - 1, complexityMin, complexityMin + 1]

/-- Absent, plus 95.00% and a step either side. -/
def fingerprintValues : List (Option Int) :=
  [none, some (fingerprintMin - 1), some fingerprintMin, some (fingerprintMin + 1)]

def sexValues : List SexCheck :=
  [SexCheck.absent, SexCheck.unknownLabel, SexCheck.matched, SexCheck.mismatched]

/-- The 2.5 threshold and a step either side, plus the furthest the
conformance cohort can reach on the healthy side (see the module comment). -/
def zValues : List Int := [-10, zOutlierMax - 1, zOutlierMax, zOutlierMax + 1]

/-- A predicate on one sample's metrics. -/
abbrev Pred := SexCheck → Option Int → Int → Int → Int → Int → Int → Int → Bool

/-- Quantification over the whole input space, as eight nested `List.all`
rather than one materialised list.

The space has 31,104 inputs. That is too long a list for Lean's kernel to
walk: `decide` on its `length` recurses once per element and overflows the C
stack before it finishes. The nested form does the same amount of work and
never recurses deeper than the longest component list, six. -/
def Inputs.all (p : Pred) : Bool :=
  sexValues.all fun s =>
    fingerprintValues.all fun f =>
      complexityValues.all fun cx =>
        duplicateValues.all fun d =>
          contaminationValues.all fun c =>
            mappedValues.all fun mp =>
              mitoValues.all fun mt =>
                zValues.all fun z => p s f cx d c mp mt z

/-- The number of inputs `Inputs.all` visits: the same eight-deep nesting with
the predicate replaced by a tally, so it counts the leaves of the same tree. -/
def Inputs.count : Nat :=
  sexValues.foldl (init := 0) fun n _ => n +
    fingerprintValues.foldl (init := 0) fun n _ => n +
      complexityValues.foldl (init := 0) fun n _ => n +
        duplicateValues.foldl (init := 0) fun n _ => n +
          contaminationValues.foldl (init := 0) fun n _ => n +
            mappedValues.foldl (init := 0) fun n _ => n +
              mitoValues.foldl (init := 0) fun n _ => n +
                zValues.foldl (init := 0) fun n _ => n + 1

/-- One sample's metrics as a record. Used by the table emitter in
`Table.lean`; the scoring functions above are curried for the kernel's sake,
and these wrappers are what keeps the two from drifting apart. -/
structure Input where
  sex : SexCheck
  fingerprint : Option Int
  complexity : Int
  duplicate : Int
  contamination : Int
  mapped : Int
  mito : Int
  zTenths : Int
  deriving DecidableEq, Repr

def Input.issues (i : Input) : List Issue :=
  _root_.ClawBio.SampleQc.issues i.sex i.fingerprint i.complexity i.duplicate i.contamination i.mapped i.mito i.zTenths

def Input.status (i : Input) : Status :=
  _root_.ClawBio.SampleQc.status i.sex i.fingerprint i.complexity i.duplicate i.contamination i.mapped i.mito i.zTenths

def Input.dominant (i : Input) : Option Issue :=
  _root_.ClawBio.SampleQc.dominant i.sex i.fingerprint i.complexity i.duplicate i.contamination i.mapped i.mito i.zTenths

/-- The same enumeration as `Inputs.all`, as a list, for the table emitter.
Nothing the proofs touch uses it. -/
def allInputs : List Input :=
  sexValues.flatMap fun s =>
    fingerprintValues.flatMap fun f =>
      complexityValues.flatMap fun cx =>
        duplicateValues.flatMap fun d =>
          contaminationValues.flatMap fun c =>
            mappedValues.flatMap fun mp =>
              mitoValues.flatMap fun mt =>
                zValues.map fun z =>
                  { sex := s, fingerprint := f, complexity := cx, duplicate := d,
                    contamination := c, mapped := mp, mito := mt, zTenths := z }

-- Names, for the JSON the conformance test reads. Kept apart from everything
-- the proofs touch: Lean's String functions do not reduce in the kernel.

def issueName : Issue → String
  | Issue.sexMismatch => "sex_mismatch"
  | Issue.identityMismatch => "identity_mismatch"
  | Issue.lowComplexity => "low_complexity"
  | Issue.contamination => "contamination"
  | Issue.batchShift => "batch_shift"
  | Issue.mappingDrop => "mapping_drop"

def statusName : Status → String
  | Status.pass => "pass"
  | Status.flagged => "flagged"

def sexCheckName : SexCheck → String
  | SexCheck.absent => "absent"
  | SexCheck.unknownLabel => "unknown_label"
  | SexCheck.matched => "matched"
  | SexCheck.mismatched => "mismatched"

def dominantName (i : Input) : String :=
  match i.dominant with
  | some issue => issueName issue
  | none => "none"

end ClawBio.SampleQc
