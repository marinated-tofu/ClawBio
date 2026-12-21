import ClawBio.Marker.Rules

/-!
# Rules marker-dominance-mapper does not keep

Each rule below was written down before it was checked, and turned out to be
false of the shipped code. None of them is weakened here: the rule stands as it
was stated, is shown false over `allInputs`, and the spot that breaks it is
named so a reader can run it through the real Python. Each is reproduced live
against `skills/marker-dominance-mapper/marker_dominance_mapper.py` by a
property test in that skill's own tests directory; see the `xfail` tests in
`skills/marker-dominance-mapper/tests/test_marker_properties.py`.

All four come from one line:

    marker = max(values, key=values.get)

`max` takes the first element as the incumbent and replaces it only on a strict
`>`, so the winner of a tie is whichever marker `MARKERS` lists first, which is
EPCAM, whose region is `tumor_core`, which is a hotspot. The same mechanism
makes a NaN incumbent unbeatable, because every IEEE-754 comparison with NaN is
false. Nothing in the code distinguishes "EPCAM dominates" from "nothing
dominates" or from "EPCAM was not measured".

A fifth finding cannot be stated here. `map_spots` accumulates
`mean_total_counts` as a running `float`, so the mean a region reports depends
on the order the rows came in; `meanIsRowOrderIndependent` in `Rules.lean` is
the exact-arithmetic claim it fails. The model is deliberately on `Int`, so the
counterexample lives only on the Python side.

These are recorded, not patched. Which way the tie-break and the missing-value
case should go is a spatial-transcriptomics decision, not a refactor.
-/

namespace ClawBio.Marker

set_option maxRecDepth 1000000

/-! ## 1. A spot with a missing marker level still gets a confident region

A CSV cell of `nan`, `inf` or `1e400` passes `load_spots`, which only requires
`float()` to succeed. -/

/-- No marker was measured at all. -/
def allMissing : Spot := [none, none, none, none]

/-- EPCAM is missing and PTPRC is the only marker with any signal: the spot is
plainly immune, and the dropout is in the one column whose region is a
hotspot. -/
def epcamMissing : Spot := [none, some 7, some 1, some 1]

/-- **The rule**: a spot with a missing marker level never gets a confident
region. -/
theorem missingLevelNeverGetsAConfidentRegion :
    allInputs.all (fun vs => allDefined vs || (call vs).isNone) = false := by decide

/-- A spot with no marker measured at all is reported as tumour core, and
flagged as a hotspot. -/
theorem allMissingIsCalledTumourHotspot :
    call allMissing = some Region.tumorCore ∧ hotspot allMissing = true := by decide

/-- Worse: a spot that is unambiguously PTPRC-dominant among the markers it
has is reported as tumour core, because the missing EPCAM level is the
incumbent and no comparison can displace it. -/
theorem epcamDropoutOvercallsTumour :
    call epcamMissing = some Region.tumorCore ∧ hotspot epcamMissing = true := by decide

/-! ## 2. A spot with no unique dominant marker still gets a confident region -/

/-- A spot with no counts in any marker: background, or a spot outside the
tissue. -/
def flatSpot : Spot := [some 0, some 0, some 0, some 0]

/-- **The rule**: a spot whose top marker level is shared never gets a
confident region. -/
theorem tiedSpotNeverGetsAConfidentRegion :
    allInputs.all (fun vs => !tied vs || (call vs).isNone) = false := by decide

/-- An all-zero spot is reported as tumour core and flagged as a hotspot. -/
theorem flatSpotIsCalledTumourHotspot :
    call flatSpot = some Region.tumorCore ∧ hotspot flatSpot = true := by decide

/-! ## 3. A spot with no positive marker count is still called a tumour hotspot

`load_spots` checks only that each cell parses as a float, so negative levels
reach `_region_for`. -/

def negativeSpot : Spot := [some (-1), some (-2), some (-3), some (-4)]

/-- **The rule**: a spot with no positive marker count is never called a
tumour hotspot. -/
theorem noPositiveSignalIsNeverAHotspot :
    allInputs.all (fun vs => !noPositiveSignal vs || !hotspot vs) = false := by decide

theorem negativeSpotIsCalledTumourHotspot :
    call negativeSpot = some Region.tumorCore ∧ hotspot negativeSpot = true := by decide

/-! ## 4. Exchanging two markers' levels does not exchange their labels -/

/-- EPCAM and PTPRC at the same level, both above the rest. -/
def tieSpot : Spot := [some 7, some 7, some 1, some 1]

/-- **The rule**: exchanging two markers' levels exchanges their region
labels. `swapSymmetry` in `Rules.lean` shows this holds once findings 1 and 2
are excluded, so the failure is the tie-break and the NaN incumbent, not a
separate defect. -/
theorem swappingMarkersSwapsTheLabel :
    allInputs.all (fun vs =>
      indexPairs.all fun (i, j) =>
        dominant (swapAt i j vs) == (dominant vs).bind (swapMarker i j)) = false := by
  decide

/-- Swapping EPCAM's and PTPRC's levels leaves the call at `tumor_core`, so the
label is reporting the column order rather than the biology. -/
theorem tieSpotIgnoresTheSwap :
    call tieSpot = some Region.tumorCore
      ∧ call (swapAt 0 1 tieSpot) = some Region.tumorCore := by decide

end ClawBio.Marker
