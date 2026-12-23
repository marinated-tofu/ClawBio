import ClawBio.Marker.Markers

/-!
# Marker dominance, in Lean

A mirror of the classification layer of
`skills/marker-dominance-mapper/marker_dominance_mapper.py`: `_check_level`,
which decides whether a spot can be scored at all, `_region_for`, which turns
one spot's marker counts into a tissue-region label, and the `hotspot` flag and
region-summary ordering `map_spots` derives from it. CSV parsing, the SVG, the
report and the reproducibility bundle are out of scope; they carry no decision.

## Units

A level is a whole UMI count: one unit is one count, on `Int` rather than
`Float`, so the theorems in `Rules.lean` are about arithmetic the kernel can
settle. `Int` admits negative levels, which a count cannot be, so the model can
prove they are refused instead of assuming them away. Non-integral levels
(library-size-normalised expression) are out of scope: the skill's demo data
and its column names are raw counts.

`none` is a level that is not a number: Python reaches this with a CSV cell of
`nan`, `inf` or `1e400`, all of which `float()` accepts. It is modelled as
`none` rather than as a number because IEEE-754 makes every comparison with a
NaN false, which is not the behaviour of any integer.

## Why structure instead of strings

`_region_for` ends in a dict lookup keyed by a marker name, and `map_spots`
tests region membership in a set of strings. Lean's `String` functions are
defined by well-founded recursion and do not reduce in the kernel, so the model
works on `Marker` and `Region` and renders to Python's exact strings in
`regionName`, which only the JSON emitter uses. Nothing in `Rules.lean` depends
on a string. `tests/formal/test_marker_conformance.py` replays every input in
`allInputs` through the real Python and requires the rendered region, the
hotspot flag and the accept/refuse decision to match.
-/

namespace ClawBio.Marker

/-- One marker's level for one spot. `none` is a cell `float()` turned into a
NaN or an infinity. -/
abbrev Level := Option Int

/-- A spot's levels, one per marker, in `markers` order. -/
abbrev Spot := List Level

/-- `y > x`, where a level that is not a number loses every comparison, as
IEEE-754 has it. Only used to say what `_check_level` prevents. -/
def gtL (x y : Level) : Bool :=
  match x, y with
  | some a, some b => decide (b < a)
  | _, _ => false

/-- Whether the spot gives one level per marker. A CSV row missing a marker
column never reaches `_region_for`: `load_spots` raises first. -/
def wellFormed (vs : Spot) : Bool := vs.length == markers.length

/-- `_check_level`: a level that is not a number, or is negative, is not a
count, and both `load_spots` and `map_spots` refuse the file. A row that is not
one level per marker is refused by the column check before that. -/
def rejects (vs : Spot) : Bool :=
  !wellFormed vs || vs.any fun v =>
    match v with
    | none => true
    | some a => decide (a < 0)

/-- The level the spot gives for one marker. -/
def valueOf (vs : Spot) (m : Marker) : Level :=
  match (markers.zip vs).find? (fun p => p.1 == m) with
  | some p => p.2
  | none => none

/-- Whether this marker's level is strictly above every other marker's.

