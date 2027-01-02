import ClawBio.Igv.Thresholds

/-!
# igv-validator's read-level verdict, in Lean

A mirror of `flag_variant` in `skills/igv-validator/igv_validator.py`: the
function that turns integer read counts at one position — tumor depth and
supporting reads, how those reads sit on the two strands and how near the read
ends they are, the normal's depth and support, and the caller's own reported
counts — into a list of flags and one of four verdicts: `supported`, `flagged`,
`insufficient` or `no_coverage`.

## Why this decision is worth proving

The verdict is what a reviewer reads instead of looking at the pileup. The two
ways to get it wrong are symmetrical: calling a position `insufficient` when
there are no reads there at all says the evidence is weak when there is no
evidence, and calling it `supported` on a handful of reads says the opposite.

## Units

Read counts are `Nat`: whole reads, or whole fragments for a structural
variant, which is the unit `count_variant` answers in. Percentages are a whole
number of tenths of a percentage point, which is what `_pct` rounds its figures
to, so the third-allele percentage the model carries is the number the Python
computes rather than a ratio it would have to divide again. Ratios inside the
rules are compared by cross-multiplication and never divided, so
`100 * alt / depth < MIN_VAF` becomes `1000 * alt < minVafTenths * depth` and
the boundary is exact. Every threshold is exported from the module by
`formal/scripts/export_igv_validator.py`.

## What is outside the model

Reading the BAMs — the pileup, the CIGAR matching, the soft-clip rescue, the
split-read and discordant-pair lookups — and therefore every count in the
input. `flag_depth_outliers`, which compares one variant's depth with the run's
median and so is a decision about a *set* of variants rather than one, and
which only ever turns `supported` into `flagged`. The copy-number verdict, the
screenshots, the report and the summary vocabulary. Each is recorded in
`formal/invariants/igv-validator.json`.

## Why structure instead of strings

`flag_variant` appends flag names to a list and returns a status string. Lean's
`String` functions do not reduce in the kernel, so the model works on `Flag` and
`Status`, with the exact strings the Python prints reached only through
`flagName` and `statusName`, which the JSON emitter uses.
-/

namespace ClawBio.Igv

/-- The flags `flag_variant` raises, in the order it appends them. -/
inductive Flag where
  | normalSupport
  | lowSupport
  | lowVaf
  | strandBias
  | readEnd
  | lowDepth
  | germlineSite
  | callerDisagrees
  /-- Not one of the eight: the answer when there is nothing to judge. -/
  | noCoverage
  deriving DecidableEq, Repr

def flagName : Flag → String
  | Flag.normalSupport => "normal_support"
  | Flag.lowSupport => "low_support"
  | Flag.lowVaf => "low_vaf"
  | Flag.strandBias => "strand_bias"
  | Flag.readEnd => "read_end"
  | Flag.lowDepth => "low_depth"
  | Flag.germlineSite => "germline_site"
  | Flag.callerDisagrees => "caller_disagrees"
  | Flag.noCoverage => "no_coverage"

/-- The eight rules, in the fixed order `flag_variant` tests them. -/
def flagOrder : List Flag :=
  [Flag.normalSupport, Flag.lowSupport, Flag.lowVaf, Flag.strandBias, Flag.readEnd,
    Flag.lowDepth, Flag.germlineSite, Flag.callerDisagrees]

/-- The verdict. -/
inductive Status where
  | supported
  | flagged
  | insufficient
  | noCoverage
  deriving DecidableEq, Repr

def statusName : Status → String
  | Status.supported => "supported"
  | Status.flagged => "flagged"
  | Status.insufficient => "insufficient"
  | Status.noCoverage => "no_coverage"

/-- How far towards "the reads support this call" a verdict is. Three levels, not
four: `insufficient` and `no_coverage` both say the reads do not establish the
call, and they are deliberately not ordered against each other. That they are
never the *same* answer is a separate rule — `noCoverageIsNeverTheAnswerForReads`
— rather than something this order asserts. -/
def supportRank : Status → Nat
  | Status.supported => 2
  | Status.flagged => 1
  | Status.insufficient => 0
  | Status.noCoverage => 0

