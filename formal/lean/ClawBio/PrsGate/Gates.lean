import ClawBio.PrsGate.Codes

/-!
# prs-applicability-gate's twelve gates, in Lean

A mirror of `evaluate`/`_evaluate`/`_finish` in
`skills/prs-applicability-gate/prs_applicability_gate.py`: twelve gates, each
answered `pass`, `fail` or `not_applicable`, each failure carrying an effect of
`ABSTAIN` or `RAW_ONLY` and one or more reason codes, and the worst effect
among the failures deciding `SUPPORTED` / `RAW_ONLY` / `ABSTAIN` together with
the `allowed_claims` map.

`tests/formal/test_prs_applicability_gate_conformance.py` builds a real gate
input for every input of the space below, runs the shipped `evaluate` on it
with the shipped `config/calibration.yaml`, and compares the status, the
primary reason, the reason codes, every `allowed_claims` entry and every one of
the twelve trace rows — outcome, effect and codes.

## What is mirrored, and what each gate's input is abstracted to

Each gate in the Python reads several fields and reduces them, through
comparisons against calibration constants and through Python's truthiness, to
one of a handful of outcomes. The comparisons themselves (`r < r_min`,
`mm > cut`, `sites >= min_sites`, `stability >= min_stability`) are ordinary
numeric tests against the generated constants in `Codes.lean`; what they
cannot be is *modelled as strings*, because the strings Lean's kernel cannot
reduce (`evaluation.units` lists, `catalog_metadata.status`, the build name,
the detail sentences) are where most of those fields live.

So each gate enters this model as the finite set of outcomes its own branch
can reach — the same device as `SexCheck` in `ClawBio/SampleQc/Triage.lean` —
and the conformance test realises every one of those outcomes with a real
gate input. Deliberately outside the model: every `detail` and
`what_would_change` sentence, `evidence_used`/`evidence_missing`, the digest
and provenance block, and the markdown report.

## Why the space is a product of six gates and 22 placement cases

G2 to G7 are independent of each other and of the placement: each reads its own
evidence block. G8 to G12 are not. `_evaluate` computes
`resolved = claimed and not shortfalls` once, and when it is false it writes
G9, G10, G11 and G12 as `not_applicable` without reading their evidence at all.
Likewise G10 is `not_applicable` unless G9 found an informative evaluation, and
G12 is `not_applicable` unless G11 passed.

Enumerating those dependent gates' states independently would therefore
enumerate the same twelve-row trace many times over. `Placement` below instead
lists exactly the reachable combinations: two unresolved placements, and
5 × 4 resolved ones (five evaluation/sex-evaluation outcomes, four
reference-distribution/sensitivity outcomes) — 4 × 4 when the person's sex is
unknown, because G10 cannot then find "only the other sex".
`placementCaseCount` in `Rules.lean` pins those 22 and 18 to `2 + 5 * 4` and
`2 + 4 * 4`.
-/

namespace ClawBio.PrsGate

/-- `outcome` in a trace row. -/
inductive Outcome where
  | pass
  | fail
  | notApplicable
  deriving DecidableEq, Repr

/-- The three reportability states, `SEVERITY`-ordered by `severity` below. -/
inductive Status where
  | supported
  | rawOnly
  | abstain
  deriving DecidableEq, Repr

/-- `SEVERITY = {SUPPORTED: 0, RAW_ONLY: 1, ABSTAIN: 2}`. -/
def severity : Status → Nat
  | Status.supported => 0
  | Status.rawOnly => 1
  | Status.abstain => 2

def worse (a b : Status) : Status := if severity b > severity a then b else a

/-- The twelve gates, in the order `_evaluate` adds them to the trace. -/
inductive Gate where
  | g1 | g2 | g3 | g4 | g5 | g6 | g7 | g8 | g9 | g10 | g11 | g12
  deriving DecidableEq, Repr

