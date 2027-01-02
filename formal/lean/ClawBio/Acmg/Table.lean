import ClawBio.Acmg.Criteria

/-!
Renders the ACMG model's two input spaces and its answers as JSON, for
`tests/formal/test_clinical_variant_reporter_conformance.py` to replay through
the real Python.

    cd formal/lean && lake env lean --run ../scripts/clinical_variant_reporter_table.lean
    cd formal/lean && lake env lean --run ../scripts/clinical_variant_reporter_table.lean --check

The Lean model is the source of the expected answers, not the Python: a file
written by the code under test would make the conformance test a tautology.
`formal/scripts/export_clinical_variant_reporter.py` goes the other way and
generates `Thresholds.lean` from the real Python, so the thresholds the model
reasons about cannot drift from the thresholds the skill applies.

Nothing in this file is proved about. `String` functions do not reduce in the
kernel, which is exactly why the renderer is kept apart from `Rules.lean`
(`formal/README.md`, "Why the kernel cannot see strings").
-/

namespace ClawBio.Acmg

private def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

private def str (s : String) : String := "\"" ++ esc s ++ "\""

private def optInt : Option Int → String
  | none => "null"
  | some x => toString x

private def bool (b : Bool) : String := if b then "true" else "false"

private def strs (xs : List String) : String :=
  "[" ++ String.intercalate "," (xs.map str) ++ "]"

/-- A real SO consequence term for each modelled variant class. The row carries
the term and not the four `is_*` flags: `clinical_variant_reporter.py` derives
them from the consequence against the engine's own frozensets, and the
conformance test derives them the same way, which puts that derivation under
test too and keeps the file to a few megabytes. -/
def consequenceOf : VariantKind → String
  | VariantKind.lof => "stop_gained"
  | VariantKind.missense => "missense_variant"
  | VariantKind.synonymous => "synonymous_variant"
  | VariantKind.inframe => "inframe_deletion"
  | VariantKind.other => "intron_variant"

def impactName : ImpactLevel → String
  | ImpactLevel.high => "HIGH"
  | ImpactLevel.moderate => "MODERATE"

/-- ClinVar's own scalar spelling for each state: the shape the demo cache and
ClinVar's `CLNSIG` field use. -/
def clinvarScalar : ClinVarState → String
  | ClinVarState.absent => ""
  | ClinVarState.pathogenicTwoStars => "Pathogenic"
  | ClinVarState.pathogenicOneStar => "Pathogenic"
  | ClinVarState.benignTwoStars => "Benign"
  | ClinVarState.benignOneStar => "Benign"
  | ClinVarState.conflictingTwoStars => "Conflicting_interpretations_of_pathogenicity"
  | ClinVarState.bothDirectionsTwoStars => "Benign/Pathogenic"
  | ClinVarState.uncertainTwoStars => "Uncertain_significance"

/-- VEP REST's spelling for each state: `colocated_variants[].clin_sig`, a
list of lower-case terms aggregated over every ClinVar record at the site.
The conformance test feeds both shapes and requires the same criteria. -/
def clinvarList : ClinVarState → List String
  | ClinVarState.absent => []
  | ClinVarState.pathogenicTwoStars => ["pathogenic"]
  | ClinVarState.pathogenicOneStar => ["pathogenic"]
  | ClinVarState.benignTwoStars => ["benign"]
  | ClinVarState.benignOneStar => ["benign"]
  | ClinVarState.conflictingTwoStars => ["conflicting interpretations of pathogenicity"]
  | ClinVarState.bothDirectionsTwoStars => ["benign", "pathogenic"]
  | ClinVarState.uncertainTwoStars => ["uncertain significance"]

def siftName : Sift → String
  | Sift.unknown => ""
  | Sift.deleterious => "deleterious"
  | Sift.tolerated => "tolerated"

def polyphenName : PolyPhen → String
  | PolyPhen.unknown => ""
  | PolyPhen.damaging => "probably_damaging"
  | PolyPhen.benignCall => "benign"

/-- The codes of the criteria that fired, in `evaluate_criteria`'s own order.
This is the Python's `ClassifiedVariant.triggered_codes`. The twelve criteria
are listed rather than given one boolean field each so that
`expected.generated.json` stays a few megabytes rather than eleven; a
criterion missing from the list is a criterion that did not fire, and the
conformance test compares the whole list both ways. -/
def triggeredCodes (e : Evidence) : List String :=
  (if ba1 e then ["BA1"] else []) ++ (if bs1 e then ["BS1"] else [])
    ++ (if pm2 e then ["PM2"] else []) ++ (if pvs1 e then ["PVS1"] else [])
    ++ (if ps1 e then ["PS1"] else []) ++ (if pm1 e then ["PM1"] else [])
    ++ (if pm4 e then ["PM4"] else []) ++ (if pp3 e then ["PP3"] else [])
    ++ (if pp5 e then ["PP5"] else []) ++ (if bp4 e then ["BP4"] else [])
    ++ (if bp6 e then ["BP6"] else []) ++ (if bp7 e then ["BP7"] else [])

/-- `[pvs, ps, pm, pp, ba, bs, bp]`. -/
def tallyJson (t : Tally) : String :=
  "[" ++ String.intercalate ","
    [toString t.pvs, toString t.ps, toString t.pm, toString t.pp,
     toString t.ba, toString t.bs, toString t.bp] ++ "]"

def evidenceRow (e : Evidence) : String :=
  "{" ++ String.intercalate "," [
    "\"afMillionths\":" ++ optInt e.af,
    "\"consequence\":" ++ str (consequenceOf e.kind),
    "\"impact\":" ++ str (impactName e.impact),
    "\"clinvarScalar\":" ++ str (clinvarScalar e.clinvar),
    "\"clinvarList\":" ++ strs (clinvarList e.clinvar),
    "\"clinvarStars\":" ++ toString (clinvarStars e.clinvar),
    "\"caddTenths\":" ++ optInt (caddOf e.inSilico),
    "\"sift\":" ++ str (siftName (siftOf e.inSilico)),
    "\"polyphen\":" ++ str (polyphenName (polyphenOf e.inSilico)),
    "\"spliceaiHundredths\":" ++ optInt e.splice,
    "\"triggered\":" ++ strs (triggeredCodes e),
    "\"tally\":" ++ tallyJson (tallyOf e),
    "\"classification\":" ++ str (render (classOf e))
  ] ++ "}"

def tallyRow (t : Tally) : String :=
  "{" ++ String.intercalate "," [
    "\"tally\":" ++ tallyJson t,
    "\"classification\":" ++ str (render (classify t)),
    "\"rank\":" ++ toString (tierOf t)
  ] ++ "}"

def tableJson : String :=
  "{\"evidence\":[\n"
    ++ String.intercalate ",\n" (allEvidence.map evidenceRow)
    ++ "\n],\n\"tallies\":[\n"
    ++ String.intercalate ",\n" (allTallies.map tallyRow)
    ++ "\n]}\n"

end ClawBio.Acmg
