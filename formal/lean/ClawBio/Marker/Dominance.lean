import ClawBio.Marker.Markers

/-!
# Marker dominance, in Lean

A mirror of the classification layer of
`skills/marker-dominance-mapper/marker_dominance_mapper.py`: `_region_for`,
which turns one spot's marker counts into a tissue-region label, and the
`hotspot` flag and the region-summary ordering `map_spots` derives from it.
CSV parsing, the SVG, the report and the reproducibility bundle are out of
scope; they carry no decision.

## Units

A level is a whole UMI count: one unit is one count, on `Int` rather than
`Float`, so the theorems in `Rules.lean` are about arithmetic the kernel can
settle. The `Int` choice also admits negative levels, which the shipped CSV
loader accepts, so the model can say what happens to them instead of assuming
them away. Non-integral levels (library-size-normalised expression) are out of
scope: the skill's demo data and its column names are raw counts.

`none` is a level the input does not give: Python reaches this with a CSV cell
of `nan` or `inf` coming out of `float()`, which `load_spots` accepts. It is
modelled as `none` rather than as a number because IEEE-754 makes every
comparison with NaN false, which is not the behaviour of any integer, and that
is exactly what `max` is standing on.

## Why structure instead of strings

`_region_for` ends in a dict lookup keyed by a marker name, and `map_spots`
tests region membership in a set of strings. Lean's `String` functions are
defined by well-founded recursion and do not reduce in the kernel, so the
model works on `Marker` and `Region` and renders to Python's exact strings in
`regionName`, which only the JSON emitter uses. Nothing in `Rules.lean`
depends on a string. `tests/formal/test_marker_conformance.py` replays every
input in `allInputs` through the real Python and requires the rendered region
and hotspot flag to match, so the structure is pinned to shipped behaviour.
-/

namespace ClawBio.Marker

/-- One marker's level for one spot. `none` is a cell `float()` turned into a
NaN or an infinity, which `load_spots` lets through. -/
abbrev Level := Option Int

/-- `b > a` as Python evaluates it inside `max`. Every comparison involving a
NaN is false, which is what `none` stands for here. -/
def gtL (x y : Level) : Bool :=
  match x, y with
  | some a, some b => decide (b < a)
  | _, _ => false

/-- CPython's `max(values, key=values.get)`: the first element is the
incumbent, and a later one only displaces it on a strict `>`. So the
comparison order, which is `MARKERS` order, is also the tie-break order, and a
NaN incumbent is never displaced. -/
def argmaxFrom : List (Marker × Level) → Marker × Level → Marker
  | [], best => best.1
  | p :: rest, best => argmaxFrom rest (if gtL p.2 best.2 then p else best)

/-- A spot's levels, one per marker, in `markers` order. -/
abbrev Spot := List Level

/-- Whether the spot gives one level per marker. A CSV row missing a marker
column never reaches `_region_for`: `load_spots` raises first. -/
def wellFormed (vs : Spot) : Bool := vs.length == markers.length

/-- The dominant marker, or `none` when the spot is not a full row. -/
def dominant (vs : Spot) : Option Marker :=
  if !wellFormed vs then none
  else match markers.zip vs with
    | [] => none
    | p :: rest => some (argmaxFrom rest p)

/-- `_region_for`. -/
def call (vs : Spot) : Option Region := (dominant vs).map markerRegion

/-- `map_spots`' `hotspot` flag. -/
def hotspot (vs : Spot) : Bool :=
  match call vs with
  | some r => isHotspot r
  | none => false

/-- The level the spot gives for one marker. -/
def valueOf (vs : Spot) (m : Marker) : Level :=
  match (markers.zip vs).find? (fun p => p.1 == m) with
  | some p => p.2
  | none => none

/-- The level the winner won with. -/
def winnerLevel (vs : Spot) : Level :=
  match dominant vs with
  | some m => valueOf vs m
  | none => none

/-- Every level the spot gives is a number. -/
def allDefined (vs : Spot) : Bool := vs.all Option.isSome

/-- More than one marker sits at the winning level, so the dominance call was
settled by position in `MARKERS` rather than by the data. -/
def tied (vs : Spot) : Bool :=
  (vs.filter (fun v => v == winnerLevel vs)).length > 1

/-- No marker was detected at all: every level is zero or below. -/
def noPositiveSignal (vs : Spot) : Bool :=
  vs.all (fun v => match v with | some a => decide (a ≤ 0) | none => false)

/-! ## Swapping two markers' levels

The counterpart of the genotype question "does `A/B` agree with `B/A`": the
label a spot gets should be a property of which marker dominates, so exchanging
two markers' levels should exchange their labels and nothing else. If the
answer depended on anything but the data, this is where it would show. -/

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

/-- `round(total / n, 2)`, in hundredths on `Int`: the mean total counts a
region reports. `map_spots` computes this by adding one float at a time; this
is the same quantity with the floats taken out. -/
def meanHundredths (counts : List Int) : Int :=
  if counts.length == 0 then 0 else (100 * counts.sum) / counts.length

/-! ## The input space -/

/-- Levels the rules are checked at: absent, negative, zero, and three
distinct positive counts. Three positives are enough for every ordering
pattern over four markers that matters here (a unique winner, a two-way tie at
the top, and a tie below the top), and zero and negative are the boundary the
skill's own validation does not enforce. -/
def levels : List Level := [none, some (-1), some 0, some 1, some 2, some 7]

/-- Every level vector of one entry per marker. -/
def allInputs : List Spot :=
  markers.foldl
    (fun acc _ => acc.flatMap fun pre => levels.map fun v => pre ++ [v])
    [[]]

/-- A spelling of a spot for the generated JSON: `-1` is not used as a
sentinel because negative counts are themselves in the space, so a missing
level is written as JSON `null`. -/
def levelJson : Level → String
  | none => "null"
  | some a => toString a

end ClawBio.Marker