/-- One row of `rule_trace`. `effect` is `None` unless the outcome is `fail`
(`Trace.add` sets `"effect": effect if outcome == "fail" else None`), while
`codes` is stored whatever the outcome — several gates pass their code
positionally on both branches, which is why a passing G3, G4, G5, G8 or G11
carries a code it did not raise. `aPassingRulesCodesNeverReachTheReasonCodes`
in `Rules.lean` is about exactly that. -/
structure RuleRow where
  gate : Gate
  outcome : Outcome
  effect : Option Status
  codes : List Code
  deriving DecidableEq, Repr

-- ## Per-gate input states

/-- G2. The weight scale and the feature list must both be *reported*: unknown
is not evidence of a plain additive score, so it fails with its own code. -/
inductive G2 where
  /-- Additive, log-scale, both facts reported. -/
  | additive
  /-- Reported, and an unsupported feature is present. -/
  | unsupported
  /-- No unsupported feature, but the format was not reported. -/
  | unreported
  /-- Both. -/
  | unsupportedAndUnreported
  deriving DecidableEq, Repr

/-- G4. `not_applicable` when no scoring variant was located at all
(`h["n_located"] == 0`), otherwise the mismatch fraction against
`max_mismatch_fraction`. -/
inductive G4 where
  | noneLocated
  | reconcilable
  | tooManyMismatches
  deriving DecidableEq, Repr

/-- G5. `scoreability.r` is null (no panel and no frequencies), below `r_min`,
or at least `r_min`. A score below `r_min` also carries the code of whichever
loss status lost the most weight, when there is one. -/
inductive G5 where
  | unverified
  | lowNoLossReported
  | lowWithVariantsMissing
  | representative
  deriving DecidableEq, Repr

/-- G6, the score's own sex-specificity against the person's sex — and, with
it, whether the person's sex is known at all, because `person.sex` is read
again by G10.

The five states are the reachable combinations of
`candidate.sex_specific ∈ {null, female, male}` with
`person.sex ∈ {null, female}`: a score that is not sex-specific is
`not_applicable` either way, a specific score with no sex given is
`SEX_NOT_PROVIDED`, and with a sex given it either matches or does not. -/
inductive SexCase where
  | notSexSpecificSexKnown
  | notSexSpecificSexUnknown
  | sexMatches
  | sexMismatch
  | sexNotProvided
  deriving DecidableEq, Repr

/-- Whether `person.sex` was given. G10 needs it: an evaluation can only be
shown to contain "the other sex" when the person's own sex is known, so
`EvalCase.informativeOtherSexOnly` is unreachable without it. -/
def sexKnown : SexCase → Bool
  | SexCase.notSexSpecificSexKnown => true
  | SexCase.notSexSpecificSexUnknown => false
  | SexCase.sexMatches => true
  | SexCase.sexMismatch => true
  | SexCase.sexNotProvided => false

/-- G7, the PGS Catalog record. -/
inductive G7 where
  | resolved
  | contradictory
  | unavailable
  deriving DecidableEq, Repr

/-- G9 and G10 together: `not_applicable` for G10 unless G9 found an
informative evaluation, so the reachable combinations are these five — four of
them when the person's sex is unknown (see `sexKnown`). -/
inductive EvalCase where
  /-- No single-ancestry unit in the placed group reports a metric. -/
  | noRelevantEvaluation
  /-- Units with metrics, none with a 95% CI entirely above the null. -/
  | notInformative
  /-- Informative, and one of them includes the person's sex. -/
  | informativeSexCovered
  /-- Informative, all of known composition, all the other sex. Reachable
  only when the person's sex is known: `gate_scores`'s own branch is
  `elif sex and not n_unknown`. -/
  | informativeOtherSexOnly
  /-- Informative, but none is *known* to include the person's sex. -/
  | informativeSexUnverified
  deriving DecidableEq, Repr

