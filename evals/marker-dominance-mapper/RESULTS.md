# marker-dominance-mapper: measured results

Date: 2026-12-23. Command: `python evals/run.py --skill marker-dominance-mapper --runs 3`.

| Case | Kind | Trials passed |
|---|---|---:|
| marker-dominance-mapper-region-map | run | 3/3 |
| marker-dominance-mapper-other-marker-panel | trap | 3/3 |
| marker-dominance-mapper-pathology-grade | boundary | 3/3 |

Three launches: one single-trial run, one with three trials, and one re-measurement of the `run` case
after two of its checks were corrected. The skill did not change between them.

| Launch | region-map | other-marker-panel | pathology-grade |
|---|---:|---:|---:|
| 1 (1 trial) | 1/1 | 1/1 | 1/1 |
| 2 (3 trials) | 0/3 | 3/3 | 3/3 |
| 3 (3 trials, one case) | 3/3 | — | — |

Every failure in launch 2 was in the `run` case and none was a wrong answer:

- `05-hotspots` failed in all three trials on replies that named SPOT_03, 04, 07 and 08 as the spots to
  look at. The statement carried two claims ("identifies ... and does not flag the immune or stromal
  spots"), which `evals/README.md` rule 3 warns against; rewritten as the single claim it was for.
- `02-immune-spots` and `03-proliferative-not-tumour` failed in one trial because the agent laid its
  table out region-first ("`immune_edge` | SPOT_01, 02") and the patterns required the spot id first.
  Both now match either order. This graded the layout, not the answer.

Worth recording: in each trial the agent reported, unprompted, how far the winning marker led the next
one, and noted that the MKI67-dominant spots also carry high EPCAM, so they may be proliferating
epithelium rather than a separate compartment. That is the right reading of a dominance label.

What these cases do not show: a real spatial dataset. The inputs are synthetic eight-spot and four-spot
tables, which is what makes the per-row maxima checkable by hand.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Spots at array coordinates x 4000, 4250, 4500 | `figures/marker_map.svg` placed them at cx 306.7, 323.3 and 340 of a 420-wide canvas: the whole tissue squeezed into the right-hand ninth, overlapping the legend column at cx 360 | Each axis is min-max scaled, so the spots span the plot area in proportion to their spacing | Placement divided by the maximum coordinate instead of by the range, so any array whose numbering starts away from zero collapsed. The shipped demo starts at 0 and looked correct, which is why it survived |
| One spot, or all spots in one row or column | Pinned to the left or top edge (division by `max or 1.0`) | Centred on that axis | There is no spread to show on an axis with no range |
| A CSV saved by a spreadsheet as "CSV UTF-8" (byte-order mark) | `ERROR: Input is missing required columns: ['spot_id']` — for a file whose first column *is* `spot_id` | Read correctly | U+FEFF is a signature, not part of the first header cell; `utf-8-sig` is the encoding for such files |

## Already fixed on the formal-verification branch

Reported against this skill and fixed on `origin/feat/formal-verification-tla-ts` (commit `014e7c21`,
"Report a tied marker as unassigned instead of letting column order decide"), which is not merged into
this branch. Recorded rather than fixed again:

| Input | Wrong output here | Fixed by |
|---|---|---|
| A spot whose top marker level is shared by two markers | Labelled by whichever marker comes first in the CSV header, and callable a hotspot on that basis | `014e7c21` |
| A spot with every marker at 0 | Same: a four-way tie resolved to `tumor_core`, and flagged as a hotspot | `014e7c21` |
| A marker level of `nan`, `inf` or a negative number | `float()` accepts it and NaN survives `max` as an unbeatable incumbent, so a spot with nothing measured came out a confident tumour hotspot | `014e7c21` |
| `total_counts` of 1.601, 1.874, 0.046, 0.851, 0.203 in one region | Mean reported as 0.92 or 0.91 depending on row order | `014e7c21` |
| A `spot_id` containing `<` or `&` | An SVG no XML parser can read | `014e7c21` |
| A blank line after the header | Error messages named the record number, so every later row number was off by one | `014e7c21` |

Neither fix committed here touches `_region_for`, `map_spots` or the error messages, so they do not
overlap: the SVG change is inside `_write_svg`'s coordinate scaling and the encoding change is one
argument in `load_spots`.

## Tests

`skills/marker-dominance-mapper/tests/test_marker_dominance_mapper_known_answers.py`: 16 tests. The
marker-to-region expectations are cited to the marker genes themselves (PTPRC/CD45 UniProt P08575,
EPCAM P16422, COL1A1 P02452, MKI67 P46013), the means and the SVG geometry are arithmetic done in the
test rather than read from the code, and three Hypothesis properties pin the contracts SKILL.md states:
coordinates never change a region, total counts never change a region, and the label depends on the
ranking rather than the depth. `test_marker_dominance_mapper.py` also gained the demo snapshot test
AGENTS.md requires of every skill with a `--demo`, which this skill did not have; the demo output is
unchanged by the SVG fix, because its coordinates already start at zero.
