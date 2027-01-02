import ClawBio.GwasHarmonize.Rules

/-!
Renders the Lean model's answer for every input of the three
gwas-sumstats-harmonize spaces, in the exact spelling
`formal/scripts/export_gwas_sumstats_harmonize.py` writes, and compares it to
the committed file.

    cd formal/lean && lake env lean --run ../scripts/gwas_sumstats_harmonize_table.lean --check

The Python script is the writer: it derives the allele facts and the ambiguity
band from the shipped code and restates the classification, the resolution and
the alignment independently of both the skill and this model. This module only
checks, so `formal/gwas-sumstats-harmonize/expected.generated.json` sits between
three encodings of the same decision — the skill, the export script's
restatement and this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.GwasHarmonize

def target : System.FilePath := "../gwas-sumstats-harmonize/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def boolJson : Bool → String
  | true => "true"
  | false => "false"

def numJson : Option Int → String
  | none => "null"
  | some n => toString n

def strJson : Option String → String
  | none => "null"
  | some s => quoted s

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def rowJson (r : Row) : String :=
  obj [("ea", quoted (alleleText r.ea)),
       ("nea", quoted (alleleText r.nea)),
       ("eaf_thousandths", numJson r.eaf),
       ("beta_thousandths", numJson (some r.beta))]

def candidateJson (c : RefAllele) : String :=
  obj [("ref", quoted (alleleText c.ref)),
       ("alt", quoted (alleleText c.alt)),
       ("af_thousandths", numJson c.af)]

def classifyRows : List String :=
  allQuadruples.map fun q =>
    let (ea, nea, ref, alt) := q
    obj [("space", quoted "classify"),
         ("ea", quoted (alleleText ea)),
         ("nea", quoted (alleleText nea)),
         ("ref", quoted (alleleText ref)),
         ("alt", quoted (alleleText alt)),
         ("palindromic_pair", boolJson (isPalindromic ea nea)),
         ("case", quoted (caseName (classifyAlignment ea nea ref alt)))]

def resolveRows : List String :=
  allResolutionInputs.map fun input =>
    let ((ea, nea, ref, alt), eaf, af) := input
    obj [("space", quoted "resolve"),
         ("ea", quoted (alleleText ea)),
         ("nea", quoted (alleleText nea)),
         ("ref", quoted (alleleText ref)),
         ("alt", quoted (alleleText alt)),
         ("eaf_thousandths", numJson eaf),
         ("af_thousandths", numJson af),
         ("case", strJson ((resolvePalindromic ea nea eaf ref alt af).map caseName))]

/-- The outcome's name, the operation it applied, the row it leaves behind and
whether the EAF was filled from the reference. A dropped row leaves the row as
it was read. -/
def outcomeFields (r : Row) : Outcome → String × Option String × Row × Bool
  | Outcome.droppedNotInReference => ("dropped_not_in_reference", none, r, false)
  | Outcome.keptUnaligned kept => ("kept_unaligned", none, kept, false)
  | Outcome.droppedMismatch => ("dropped_mismatch", none, r, false)
  | Outcome.droppedPalindromicUnresolved => ("dropped_palindromic_unresolved", none, r, false)
  | Outcome.aligned op _ out filled => ("aligned", some (caseName op), out, filled)

def alignRows : List String :=
  allAlignmentInputs.map fun input =>
    let (dropUnmatched, r, cands) := input
    let (name, op, out, filled) := outcomeFields r (alignRow dropUnmatched r cands)
    obj [("space", quoted "align"),
         ("drop_unmatched", boolJson dropUnmatched),
         ("row", rowJson r),
         ("candidates", "[" ++ String.intercalate "," (cands.map candidateJson) ++ "]"),
         ("outcome", quoted name),
         ("op", strJson op),
         ("out_ea", quoted (alleleText out.ea)),
         ("out_nea", quoted (alleleText out.nea)),
         ("out_eaf_thousandths", numJson out.eaf),
         ("out_beta_thousandths", numJson (some out.beta)),
         ("eaf_filled", boolJson filled)]

def rows : List String := classifyRows ++ resolveRows ++ alignRows

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_gwas_sumstats_harmonize.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.GwasHarmonize