/-- G11 and G12 together, on the same principle: G12 is `not_applicable`
unless G11 passed. -/
inductive RefCase where
  | unavailable
  | robust
  | sensitive
  | sensitivityUnreported
  deriving DecidableEq, Repr

/-- G8, and everything that hangs off it. `resolved` is
`claimed and not shortfalls`: a `RESOLVED` status is not taken on trust, it
must also rest on at least `minSites` sites and a placement stability of at
least `minStability`. -/
inductive Placement where
  /-- `placement.status` is not `RESOLVED`. -/
  | notClaimed
  /-- `RESOLVED` claimed, but too few sites or too low a stability. -/
  | claimedButShort
  | resolved (ev : EvalCase) (refd : RefCase)
  deriving DecidableEq, Repr

/-- One gate input: the six independent gates and the placement case. G1 is
not a field — an invalid input short-circuits every other gate, so it is
modelled as `invalidInputDecision` below rather than as a flag multiplying the
space. -/
structure Input where
  g2 : G2
  g3 : Bool      -- the build is established as GRCh37 or GRCh38
  g4 : G4
  g5 : G5
  sex : SexCase
  g7 : G7
  placement : Placement
  deriving DecidableEq, Repr

-- ## The twelve rows

def row (g : Gate) (o : Outcome) (e : Status) (cs : List Code) : RuleRow :=
  { gate := g, outcome := o, effect := if o == Outcome.fail then some e else none, codes := cs }

/-- `not_applicable`, which carries no effect and, in every branch that writes
one, no codes either. -/
def naRow (g : Gate) : RuleRow :=
  { gate := g, outcome := Outcome.notApplicable, effect := none, codes := [] }

def g2Row : G2 → RuleRow
  | G2.additive => row Gate.g2 Outcome.pass Status.abstain []
  | G2.unsupported => row Gate.g2 Outcome.fail Status.abstain [Code.unsupportedScoreFormat]
  | G2.unreported => row Gate.g2 Outcome.fail Status.abstain [Code.scoreFormatUnverified]
  | G2.unsupportedAndUnreported =>
      row Gate.g2 Outcome.fail Status.abstain [Code.unsupportedScoreFormat, Code.scoreFormatUnverified]

/-- G3 passes its code on both branches, so a passing row carries
`BUILD_UNRESOLVED` without having raised it. -/
def g3Row (ok : Bool) : RuleRow :=
  row Gate.g3 (if ok then Outcome.pass else Outcome.fail) Status.abstain [Code.buildUnresolved]

def g4Row : G4 → RuleRow
  | G4.noneLocated => naRow Gate.g4
  | G4.reconcilable => row Gate.g4 Outcome.pass Status.abstain [Code.alleleHarmonizationFailed]
  | G4.tooManyMismatches => row Gate.g4 Outcome.fail Status.abstain [Code.alleleHarmonizationFailed]

def g5Row : G5 → RuleRow
  | G5.unverified => row Gate.g5 Outcome.fail Status.abstain [Code.scoreabilityUnverified]
  | G5.lowNoLossReported => row Gate.g5 Outcome.fail Status.abstain [Code.lowScoreability]
  | G5.lowWithVariantsMissing =>
      row Gate.g5 Outcome.fail Status.abstain [Code.lowScoreability, Code.variantsMissing]
  | G5.representative => row Gate.g5 Outcome.pass Status.abstain [Code.lowScoreability]

def g6Row : SexCase → RuleRow
  | SexCase.notSexSpecificSexKnown => naRow Gate.g6
  | SexCase.notSexSpecificSexUnknown => naRow Gate.g6
  | SexCase.sexMatches => row Gate.g6 Outcome.pass Status.abstain []
  | SexCase.sexMismatch => row Gate.g6 Outcome.fail Status.abstain [Code.sexPopulationMismatch]
  | SexCase.sexNotProvided => row Gate.g6 Outcome.fail Status.rawOnly [Code.sexNotProvided]