/-- The tumor's counts at one position, as `count_variant` returns them. -/
structure Counts where
  depth : Nat
  /-- Supporting reads, or supporting fragments for a structural variant. -/
  alt : Nat
  /-- How many of those are on the forward strand; the rest are on the reverse. -/
  altFwd : Nat
  /-- How many carry the alt base within `READ_END_BP` of a read end. -/
  altNearEnd : Nat
  deriving DecidableEq, Repr

def Counts.altRev (c : Counts) : Nat := c.alt - c.altFwd

/-- The normal's counts. `other_allele_pct` is carried in tenths of a percentage
point, which is the figure `_pct` produced. -/
structure NormalCounts where
  depth : Nat
  alt : Nat
  otherTenths : Nat
  deriving DecidableEq, Repr

/-- The caller's own counts from the VCF `AD` field, with the VAF it implies in
tenths of a percentage point. The export script refuses a probe whose VAF is not
exactly a tenth, so this is the number `_pct` would return. -/
structure CallerCounts where
  alt : Nat
  depth : Nat
  vafTenths : Nat
  deriving DecidableEq, Repr

/-- One position as `flag_variant` sees it. `n = none` is a tumor-only run, in
which every normal-based rule is skipped rather than assumed to pass. -/
structure Input where
  /-- A structural variant, whose support is fragments: the strand and read-end
      rules do not apply, as `not v.is_sv` says in the Python. -/
  isSv : Bool
  t : Counts
  n : Option NormalCounts
  caller : Option CallerCounts
  deriving DecidableEq, Repr

def absInt (x : Int) : Int := if x < 0 then -x else x

/-- `caller_disagrees`: the caller's own counts and the BAM's tell different
stories. The percentage comparison is cross-multiplied, so the
`CALLER_VAF_DIFF` boundary is exact rather than a float neighbour of it. -/
def callerDisagrees (t : Counts) : Option CallerCounts → Bool
  | none => false
  | some c =>
    if c.depth == 0 then false
    else
      decide (absInt (pctScale * 100 * (t.alt : Int) - (c.vafTenths : Int) * (t.depth : Int))
                > callerVafDiffTenths * (t.depth : Int))
        || (decide (minSupport ≤ c.alt) && decide (t.alt = 0))

/-- Whether one rule fires. Each is the Python's own test, with its ratio
cross-multiplied. -/
def fires : Flag → Input → Bool
  | Flag.normalSupport, i => match i.n with | none => false | some n => decide (0 < n.alt)
  | Flag.lowSupport, i => decide (i.t.alt < minSupport)
  | Flag.lowVaf, i =>
    decide (pctScale * 100 * (i.t.alt : Int) < minVafTenths * (i.t.depth : Int))
  | Flag.strandBias, i =>
    !i.isSv && decide (strandMin ≤ i.t.alt) && decide (min i.t.altFwd i.t.altRev = 0)
  | Flag.readEnd, i => !i.isSv && decide (0 < i.t.alt) && decide (i.t.alt < 2 * i.t.altNearEnd)
  | Flag.lowDepth, i =>
    decide (i.t.depth < lowDepth)
      || (match i.n with | none => false | some n => decide (n.depth < lowDepth))
  | Flag.germlineSite, i =>
    match i.n with | none => false | some n => decide (germlineOtherTenths ≤ (n.otherTenths : Int))
  | Flag.callerDisagrees, i => callerDisagrees i.t i.caller
  | Flag.noCoverage, i => decide (i.t.depth = 0)

/-- The flags, in the fixed rule order. With no tumor reads there is nothing to
judge and the list is the single `no_coverage` flag, which is why it is not one
of the eight. -/
def flagsOf (i : Input) : List Flag :=
  if i.t.depth = 0 then [Flag.noCoverage] else flagOrder.filter (fun f => fires f i)

/-- The verdict. Too few supporting reads settles it before the flags are
consulted, as in the Python, so `insufficient` is never overridden by a flag. -/
def statusOf (i : Input) : Status :=
  if i.t.depth = 0 then Status.noCoverage
  else if i.t.alt < minSupport then Status.insufficient
  else if flagsOf i = [] then Status.supported
  else Status.flagged

