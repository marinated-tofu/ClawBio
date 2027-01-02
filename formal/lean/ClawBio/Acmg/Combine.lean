/-!
# The ACMG/AMP 2015 combining rules, in Lean

A mirror of `classify` in
`skills/clinical-variant-reporter/acmg_engine.py`: how the counts of triggered
criteria at each evidence strength become one of the five classes of Richards
et al. 2015, Table 5 (PMID 25741868).

The input here is the tally the engine has by the time `classify` starts — how
many triggered criteria there are at each of the seven strengths — because
that is all `classify` reads. `Criteria.lean` mirrors the layer above it, the
twelve automatable criteria that produce the tally, and
`tests/formal/test_clinical_variant_reporter_conformance.py` replays both
through the real Python.

Everything is `Nat`. There are no floats anywhere in `classify`, and the
answer is an inductive type rather than a `String` so that Lean's kernel can
reduce it (see `formal/README.md`, "Why the kernel cannot see strings"). The
exact strings the Python prints are produced by `render`, which no theorem
mentions.
-/

namespace ClawBio.Acmg

/-- The five classes, in the order the report ranks them. -/
inductive AcmgClass where
  | benign
  | likelyBenign
  | uncertain
  | likelyPathogenic
  | pathogenic
  deriving DecidableEq, Repr

/-- The class as a number, so a rule can say "never weaker than". Benign is 0
and Pathogenic is 4, so "moves toward pathogenic" is "the rank does not
fall". -/
def rank : AcmgClass → Nat
  | AcmgClass.benign => 0
  | AcmgClass.likelyBenign => 1
  | AcmgClass.uncertain => 2
  | AcmgClass.likelyPathogenic => 3
  | AcmgClass.pathogenic => 4

/-- The string `classify` returns, for the JSON the conformance test reads.
Nothing is proved about this function. -/
def render : AcmgClass → String
  | AcmgClass.benign => "Benign"
  | AcmgClass.likelyBenign => "Likely Benign"
  | AcmgClass.uncertain => "Uncertain Significance"
  | AcmgClass.likelyPathogenic => "Likely Pathogenic"
  | AcmgClass.pathogenic => "Pathogenic"

/-- How many triggered criteria there are at each evidence strength.
`pvs`/`ps`/`pm`/`pp` are the pathogenic strengths (very strong, strong,
moderate, supporting); `ba`/`bs`/`bp` are the benign ones (stand-alone,
strong, supporting). `classify` reads nothing else. -/
structure Tally where
  pvs : Nat
  ps : Nat
  pm : Nat
  pp : Nat
  ba : Nat
  bs : Nat
  bp : Nat
  deriving DecidableEq, Repr

/-- `pathogenic` in the Python: the list of triggered pathogenic criteria is
non-empty. -/
def pathAny (t : Tally) : Bool := 1 ≤ t.pvs + t.ps + t.pm + t.pp

/-- `benign` in the Python: the list of triggered benign criteria is
non-empty. -/
def benignAny (t : Tally) : Bool := 1 ≤ t.ba + t.bs + t.bp

/-- The eight Pathogenic combinations of Table 5. -/
def pathogenicCombination (t : Tally) : Bool :=
  (1 ≤ t.pvs && 1 ≤ t.ps)
    || (1 ≤ t.pvs && 2 ≤ t.pm)
    || (1 ≤ t.pvs && 1 ≤ t.pm && 1 ≤ t.pp)
    || (1 ≤ t.pvs && 2 ≤ t.pp)
    || (2 ≤ t.ps)
    || (1 ≤ t.ps && 3 ≤ t.pm)
    || (1 ≤ t.ps && 2 ≤ t.pm && 2 ≤ t.pp)
    || (1 ≤ t.ps && 1 ≤ t.pm && 4 ≤ t.pp)