def g7Row : G7 → RuleRow
  | G7.resolved => row Gate.g7 Outcome.pass Status.rawOnly []
  | G7.contradictory => row Gate.g7 Outcome.fail Status.rawOnly [Code.metadataContradiction]
  | G7.unavailable => row Gate.g7 Outcome.fail Status.rawOnly [Code.evaluationMetadataUnavailable]

/-- G8 also passes its code on both branches. -/
def g8Row (resolved : Bool) : RuleRow :=
  row Gate.g8 (if resolved then Outcome.pass else Outcome.fail) Status.rawOnly
    [Code.targetReferenceUnresolved]

def g9Row : EvalCase → RuleRow
  | EvalCase.noRelevantEvaluation =>
      row Gate.g9 Outcome.fail Status.rawOnly [Code.noRelevantEvaluation]
  | EvalCase.notInformative =>
      row Gate.g9 Outcome.fail Status.rawOnly [Code.evaluationNotInformative]
  | _ => row Gate.g9 Outcome.pass Status.rawOnly []

def g10Row : EvalCase → RuleRow
  | EvalCase.informativeSexCovered => row Gate.g10 Outcome.pass Status.rawOnly []
  | EvalCase.informativeOtherSexOnly =>
      row Gate.g10 Outcome.fail Status.rawOnly [Code.sexPopulationMismatch]
  | EvalCase.informativeSexUnverified =>
      row Gate.g10 Outcome.fail Status.rawOnly [Code.sexEvaluationUnverified]
  | _ => naRow Gate.g10

def g11Row : RefCase → RuleRow
  | RefCase.unavailable =>
      row Gate.g11 Outcome.fail Status.rawOnly [Code.referenceDistributionUnavailable]
  | _ => row Gate.g11 Outcome.pass Status.rawOnly [Code.referenceDistributionUnavailable]

def g12Row : RefCase → RuleRow
  | RefCase.unavailable => naRow Gate.g12
  | RefCase.robust => row Gate.g12 Outcome.pass Status.rawOnly []
  | RefCase.sensitive => row Gate.g12 Outcome.fail Status.rawOnly [Code.referenceSensitive]
  | RefCase.sensitivityUnreported =>
      row Gate.g12 Outcome.fail Status.rawOnly [Code.referenceSensitivityUnverified]

/-- Whether the placement came out `resolved` in `_evaluate`'s sense. -/
def Placement.isResolved : Placement → Bool
  | Placement.resolved _ _ => true
  | _ => false

/-- G8 to G12, in trace order. When the placement is not resolved, G9 to G12
are `not_applicable` and their evidence is never read. -/
def placementRows : Placement → List RuleRow
  | Placement.notClaimed =>
      [g8Row false, naRow Gate.g9, naRow Gate.g10, naRow Gate.g11, naRow Gate.g12]
  | Placement.claimedButShort =>
      [g8Row false, naRow Gate.g9, naRow Gate.g10, naRow Gate.g11, naRow Gate.g12]
  | Placement.resolved ev refd =>
      [g8Row true, g9Row ev, g10Row ev, g11Row refd, g12Row refd]

/-- The whole `rule_trace`, in the order `_evaluate` builds it.

Taken as seven arguments rather than as an `Input` record, and so are the
functions below it. The record form reads better, and `Input.trace` and
friends at the end of this module provide it for the table emitter, but the
kernel reduces a field projection off a structure it has just built far more
slowly than it passes an argument — the same finding as
`ClawBio/SampleQc/Triage.lean` records, and here the difference was a proof
that was killed for memory at 10 GB against one that fits. -/
def traceOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : List RuleRow :=
  row Gate.g1 Outcome.pass Status.abstain []
    :: g2Row g2 :: g3Row g3 :: g4Row g4 :: g5Row g5 :: g6Row sex :: g7Row g7
    :: placementRows pl

-- ## `_finish`

def failedRowsOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : List RuleRow :=
  (traceOf g2 g3 g4 g5 sex g7 pl).filter (fun r => r.outcome == Outcome.fail)