`_region_for` takes the maximum level and collects the markers that hold it;
the region is read off only when exactly one does. Having exactly one marker at
the maximum is the same thing as having one marker strictly above all the
others, and this spelling is what makes the symmetry theorem in `Rules.lean`
provable for every input rather than only the enumerated ones. The conformance
test checks the two agree on the whole space. -/
def isStrictTop (vs : Spot) (m : Marker) : Bool :=
  markers.all fun m' => m' == m || gtL (valueOf vs m) (valueOf vs m')

/-- `_region_for`'s dominant marker: `none` when the file is refused, and
`none` when no marker is strictly above the others, which is the tie
`_region_for` reports as `unassigned`. -/
def dominantMarker (vs : Spot) : Option Marker :=
  if rejects vs then none else markers.find? (isStrictTop vs)

/-- What the skill does with one spot. `rejected` is `_check_level` raising,
so the row produces no output at all; every other spot gets a region, and
`Region.unassigned` is one of them. -/
inductive Call where
  | rejected
  | region (r : Region)
  deriving DecidableEq, Repr

/-- `_region_for`, including the `unassigned` branch. -/
def call (vs : Spot) : Call :=
  if rejects vs then Call.rejected
  else match dominantMarker vs with
    | some m => Call.region (markerRegion m)
    | none => Call.region unassigned

/-- `map_spots`' `hotspot` flag. A refused file produces no spot, and an
unassigned spot is not a hotspot. -/
def hotspot (vs : Spot) : Bool :=
  match call vs with
  | Call.region r => isHotspot r
  | Call.rejected => false

/-- Whether `_region_for` returns a reason alongside the region. It does
exactly when the region is `unassigned`. -/
def hasReason (vs : Spot) : Bool := call vs == Call.region unassigned

/-- Every level the spot gives is a number. -/
def allDefined (vs : Spot) : Bool := vs.all Option.isSome

/-- More than one marker sits at the highest level, so there is no dominant
marker to read a region from. -/
def tied (vs : Spot) : Bool :=
  !rejects vs && (markers.filter (isStrictTop vs)).isEmpty

/-- No marker was detected: every level is zero or below. -/
def noPositiveSignal (vs : Spot) : Bool :=
  vs.all fun v => match v with | some a => decide (a ≤ 0) | none => false

/-! ## Swapping two markers' levels

The counterpart of the genotype question "does `A/B` agree with `B/A`": the
label a spot gets should be a property of which marker dominates, so exchanging
two markers' levels should exchange their labels and nothing else. -/

def swapAt (i j : Nat) (vs : Spot) : Spot :=
  match vs[i]?, vs[j]? with
  | some a, some b => (vs.set i b).set j a
  | _, _ => vs

def markerAt (i : Nat) : Option Marker := markers[i]?

/-- Where a swap of positions `i` and `j` sends a marker. -/
def swapMarker (i j : Nat) (m : Marker) : Option Marker :=
  if markerAt i == some m then markerAt j
  else if markerAt j == some m then markerAt i
  else some m

def indexPairs : List (Nat × Nat) :=
  (List.range markers.length).flatMap fun i =>
    (List.range markers.length).filterMap fun j => if i < j then some (i, j) else none

/-! ## The region summary

`map_spots` groups spots by region and sorts the groups by
`(-spot_count, priority)`. Only the key matters here; the sort itself is
Python's `sorted`, and `Rules.lean` shows the key is enough to make the order
unique whatever algorithm applies it. -/

def summaryKey (count : Nat) (r : Region) : Int × Nat := (-(count : Int), regionPriority r)

/-- `round(math.fsum(totals) / n, 2)`, in hundredths on `Int`: the mean total
counts a region reports. `math.fsum` is exactly rounded, so this is the same
quantity with the floats taken out, and not an idealisation of a running sum. -/
def meanHundredths (counts : List Int) : Int :=
  if counts.length == 0 then 0 else (100 * counts.sum) / counts.length

/-! ## The input space -/

/-- Levels the rules are checked at: not a number, negative, zero, and three
distinct positive counts. Three positives cover every ordering pattern over
four markers that matters here (a unique winner, a two-way tie at the top, and a
tie below the top); zero and negative are the boundaries `_check_level` draws. -/
def levels : List Level := [none, some (-1), some 0, some 1, some 2, some 7]

/-- Every level vector of one entry per marker. -/
def allInputs : List Spot :=
  markers.foldl
    (fun acc _ => acc.flatMap fun pre => levels.map fun v => pre ++ [v])
    [[]]

/-- A spelling of a spot for the generated JSON: a level that is not a number
is written as JSON `null`, since negative counts are themselves in the space and
cannot double as a sentinel. -/
def levelJson : Level → String
  | none => "null"
  | some a => toString a

def callJson : Call → String
  | Call.rejected => "null"
  | Call.region r => "\"" ++ regionName r ++ "\""

end ClawBio.Marker
