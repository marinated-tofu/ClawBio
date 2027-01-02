import ClawBio.PrsAbstain.Decide

/-!
# prs-abstain's `gate_scores`, in Lean

A mirror of `gate_scores` in `skills/prs-abstain/prs_abstain.py`: the four
tiers — applicability, score integrity, ancestry transferability, reference
provenance — that decide whether one already-computed score's **percentile**
may be released. The raw score is always retained.

`tests/formal/test_prs_abstain_conformance.py` replays every input below
through the real `gate_scores` and compares every field of the returned
record.

## What each tier's input is abstracted to, and why

`gate_scores` reaches its decision through three string-and-regex
computations that Lean's kernel cannot reduce (`String.toLower`,
`str.startswith`, `re.search`), so each enters the model as the finite set of
outcomes it can produce, in the same style as `SexCheck` in
`ClawBio/SampleQc/Triage.lean`:

* **Applicability** — `check_applicability(score, sex)` matches the trait
  against `SEX_SPECIFIC` with regular expressions. The model carries its
  `applicable` flag as a `Bool`; which traits are sex-specific is *not*
  modelled and is covered by the skill's own tests. The conformance test
  realises both values with real traits ("Type 2 diabetes", and
  "Breast cancer" for a male).
* **Score integrity** — the five states a looked-up `IntegrityVerdict` can
  reach, below. Whether `integrity_verdict` classifies a given scoring file
  correctly is not modelled; what is modelled is what `gate_scores` does with
  its answer, including the two ways the verdict can be missing.
* **Reference provenance** — `curated_record` is a `Bool` and the declared
  reference population enters as `PopKind`: the four cases the chain of
  `startswith`/`!=` tests can distinguish.

Also outside the model: `AFShift` (it only ever adds caveats, never a
withheld reason), `ScoreAudit`'s reported `weight_coverage` and
`effective_n` (passed through untouched), and the rendered `note` text.
-/

namespace ClawBio.PrsAbstain

/-- What the `IntegrityVerdict` looked up for this score came to.

Two of these are *absences*, and they behave differently, which is the point
of the comment in `gate_scores`: definitions were loaded but none declares this
score's id (`unknownId`, fails closed), versus `--scores` not given at all
(`notSupplied`, released with a caveat that the tier could not run). -/
inductive Integrity where
  /-- `integrity` is empty: no scoring files were supplied. One caveat. -/
  | notSupplied
  /-- Scoring files were supplied but none declares this score's id. -/
  | unknownId
  /-- A verdict exists and carries one blocking reason. -/
  | failed
  /-- A verdict exists with no reasons and no warnings. -/
  | passedClean
  /-- A verdict exists with no reasons and one warning. -/
  | passedWithWarning
  deriving DecidableEq, Repr

/-- What the score's declared `reference_population` came to, as the chain of
tests in `gate_scores` can distinguish it. -/
inductive PopKind where
  /-- `reference_population` is `None`: provenance undeclared. -/
  | absent
  /-- It starts with `estimated` (case-insensitively). -/
  | estimated
  /-- It equals `cal.reference_population`. -/
  | matching
  /-- Declared, not estimated, and not the calibrated population. -/
  | other
  deriving DecidableEq, Repr

/-- One withheld reason, as a tag. The Python's reasons are sentences; the
conformance test maps each back to its tag by the prefix `gate_scores`
writes. -/
inductive Withheld where
  | notApplicable
  | integrityFailed
  | integrityUnknownId
  | ancestryGate
  | provenanceCurated
  | provenanceUndeclared
  | provenanceEstimated
  | referenceMismatch
  deriving DecidableEq, Repr

/-- The tier each reason belongs to, in the documented order
"applicability, score integrity, ancestry transferability,
reference-population match". `reasonsAreInTierOrder` in `Rules.lean` proves
the reason list is sorted by this. -/
def tier : Withheld → Nat
  | Withheld.notApplicable => 0
  | Withheld.integrityFailed => 1
  | Withheld.integrityUnknownId => 1
  | Withheld.ancestryGate => 2
  | Withheld.provenanceCurated => 3
  | Withheld.provenanceUndeclared => 3
  | Withheld.provenanceEstimated => 3
  | Withheld.referenceMismatch => 3

/-- Tier 1: `if not app.applicable`. -/
def applicabilityReasons (applicable : Bool) : List Withheld :=
  if applicable then [] else [Withheld.notApplicable]

/-- Tier 2: `integ.reasons`, or the fail-closed reason when the score's id is
in none of the supplied files. `notSupplied` adds a caveat instead. -/
def integrityReasons : Integrity → List Withheld
  | Integrity.failed => [Withheld.integrityFailed]
  | Integrity.unknownId => [Withheld.integrityUnknownId]
  | _ => []

/-- The caveats tier 2 contributes: the "integrity was not verified" note when
no scoring files were supplied, and any warnings a verdict carries. -/
def integrityCaveats : Integrity → Nat
  | Integrity.notSupplied => 1
  | Integrity.passedWithWarning => 1
  | _ => 0

/-- Tier 3: `if decision.verdict != "REPORT"`. -/
def ancestryReasons (v : Verdict) : List Withheld :=
  if v == Verdict.report then [] else [Withheld.ancestryGate]