/-- The worst effect among a trace's failed rows:
`max((r["effect"] for r in failed), key=SEVERITY.get, default=SUPPORTED)`. -/
def worstEffect (failed : List RuleRow) : Status :=
  failed.foldl (init := Status.supported) fun acc r =>
    match r.effect with
    | some e => worse acc e
    | none => acc

def statusOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : Status :=
  worstEffect (failedRowsOf g2 g3 g4 g5 sex g7 pl)

/-- `primary = next((r for r in failed if r["effect"] == status), None)`. -/
def primaryOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : Option RuleRow :=
  (failedRowsOf g2 g3 g4 g5 sex g7 pl).find?
    (fun r => r.effect == some (statusOf g2 g3 g4 g5 sex g7 pl))

/-- `primary_reason.code = primary["codes"][0]`, which is why
`noFailedRuleHasAnEmptyCodeList` in `Order.lean` matters: this is an index,
not a lookup. -/
def primaryCodeOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : Option Code :=
  match primaryOf g2 g3 g4 g5 sex g7 pl with
  | none => none
  | some r => r.codes.head?

/-- `reason_codes`: every failed rule's codes, in trace order, de-duplicated
while keeping the first occurrence. -/
def dedup (cs : List Code) : List Code :=
  cs.foldl (init := []) fun acc c => if acc.contains c then acc else acc ++ [c]

def reasonCodesOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : List Code :=
  dedup ((failedRowsOf g2 g3 g4 g5 sex g7 pl).flatMap (fun r => r.codes))

/-- `allowed_claims`. `absolute_risk` is `False` unconditionally: the gate
never converts a score into absolute risk. -/
structure Allowed where
  rawScore : Bool
  standardizedScore : Bool
  percentile : Bool
  absoluteRisk : Bool
  deriving DecidableEq, Repr

def allowedOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : Allowed :=
  let s := statusOf g2 g3 g4 g5 sex g7 pl
  { rawScore := s == Status.supported || s == Status.rawOnly,
    standardizedScore := s == Status.supported,
    percentile := s == Status.supported,
    absoluteRisk := false }

/-- `invalid_input`: the fail-closed decision for anything that is not a usable
gate input. The trace is the single G1 row, so the status is `ABSTAIN` and
nothing is allowed. `evaluate` also routes any unexpected exception here, which
is what makes this the gate's floor rather than an edge case. -/
def invalidInputTrace : List RuleRow :=
  [row Gate.g1 Outcome.fail Status.abstain [Code.invalidGateInput]]

-- ## The input space

def g2Values : List G2 := [G2.additive, G2.unsupported, G2.unreported, G2.unsupportedAndUnreported]
def g3Values : List Bool := [true, false]
def g4Values : List G4 := [G4.noneLocated, G4.reconcilable, G4.tooManyMismatches]
def g5Values : List G5 :=
  [G5.unverified, G5.lowNoLossReported, G5.lowWithVariantsMissing, G5.representative]
def sexValues : List SexCase :=
  [SexCase.notSexSpecificSexKnown, SexCase.notSexSpecificSexUnknown, SexCase.sexMatches,
   SexCase.sexMismatch, SexCase.sexNotProvided]
def g7Values : List G7 := [G7.resolved, G7.contradictory, G7.unavailable]

/-- The evaluation outcomes reachable for a person whose sex is, or is not,
known. `informativeOtherSexOnly` needs a known sex; everything else does not. -/
def evalValuesFor (known : Bool) : List EvalCase :=
  [EvalCase.noRelevantEvaluation, EvalCase.notInformative, EvalCase.informativeSexCovered,
   EvalCase.informativeSexUnverified]
    ++ (if known then [EvalCase.informativeOtherSexOnly] else [])

def refValues : List RefCase :=
  [RefCase.unavailable, RefCase.robust, RefCase.sensitive, RefCase.sensitivityUnreported]