/-! ## Adding one read

The two comparisons the monotonicity rules are about. Both add exactly one read
at the position, so the depth goes up by one in each; they differ in whether
that read supports the call. -/

/-- One more supporting read that carries no artifact signal: it goes on the
strand that has fewer supporting reads, so it cannot create a single-strand
pattern, and it does not carry the alt base near a read end. -/
def withExtraSupport (i : Input) : Input :=
  { i with
    t := { depth := i.t.depth + 1, alt := i.t.alt + 1,
           altFwd := if 2 * i.t.altFwd ≤ i.t.alt then i.t.altFwd + 1 else i.t.altFwd,
           altNearEnd := i.t.altNearEnd } }

/-- One more supporting read on the strand the others are already on. This is the
read that can make a call look worse rather than better, and
`theOnlyWaySupportHurtsIsTheStrandGate` says where. -/
def withExtraBiasedSupport (i : Input) : Input :=
  { i with
    t := { i.t with depth := i.t.depth + 1, alt := i.t.alt + 1,
                    altFwd := i.t.altFwd + 1 } }

/-- One more read at the locus that does not support the call. -/
def withExtraContradiction (i : Input) : Input :=
  { i with t := { i.t with depth := i.t.depth + 1 } }

/-! ## The input spaces

Two, pinned by `inputCount` and `inputsComplete` in `Rules.lean`. -/

/-- Tumor `(depth, supporting reads)` pairs: each threshold's own value and one
step either side. `(0, 0)` is no coverage; 9, 10 and 11 straddle `LOW_DEPTH`;
2, 3 and 4 straddle `MIN_SUPPORT` and `STRAND_MIN`; `(20, 1)` is exactly
`MIN_VAF` and `(21, 1)` one read short of it, and `(60, 3)`/`(61, 3)` are the
same boundary where the support is not itself the question. -/
def depthAltPairs : List (Nat × Nat) :=
  [(0, 0), (1, 0), (1, 1), (9, 3), (10, 0), (10, 1), (10, 2), (10, 3), (10, 4), (10, 5),
    (20, 1), (21, 1), (60, 3), (61, 3)]

/-- All supporting reads on one strand, or split between the two. -/
def strandSplits : List Bool := [true, false]

/-- No supporting read near a read end, half of them — which is the boundary and
not a majority — or all of them. -/
def readEndShares : List Nat := [0, 1, 2]

def altFwdFor (oneStrand : Bool) (alt : Nat) : Nat := if oneStrand then alt else alt / 2

def nearEndFor (share alt : Nat) : Nat :=
  if share = 0 then 0 else if share = 1 then alt / 2 else alt

/-- Whether the variant is a structural one, whose support is fragments. -/
def svValues : List Bool := [false, true]

/-- One tumor, from a count pair, a strand pattern and a read-end pattern. -/
def tumorOf (p : Nat × Nat) (oneStrand : Bool) (share : Nat) : Counts :=
  { depth := p.1, alt := p.2, altFwd := altFwdFor oneStrand p.2,
    altNearEnd := nearEndFor share p.2 }

/-- Every modelled tumor: 14 count pairs by 2 strand patterns by 3 read-end
patterns. -/
def tumorCounts : List Counts :=
  depthAltPairs.flatMap fun p =>
    strandSplits.flatMap fun oneStrand =>
      readEndShares.map fun share => tumorOf p oneStrand share

/-- The normal: absent, which is a tumor-only run, or one of twelve. 199 and 200
tenths are either side of `GERMLINE_OTHER`, whose test is inclusive. -/
def normalProbes : List (Option NormalCounts) :=
  none :: ([0, 9, 50].flatMap fun depth =>
    [0, 1].flatMap fun alt =>
      [199, 200].map fun other =>
        some { depth := depth, alt := alt, otherTenths := other })

/-- The caller's counts: absent, and four whose VAF is exact in tenths. -/
def callerProbes : List (Option CallerCounts) :=
  [none,
   some { alt := 0, depth := 20, vafTenths := 0 },
   some { alt := 1, depth := 20, vafTenths := 50 },
   some { alt := 10, depth := 20, vafTenths := 500 },
   some { alt := 3, depth := 10, vafTenths := 300 }]