/-- Tier 4, the `if/elif` chain on provenance. A curated panel is refused
whatever its label says, unless the label already declares the reference
estimated — in which case the estimated branch refuses it instead. -/
def provenanceReasons (curated : Bool) (pop : PopKind) : List Withheld :=
  if curated && pop != PopKind.estimated then [Withheld.provenanceCurated]
  else match pop with
    | PopKind.absent => [Withheld.provenanceUndeclared]
    | PopKind.estimated => [Withheld.provenanceEstimated]
    | PopKind.other => [Withheld.referenceMismatch]
    | PopKind.matching => []

/-- The `reasons` list `gate_scores` builds, in the order it appends them. -/
def withheldReasons (applicable : Bool) (integ : Integrity) (v : Verdict)
    (curated : Bool) (pop : PopKind) : List Withheld :=
  applicabilityReasons applicable ++ integrityReasons integ
    ++ ancestryReasons v ++ provenanceReasons curated pop

/-- `allow = not reasons`: whether the percentile, risk category and z-score
are released. -/
def released (applicable : Bool) (integ : Integrity) (v : Verdict)
    (curated : Bool) (pop : PopKind) : Bool :=
  (withheldReasons applicable integ v curated pop).isEmpty

/-- The caveat count. Only tier 2 contributes in this model; `AFShift` is
outside it (see the header). -/
def caveats (integ : Integrity) : Nat := integrityCaveats integ

/-- The raw score is retained on every path: `"raw_score": s_.get("raw_score")`
sits outside every `if`. Stated as a function so `rawScoreIsAlwaysRetained`
in `Rules.lean` is about the model rather than about nothing. -/
def rawRetained (_applicable : Bool) (_integ : Integrity) (_v : Verdict)
    (_curated : Bool) (_pop : PopKind) : Bool := true

-- ## The input space

def applicableValues : List Bool := [false, true]

def integrityValues : List Integrity :=
  [Integrity.notSupplied, Integrity.unknownId, Integrity.failed,
   Integrity.passedClean, Integrity.passedWithWarning]

def verdictValues : List Verdict :=
  [Verdict.report, Verdict.refuseUndeterminable, Verdict.refuseDistant]

def curatedValues : List Bool := [false, true]

def popValues : List PopKind :=
  [PopKind.absent, PopKind.estimated, PopKind.matching, PopKind.other]

abbrev GatePred := Bool → Integrity → Verdict → Bool → PopKind → Bool

def GateInputs.all (p : GatePred) : Bool :=
  applicableValues.all fun a =>
    integrityValues.all fun i =>
      verdictValues.all fun v =>
        curatedValues.all fun c =>
          popValues.all fun pop => p a i v c pop

def GateInputs.count : Nat :=
  applicableValues.foldl (init := 0) fun n _ => n +
    integrityValues.foldl (init := 0) fun n _ => n +
      verdictValues.foldl (init := 0) fun n _ => n +
        curatedValues.foldl (init := 0) fun n _ => n +
          popValues.foldl (init := 0) fun n _ => n + 1

/-- How many inputs satisfy `p`, for the non-vacuity counts in `Rules.lean`. -/
def GateInputs.countWhere (p : GatePred) : Nat :=
  applicableValues.foldl (init := 0) fun n a => n +
    integrityValues.foldl (init := 0) fun n i => n +
      verdictValues.foldl (init := 0) fun n v => n +
        curatedValues.foldl (init := 0) fun n c => n +
          popValues.foldl (init := 0) fun n pop => n + (if p a i v c pop then 1 else 0)

structure GateInput where
  applicable : Bool
  integ : Integrity
  verdict : Verdict
  curated : Bool
  pop : PopKind
  deriving DecidableEq, Repr

def GateInput.reasons (g : GateInput) : List Withheld :=
  withheldReasons g.applicable g.integ g.verdict g.curated g.pop

def GateInput.released (g : GateInput) : Bool :=
  _root_.ClawBio.PrsAbstain.released g.applicable g.integ g.verdict g.curated g.pop

def allGateInputs : List GateInput :=
  applicableValues.flatMap fun a =>
    integrityValues.flatMap fun i =>
      verdictValues.flatMap fun v =>
        curatedValues.flatMap fun c =>
          popValues.map fun pop =>
            { applicable := a, integ := i, verdict := v, curated := c, pop := pop }

-- Names for the JSON. Away from the proofs: `String` does not reduce.

def integrityName : Integrity → String
  | Integrity.notSupplied => "not_supplied"
  | Integrity.unknownId => "unknown_id"
  | Integrity.failed => "failed"
  | Integrity.passedClean => "passed_clean"
  | Integrity.passedWithWarning => "passed_with_warning"

def popName : PopKind → String
  | PopKind.absent => "absent"
  | PopKind.estimated => "estimated"
  | PopKind.matching => "matching"
  | PopKind.other => "other"

def withheldName : Withheld → String
  | Withheld.notApplicable => "not_applicable"
  | Withheld.integrityFailed => "integrity_failed"
  | Withheld.integrityUnknownId => "integrity_unknown_id"
  | Withheld.ancestryGate => "ancestry_gate"
  | Withheld.provenanceCurated => "provenance_curated"
  | Withheld.provenanceUndeclared => "provenance_undeclared"
  | Withheld.provenanceEstimated => "provenance_estimated"
  | Withheld.referenceMismatch => "reference_mismatch"

end ClawBio.PrsAbstain