/-- The six Likely Pathogenic combinations of Table 5. -/
def likelyPathogenicCombination (t : Tally) : Bool :=
  (1 ≤ t.pvs && 1 ≤ t.pm)
    || (1 ≤ t.ps && 1 ≤ t.pm)
    || (1 ≤ t.ps && 2 ≤ t.pp)
    || (3 ≤ t.pm)
    || (2 ≤ t.pm && 2 ≤ t.pp)
    || (1 ≤ t.pm && 4 ≤ t.pp)

/-- The two Likely Benign combinations of Table 5. -/
def likelyBenignCombination (t : Tally) : Bool :=
  (1 ≤ t.bs && 1 ≤ t.bp) || (2 ≤ t.bp)

/-- `classify`, branch for branch. The order matters and is the Python's:
BA1 first, then two strong benign, then the conflict rule, then Pathogenic,
Likely Pathogenic, Likely Benign, and Uncertain Significance as the
fall-through. -/
def classify (t : Tally) : AcmgClass :=
  if 1 ≤ t.ba then AcmgClass.benign
  else if 2 ≤ t.bs then AcmgClass.benign
  else if pathAny t && benignAny t then AcmgClass.uncertain
  else if pathogenicCombination t then AcmgClass.pathogenic
  else if likelyPathogenicCombination t then AcmgClass.likelyPathogenic
  else if likelyBenignCombination t then AcmgClass.likelyBenign
  else AcmgClass.uncertain

/-- The class of a tally, as a number. -/
def tierOf (t : Tally) : Nat := rank (classify t)

-- The enumerated tally space. Each strength runs from zero to one past the
-- largest value any Table 5 row reads, so every threshold in `classify` has a
-- value on each side of it. The twelve automatable criteria cannot produce
-- more than `pvs ≤ 1, ps ≤ 1, pm ≤ 3, pp ≤ 2, ba ≤ 1, bs ≤ 1, bp ≤ 3`; the
-- space is wider than that because `classify` is written for the whole
-- 28-criteria framework and a hand-curated criterion can raise any of them.

def pvsValues : List Nat := [0, 1]
def psValues : List Nat := [0, 1, 2]
def pmValues : List Nat := [0, 1, 2, 3]
def ppValues : List Nat := [0, 1, 2, 3, 4]
def baValues : List Nat := [0, 1]
def bsValues : List Nat := [0, 1, 2]
def bpValues : List Nat := [0, 1, 2]

/-- The enumerated tally space as a nested fold rather than a materialised
list, for the same reason as `Evidence.all` in `Criteria.lean`: a `decide`
over a materialised list makes the kernel hold every structure at once. -/
def Tally.all (p : Tally → Bool) : Bool :=
  pvsValues.all fun pvs =>
    psValues.all fun ps =>
      pmValues.all fun pm =>
        ppValues.all fun pp =>
          baValues.all fun ba =>
            bsValues.all fun bs =>
              bpValues.all fun bp =>
                p { pvs, ps, pm, pp, ba, bs, bp }

def Tally.any (p : Tally → Bool) : Bool :=
  pvsValues.any fun pvs =>
    psValues.any fun ps =>
      pmValues.any fun pm =>
        ppValues.any fun pp =>
          baValues.any fun ba =>
            bsValues.any fun bs =>
              bpValues.any fun bp =>
                p { pvs, ps, pm, pp, ba, bs, bp }

/-- How many leaves `Tally.all` visits. -/
def Tally.count : Nat :=
  (pvsValues.map fun _ =>
    (psValues.map fun _ =>
      (pmValues.map fun _ =>
        (ppValues.map fun _ =>
          (baValues.map fun _ =>
            (bsValues.map fun _ => bpValues.length).sum).sum).sum).sum).sum).sum

/-- The same space as a list, used only by the JSON emitter, which runs
compiled rather than in the kernel. -/
def allTallies : List Tally :=
  pvsValues.flatMap fun pvs =>
    psValues.flatMap fun ps =>
      pmValues.flatMap fun pm =>
        ppValues.flatMap fun pp =>
          baValues.flatMap fun ba =>
            bsValues.flatMap fun bs =>
              bpValues.map fun bp =>
                { pvs, ps, pm, pp, ba, bs, bp }

end ClawBio.Acmg
