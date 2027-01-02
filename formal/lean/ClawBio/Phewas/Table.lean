import ClawBio.Phewas.Rules

/-!
Renders the Lean model's answer for every input of the six snp-phewas spaces, in
the exact spelling `formal/scripts/export_snp_phewas.py` writes, and compares it
to the committed file.

    cd formal/lean && lake env lean --run ../scripts/snp_phewas_table.lean --check

The Python script is the writer: it derives the statuses, the no-comparison
priority order and the strand-ambiguous allele pairs from the shipped code and
restates `cell_signal`, `verdict`, `three_way`, `orient`/`apply` and
`classify_pairs` independently of both the skill and this model. This module only
checks, so `formal/snp-phewas/expected.generated.json` sits between three
encodings of the same decision — the skill, the export script's restatement and
this model — and any two of them drifting apart fails a check.
-/

namespace ClawBio.Phewas

def target : System.FilePath := "../snp-phewas/expected.generated.json"

def quoted (s : String) : String := "\"" ++ s ++ "\""

def numJson : Option Int → String
  | none => "null"
  | some n => toString n

def boolJson (b : Bool) : String := if b then "true" else "false"

def strJson : Option String → String
  | none => "null"
  | some s => quoted s

def obj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate "," (fields.map fun p => quoted p.1 ++ ":" ++ p.2) ++ "}"

def arr (xs : List String) : String := "[" ++ String.intercalate "," xs ++ "]"

/-- A signal, in the four fields the export script flattens it to. -/
def signalJson (s : Signal) : String :=
  obj [("tested", boolJson (isTested s)),
       ("significant", boolJson (isSignificant s)),
       ("sign", numJson ((signOf s).map signValue)),
       ("missing", strJson (match s with
                            | Signal.missing k => some (noComparisonName k)
                            | Signal.tested _ _ => none))]

def cellRows : List String :=
  allCells.map fun c =>
    obj [("space", quoted "cell"),
         ("status", strJson (c.map fun r => statusName r.status)),
         ("neglog10_p_hundredths", numJson (c.bind Row.neglogP)),
         ("beta", numJson (c.bind Row.beta)),
         ("signal", signalJson (cellSignal c))]

def verdictRows : List String :=
  allSignalPairs.map fun sp =>
    let ra := specRow sp.1
    let rb := specRow sp.2
    obj [("space", quoted "verdict"),
         ("a", signalJson sp.1),
         ("b", signalJson sp.2),
         ("a_status", quoted (statusName ra.status)),
         ("b_status", quoted (statusName rb.status)),
         ("a_neglog10_p_hundredths", numJson ra.neglogP),
         ("b_neglog10_p_hundredths", numJson rb.neglogP),
         ("a_beta", numJson ra.beta),
         ("b_beta", numJson rb.beta),
         ("verdict", quoted (verdictName (verdict sp.1 sp.2)))]

def threeWayRows : List String :=
  allSignalTriples.map fun t =>
    let rows := [specRow t.1, specRow t.2.1, specRow t.2.2]
    obj [("space", quoted "three_way"),
         ("a", signalJson t.1),
         ("b", signalJson t.2.1),
         ("c", signalJson t.2.2),
         ("statuses", arr (rows.map fun r => quoted (statusName r.status))),
         ("neglog10_p_hundredths", arr (rows.map fun r => numJson r.neglogP)),
         ("betas", arr (rows.map fun r => numJson r.beta)),
         ("three_way", quoted (threeWayName (threeWayClass t.1 t.2.1 t.2.2))),
         ("three_way_pair", match threeWayPair t.1 t.2.1 t.2.2 with
                            | none => "null"
                            | some (i, j) => arr [toString i, toString j])]

def orientationRows : List String :=
  allOrientations.map fun a =>
    let o := orient a.1 a.2.1 a.2.2.1 a.2.2.2
    obj [("space", quoted "orientation"),
         ("src_ref", quoted (baseName a.1)),
         ("src_alt", quoted (baseName a.2.1)),
         ("tgt_ref", quoted (baseName a.2.2.1)),
         ("tgt_alt", quoted (baseName a.2.2.2)),
         ("matches", boolJson o.matched),
         ("flip", boolJson o.flip),
         ("palindromic", boolJson o.palindromic),
         ("withheld", boolJson o.withheld)]

def orientedRows : List String :=
  allOrientedInputs.map fun i =>
    let r := rowOf i
    obj [("space", quoted "oriented"),
         ("src_ref", quoted (baseName i.alleles.1)),
         ("src_alt", quoted (baseName i.alleles.2.1)),
         ("tgt_ref", quoted (baseName i.alleles.2.2.1)),
         ("tgt_alt", quoted (baseName i.alleles.2.2.2)),
         ("source_status", quoted (statusName i.status)),
         ("source_beta", numJson i.sourceBeta),
         ("source_direction_withheld", boolJson i.sourceWithheld),
         ("status", quoted (statusName r.status)),
         ("beta", numJson r.beta),
         ("neglog10_p_hundredths", numJson r.neglogP),
         ("flip_applied", boolJson (flipApplied i.alleles.1 i.alleles.2.1 i.alleles.2.2.1
           i.alleles.2.2.2 i.status i.sourceWithheld)),
         ("direction_withheld", boolJson (directionWithheld i.alleles.1 i.alleles.2.1
           i.alleles.2.2.1 i.alleles.2.2.2 i.status i.sourceWithheld)),
         ("signal", signalJson (cellSignal (some r)))]

def pairNameJson (p : Pair) : String :=
  arr [quoted (pairName p).1, quoted (pairName p).2]

def pairsRows : List String :=
  allOverlaps.map fun o =>
    obj [("space", quoted "pairs"),
         ("overlap_ab", boolJson o.ab),
         ("overlap_ac", boolJson o.ac),
         ("overlap_bc", boolJson o.bc),
         ("compared", arr ((comparedPairs o).map pairNameJson)),
         ("excluded", arr ((excludedPairs o).map pairNameJson)),
         ("three_way_withheld", boolJson (threeWayWithheld o))]

def rows : List String :=
  cellRows ++ verdictRows ++ threeWayRows ++ orientationRows ++ orientedRows ++ pairsRows

def render : String := "[" ++ String.intercalate ",\n" rows ++ "]\n"

def writeTable (args : List String) : IO UInt32 := do
  if args.contains "--check" then
    let current ← IO.FS.readFile target
    if current != render then
      IO.eprintln s!"{target} disagrees with the Lean model: regenerate with \
        python formal/scripts/export_snp_phewas.py and rebuild the proofs"
      return 1
    IO.println s!"{target} agrees with the Lean model ({rows.length} rows)"
    return 0
  IO.FS.writeFile target render
  IO.println s!"wrote {rows.length} rows to {target}"
  return 0

end ClawBio.Phewas