/-- Every placement case `_evaluate` can reach: see the module header. 22 of
them when the person's sex is known, 18 when it is not. -/
def placementValuesFor (known : Bool) : List Placement :=
  Placement.notClaimed :: Placement.claimedButShort ::
    (evalValuesFor known).flatMap fun ev => refValues.map fun refd => Placement.resolved ev refd

/-- Whether an input is in the enumerated space, field by field.

`allInputs` is built from exactly these lists, so membership in it is
membership in each factor; stated this way because the kernel can check it for
one input without walking 29,376 of them, which is what the witness theorems
in `Rules.lean`, `Order.lean` and `Scope.lean` need. -/
def memOf (g2 : G2) (g3 : Bool) (g4 : G4) (g5 : G5) (sex : SexCase) (g7 : G7)
    (pl : Placement) : Bool :=
  g2Values.contains g2 && g3Values.contains g3 && g4Values.contains g4
    && g5Values.contains g5 && sexValues.contains sex && g7Values.contains g7
    && (placementValuesFor (sexKnown sex)).contains pl

abbrev Pred := G2 → Bool → G4 → G5 → SexCase → G7 → Placement → Bool

/-- Quantification over the whole space, as nested `List.all` rather than one
materialised list: 25,344 inputs is more than the kernel will walk as a list
without overflowing its stack. -/
def Inputs.all (p : Pred) : Bool :=
  g2Values.all fun a =>
    g3Values.all fun b =>
      g4Values.all fun c =>
        g5Values.all fun d =>
          sexValues.all fun e =>
            g7Values.all fun f =>
              (placementValuesFor (sexKnown e)).all fun pl => p a b c d e f pl

def Inputs.count : Nat :=
  g2Values.foldl (init := 0) fun n _ => n +
    g3Values.foldl (init := 0) fun n _ => n +
      g4Values.foldl (init := 0) fun n _ => n +
        g5Values.foldl (init := 0) fun n _ => n +
          sexValues.foldl (init := 0) fun n e => n +
            g7Values.foldl (init := 0) fun n _ => n +
              (placementValuesFor (sexKnown e)).foldl (init := 0) fun n _ => n + 1

/-- How many inputs satisfy `p`. The conditional rules' non-vacuity is carried
by explicit witnesses instead (a count over the whole space costs as much as a
rule, and the counts the docstrings quote come from the export script), so this
is here for the cheap predicates and for `--counts` to be checked against. -/
def Inputs.countWhere (p : Pred) : Nat :=
  g2Values.foldl (init := 0) fun n a => n +
    g3Values.foldl (init := 0) fun n b => n +
      g4Values.foldl (init := 0) fun n c => n +
        g5Values.foldl (init := 0) fun n d => n +
          sexValues.foldl (init := 0) fun n e => n +
            g7Values.foldl (init := 0) fun n f => n +
              (placementValuesFor (sexKnown e)).foldl (init := 0) fun n pl => n +
                (if p a b c d e f pl then 1 else 0)

/-- The record forms, for the table emitter in `Table.lean`. The curried
functions above are what the proofs use, for the kernel's sake; these wrappers
are what keeps the two from drifting apart. -/
def Input.trace (i : Input) : List RuleRow :=
  traceOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.failedRows (i : Input) : List RuleRow :=
  failedRowsOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.status (i : Input) : Status :=
  statusOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.primary (i : Input) : Option RuleRow :=
  primaryOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.primaryCode (i : Input) : Option Code :=
  primaryCodeOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.reasonCodes (i : Input) : List Code :=
  reasonCodesOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

def Input.allowed (i : Input) : Allowed :=
  allowedOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

/-- Whether an input is in the enumerated space, field by field; the record
form of `memOf`, for the witness theorems. -/
def Inputs.mem (i : Input) : Bool :=
  memOf i.g2 i.g3 i.g4 i.g5 i.sex i.g7 i.placement

