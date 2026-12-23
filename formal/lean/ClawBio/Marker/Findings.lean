import ClawBio.Marker.Rules

/-!
# The findings, and why they can no longer happen

Five rules were written down before they were checked and were false of the
code as it shipped. All five have been fixed in
`skills/marker-dominance-mapper/marker_dominance_mapper.py`. Nothing here
records an outstanding defect; what it records is the exact input that used to
break each rule, as a theorem about the fixed behaviour, so a regression fails
the build rather than going quiet.

All four of the modelled findings came from one line:

    marker = max(values, key=values.get)

`max` takes the first element as the incumbent and replaces it only on a strict
`>`, so the winner of a tie was whichever marker `MARKERS` lists first, which is
EPCAM, whose region is `tumor_core`, which is a hotspot. The same mechanism made
a NaN incumbent unbeatable, because every IEEE-754 comparison with a NaN is
false. Nothing distinguished "EPCAM dominates" from "nothing dominates" or from
"EPCAM was not measured".

The fix refuses a level that is not a finite non-negative count, and reports a
shared maximum as `unassigned` with a reason instead of resolving it by column
order. The general rules are in `Rules.lean`:
`notANumberIsRefused`, `negativeCountIsRefused`, `tiedSpotIsUnassigned`,
`tiedSpotIsNeverAHotspot`, `dominantIsStrictTop`, `strictTopIsUnique` and
`swapSymmetry`.

The fifth finding was never statable here: `map_spots` accumulated
`mean_total_counts` as a running `float`, so the mean a region reported depended
on row order. It now sums with `math.fsum`, which is exactly rounded;
`meanIsRowOrderIndependent` is the claim it failed, and
`test_mean_total_counts_is_row_order_independent` in the skill's own tests is
the case that used to move.
-/

namespace ClawBio.Marker

set_option maxRecDepth 1000000

/-! ## 1. A spot with no marker measured -/

/-- No marker measured at all. Was: `tumor_core`, `hotspot = true`. -/
def allMissing : Spot := [none, none, none, none]

/-- EPCAM missing and PTPRC the only marker with signal: plainly immune, and
the dropout is in the one column whose region is a hotspot. Was: `tumor_core`,
`hotspot = true`. -/
def epcamMissing : Spot := [none, some 7, some 1, some 1]

theorem allMissingIsRefused : call allMissing = Call.rejected := by decide

theorem epcamDropoutIsRefused : call epcamMissing = Call.rejected := by decide

/-! ## 2. A spot with no dominant marker -/

/-- Background, or a spot off the tissue. Was: `tumor_core`,
`hotspot = true`. -/
def flatSpot : Spot := [some 0, some 0, some 0, some 0]

theorem flatSpotIsUnassigned :
    call flatSpot = Call.region unassigned ∧ hotspot flatSpot = false := by decide

/-! ## 3. A spot with no positive count -/

def negativeSpot : Spot := [some (-1), some (-2), some (-3), some (-4)]

theorem negativeSpotIsRefused : call negativeSpot = Call.rejected := by decide

/-! ## 4. Exchanging two markers' levels -/

/-- EPCAM and PTPRC at the same level, both above the rest. Was: `tumor_core`
either way round, so the label reported the column order rather than the
data. -/
def tieSpot : Spot := [some 7, some 7, some 1, some 1]

theorem tieSpotAgreesUnderTheSwap :
    call tieSpot = Call.region unassigned
      ∧ call (swapAt 0 1 tieSpot) = Call.region unassigned := by decide

/-- And a spot that does have a dominant marker moves with the swap, which is
what the symmetry is for. -/
theorem dominantSpotMovesUnderTheSwap :
    call [some 7, some 1, some 1, some 1] = Call.region (markerRegion Marker.epcam)
      ∧ call (swapAt 0 1 [some 7, some 1, some 1, some 1])
          = Call.region (markerRegion Marker.ptprc) := by decide

end ClawBio.Marker