abbrev Pred := Input → Bool

/-- Quantification over the verdict space, as nested `List.all` rather than one
materialised list: the kernel overflows its stack walking 6,552 inputs as a
list, and `formal/README.md` says to quantify this way instead. `Inputs.count`
and `Inputs.countWhere` are the matching folds, so a rule, a size and a count
all range over the same enumeration. -/
def Inputs.all (p : Pred) : Bool :=
  svValues.all fun isSv =>
    depthAltPairs.all fun dp =>
      strandSplits.all fun oneStrand =>
        readEndShares.all fun share =>
          normalProbes.all fun n =>
            p { isSv := isSv, t := tumorOf dp oneStrand share, n := n, caller := none }

def Inputs.any (p : Pred) : Bool := !Inputs.all (fun i => !p i)

def Inputs.count : Nat :=
  svValues.foldl (init := 0) fun n _ => n +
    depthAltPairs.foldl (init := 0) fun n _ => n +
      strandSplits.foldl (init := 0) fun n _ => n +
        readEndShares.foldl (init := 0) fun n _ => n +
          normalProbes.foldl (init := 0) fun n _ => n + 1

def Inputs.countWhere (p : Pred) : Nat :=
  svValues.foldl (init := 0) fun n isSv => n +
    depthAltPairs.foldl (init := 0) fun n dp => n +
      strandSplits.foldl (init := 0) fun n oneStrand => n +
        readEndShares.foldl (init := 0) fun n share => n +
          normalProbes.foldl (init := 0) fun n nrm => n +
            (if p { isSv := isSv, t := tumorOf dp oneStrand share, n := nrm, caller := none }
              then 1 else 0)

/-- The same for the caller space: every tumor against every caller report. -/
def Inputs.allCaller (p : Pred) : Bool :=
  depthAltPairs.all fun dp =>
    strandSplits.all fun oneStrand =>
      readEndShares.all fun share =>
        callerProbes.all fun c =>
          p { isSv := false, t := tumorOf dp oneStrand share, n := none, caller := c }

def Inputs.anyCaller (p : Pred) : Bool := !Inputs.allCaller (fun i => !p i)

def Inputs.callerCount : Nat :=
  depthAltPairs.foldl (init := 0) fun n _ => n +
    strandSplits.foldl (init := 0) fun n _ => n +
      readEndShares.foldl (init := 0) fun n _ => n +
        callerProbes.foldl (init := 0) fun n _ => n + 1

def Inputs.callerCountWhere (p : Pred) : Nat :=
  depthAltPairs.foldl (init := 0) fun n dp => n +
    strandSplits.foldl (init := 0) fun n oneStrand => n +
      readEndShares.foldl (init := 0) fun n share => n +
        callerProbes.foldl (init := 0) fun n c => n +
          (if p { isSv := false, t := tumorOf dp oneStrand share, n := none, caller := c }
            then 1 else 0)

/-- Every tumor against every normal, as an SV and not, with no caller counts.
The same enumeration as `Inputs.all`, materialised for the table emitter in
`Table.lean`, which is compiled rather than kernel-reduced. -/
def baseInputs : List Input :=
  [false, true].flatMap fun isSv =>
    tumorCounts.flatMap fun t =>
      normalProbes.map fun n => { isSv := isSv, t := t, n := n, caller := none }

/-- The verdict space: every base input, and the same input with one more
supporting read and with one more contradicting read, so the conformance test
replays both sides of every monotonicity comparison rather than only the
starting points. -/
def allInputs : List Input :=
  baseInputs ++ baseInputs.map withExtraSupport ++ baseInputs.map withExtraContradiction

/-- The caller space: every tumor against every caller report, tumor-only and
not an SV, because `caller_disagrees` reads only the tumor's counts. -/
def allCallerInputs : List Input :=
  tumorCounts.flatMap fun t =>
    callerProbes.map fun c => { isSv := false, t := t, n := none, caller := c }

end ClawBio.Igv