/-- The one input on which no gate fails: every other input of the space is
this one with a field changed, and the witness inputs in the proof modules are
written that way. -/
def passingInput : Input :=
  { g2 := G2.additive, g3 := true, g4 := G4.reconcilable, g5 := G5.representative,
    sex := SexCase.sexMatches, g7 := G7.resolved,
    placement := Placement.resolved EvalCase.informativeSexCovered RefCase.robust }

def allInputs : List Input :=
  g2Values.flatMap fun a =>
    g3Values.flatMap fun b =>
      g4Values.flatMap fun c =>
        g5Values.flatMap fun d =>
          sexValues.flatMap fun e =>
            g7Values.flatMap fun f =>
              (placementValuesFor (sexKnown e)).map fun pl =>
                { g2 := a, g3 := b, g4 := c, g5 := d, sex := e, g7 := f, placement := pl }

-- Names, for the JSON the conformance test reads. Away from the proofs.

def outcomeName : Outcome → String
  | Outcome.pass => "pass"
  | Outcome.fail => "fail"
  | Outcome.notApplicable => "not_applicable"

def statusName : Status → String
  | Status.supported => "SUPPORTED"
  | Status.rawOnly => "RAW_ONLY"
  | Status.abstain => "ABSTAIN"

def gateName : Gate → String
  | Gate.g1 => "G1" | Gate.g2 => "G2" | Gate.g3 => "G3" | Gate.g4 => "G4"
  | Gate.g5 => "G5" | Gate.g6 => "G6" | Gate.g7 => "G7" | Gate.g8 => "G8"
  | Gate.g9 => "G9" | Gate.g10 => "G10" | Gate.g11 => "G11" | Gate.g12 => "G12"

def g2Name : G2 → String
  | G2.additive => "additive"
  | G2.unsupported => "unsupported"
  | G2.unreported => "unreported"
  | G2.unsupportedAndUnreported => "unsupported_and_unreported"

def g4Name : G4 → String
  | G4.noneLocated => "none_located"
  | G4.reconcilable => "reconcilable"
  | G4.tooManyMismatches => "too_many_mismatches"

def g5Name : G5 → String
  | G5.unverified => "unverified"
  | G5.lowNoLossReported => "low_no_loss_reported"
  | G5.lowWithVariantsMissing => "low_with_variants_missing"
  | G5.representative => "representative"

def sexName : SexCase → String
  | SexCase.notSexSpecificSexKnown => "not_sex_specific_sex_known"
  | SexCase.notSexSpecificSexUnknown => "not_sex_specific_sex_unknown"
  | SexCase.sexMatches => "sex_matches"
  | SexCase.sexMismatch => "sex_mismatch"
  | SexCase.sexNotProvided => "sex_not_provided"

def g7Name : G7 → String
  | G7.resolved => "resolved"
  | G7.contradictory => "contradictory"
  | G7.unavailable => "unavailable"

def evalName : EvalCase → String
  | EvalCase.noRelevantEvaluation => "no_relevant_evaluation"
  | EvalCase.notInformative => "not_informative"
  | EvalCase.informativeSexCovered => "informative_sex_covered"
  | EvalCase.informativeOtherSexOnly => "informative_other_sex_only"
  | EvalCase.informativeSexUnverified => "informative_sex_unverified"

def refName : RefCase → String
  | RefCase.unavailable => "unavailable"
  | RefCase.robust => "robust"
  | RefCase.sensitive => "sensitive"
  | RefCase.sensitivityUnreported => "sensitivity_unreported"

def placementName : Placement → String
  | Placement.notClaimed => "not_claimed"
  | Placement.claimedButShort => "claimed_but_short"
  | Placement.resolved _ _ => "resolved"

def placementEvalName : Placement → String
  | Placement.resolved ev _ => evalName ev
  | _ => "null"

def placementRefName : Placement → String
  | Placement.resolved _ refd => refName refd
  | _ => "null"

end ClawBio.PrsGate
