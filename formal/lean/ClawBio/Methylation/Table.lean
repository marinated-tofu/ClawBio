import ClawBio.Methylation.Capacity

/-!
Renders the methylation model's two input spaces, and what the model answers for
each input, as the JSON that
`tests/formal/test_claw_methylation_cycle_conformance.py` replays through the
real Python.

The expected values are the **model's**, not the skill's: a table written by
running the Python would make the conformance test compare the implementation
with itself. `formal/scripts/export_claw_methylation_cycle.py` goes the other
way, carrying the skill's panel into Lean, and has its own `--check`.

It is written by hand rather than with a library, so this module pulls in
nothing beyond the model itself. Nothing in `Rules.lean` depends on it: the
rendering functions use Lean's String operations, which do not reduce in the
kernel.

    cd formal/lean
    lake env lean --run ../scripts/claw_methylation_cycle_table.lean
    cd formal/lean
    lake env lean --run ../scripts/claw_methylation_cycle_table.lean --check
-/

namespace ClawBio.Methylation

def esc (s : String) : String :=
  s.foldl (init := "") fun acc c =>
    acc ++ match c with
      | '"' => "\\\""
      | '\\' => "\\\\"
      | '\n' => "\\n"
      | c => c.toString

def jstr (s : String) : String := "\"" ++ esc s ++ "\""

def jnat : Option Nat → String
  | none => "null"
  | some k => toString k

def jbool : Bool → String
  | true => "true"
  | false => "false"

def jobool : Option Bool → String
  | none => "null"
  | some b => jbool b

def Impact.name : Impact → String
  | Impact.severelyReduced => "Severely Reduced"
  | Impact.moderatelyReduced => "Moderately Reduced"
  | Impact.withinNormalRange => "Within Normal Range"

def Bh4Status.name : Bh4Status → String
  | Bh4Status.critical => "CRITICAL - Severely Reduced"
  | Bh4Status.low => "LOW - Moderately Reduced"
  | Bh4Status.normal => "NORMAL - Within Normal Range"

/-- `INDETERMINATE` in the skill. -/
def indeterminate : String := "Indeterminate (incomplete MTHFR/MTRR coverage)"

def jimpact : Option Impact → String
  | none => jstr indeterminate
  | some b => jstr b.name

def callRows : List String :=
  allCallInputs.map fun (s, g) =>
    "{" ++ String.intercalate "," [
      "\"rsid\":" ++ jstr s.rsid,
      "\"genotype\":" ++ jstr g.render,
      "\"n_risk_alleles\":" ++ jnat (countRisk s g),
      "\"status\":" ++ jstr (statusOf s g).name,
      "\"activity_pct\":" ++ jnat ((countRisk s g).map (activity s))
    ] ++ "}"

/-- A risk count as the table writes it: `-1` for a SNP that was not assessed. -/
def jcount : Option Nat → String
  | none => "-1"
  | some k => toString k

def summaryRows : List String :=
  allInputs.map fun asm =>
    let r := analyse asm
    let cands := bh4Candidates asm
    let mcands := mthfrCandidates asm
    "{" ++ String.intercalate "," [
      "\"counts\":[" ++ String.intercalate "," (asm.map jcount) ++ "]",
      "\"net_methylation_capacity\":" ++ jnat r.nmc,
      "\"nmc_coverage_pct\":" ++ toString r.coverage,
      "\"bh4_axis_capacity\":" ++ jnat r.bh4,
      "\"mthfr_combined_activity\":" ++ jnat r.mthfr,
      "\"mthfr_compound_heterozygous\":" ++ jobool r.compoundHet,
      "\"dopamine_synthesis_impact\":" ++ jimpact r.dopamine,
      "\"serotonin_synthesis_impact\":" ++ jimpact r.serotonin,
      "\"bh4_status\":" ++ (match r.status with
                            | Sum.inl b => jstr b.name
                            | Sum.inr _ => jstr indeterminate),
      "\"mthfr_combined_range\":[" ++ toString (loOf mcands) ++ ","
        ++ toString (hiOf mcands) ++ "]",
      "\"bh4_axis_range\":[" ++ toString (loOf cands) ++ ","
        ++ toString (hiOf cands) ++ "]",
      -- The exact capacity is `num / den`; the test checks that the skill's own
      -- Fraction arithmetic lands on the same rounding.
      "\"num\":" ++ toString (loopNumerator asm + (match r.mthfr with
                                                   | some act => act * rs1801133.weight
                                                   | none => 0)),
      "\"den\":" ++ toString (loopDenominator asm + (match r.mthfr with
                                                     | some _ => rs1801133.weight
                                                     | none => 0))
    ] ++ "}"

def tableJson : String :=
  "{\n\"calls\":[" ++ String.intercalate ",\n" callRows ++ "],\n"
    ++ "\"summaries\":[" ++ String.intercalate ",\n" summaryRows ++ "]\n}\n"

def writeTable (args : List String) : IO UInt32 := do
  let path : System.FilePath := "../claw-methylation-cycle/expected.generated.json"
  let text := tableJson
  if args.contains "--check" then
    let current ← (do
      if ← path.pathExists then IO.FS.readFile path else pure "")
    if current != text then
      IO.eprintln s!"{path} is stale: run lake env lean --run \
../scripts/claw_methylation_cycle_table.lean"
      return 1
    return 0
  IO.FS.createDirAll path.parent.get!
  IO.FS.writeFile path text
  IO.println s!"wrote {callRows.length} call rows and \
{summaryRows.length} summary rows to {path}"
  return 0

end ClawBio.Methylation
