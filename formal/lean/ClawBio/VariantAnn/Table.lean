import ClawBio.VariantAnn.Priority

/-!
Renders the variant-annotation priority model's input space and its answers as
JSON, for `tests/formal/test_variant_annotation_conformance.py` to replay
through the real Python.

    cd formal/lean && lake env lean --run ../scripts/variant_annotation_table.lean
    cd formal/lean && lake env lean --run ../scripts/variant_annotation_table.lean --check

The Lean model is the source of the expected answers, not the Python: a file
written by the code under test would make the conformance test a tautology.
`formal/scripts/export_variant_annotation.py` goes the other way and generates
`Thresholds.lean` from the real Python.

Nothing in this file is proved about.
-/

namespace ClawBio.VariantAnn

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

def sigName : Sig → String
  | Sig.absent => "absent"
  | Sig.pathogenic => "pathogenic"
  | Sig.likelyPathogenic => "likely_pathogenic"
  | Sig.pathogenicSlashLikelyPathogenic => "pathogenic_slash_likely_pathogenic"
  | Sig.benign => "benign"
  | Sig.likelyBenign => "likely_benign"
  | Sig.uncertainSignificance => "uncertain_significance"
  | Sig.conflictingInterpretations => "conflicting_interpretations"
  | Sig.conflictingInterpretationsWithPathogenic => "conflicting_with_pathogenic"
  | Sig.benignWithPathogenic => "benign_with_pathogenic"
  | Sig.riskFactor => "risk_factor"
  | Sig.drugResponse => "drug_response"

def row (a : Annotation) : String :=
  "{" ++ String.intercalate "," [
    "\"impactTier\":" ++ str (impactName a.impact),
    "\"sig\":" ++ str (sigName a.sig),
    "\"clinvarSignificance\":" ++ str (sigText a.sig),
    "\"afMillionths\":" ++ optInt a.af,
    "\"outlier\":" ++ bool a.outlier,
    "\"severityRank\":" ++ toString a.severity,
    "\"clinvarBucket\":" ++ str (bucketName (bucketOf a)),
    "\"isRare\":" ++ bool (isRare a),
    "\"clinicallyRelevant\":" ++ bool (clinicallyRelevant a),
    "\"priorityScore\":" ++ toString (score a),
    "\"priorityBucket\":" ++ str (tierName (tier a)),
    "\"reviewReasons\":[" ++ String.intercalate ","
        ((reasons a).map (fun r => str (reasonName r))) ++ "]"
  ] ++ "}"

def tableJson : String :=
  "[" ++ String.intercalate ",\n" (allAnnotations.map row) ++ "]\n"

end ClawBio.VariantAnn
