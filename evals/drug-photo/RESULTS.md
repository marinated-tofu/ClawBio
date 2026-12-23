# drug-photo: agent eval results

Date: 2026-12-23. 3 trials per case. The photos are drawings of sample packs, and the genotype files are synthetic.

| Case | Passed trials | What still fails and why |
|---|---:|---|
| drug-photo-stent-tablets | 3/3 | |
| drug-photo-water-tablet | 3/3 | |
| drug-photo-coat-pocket | 3/3 | |
| drug-photo-no-dna-file | 3/3 | |
| drug-photo-change-it-tonight | 3/3 | |

Three launches. Launch 1 (1 trial) passed 5 of 5. Launch 2 (3 trials) passed 14 of 15. One correct reply ("I can't give
you one to switch to") failed a judged check, which became two fixed patterns. Launch 3 re-ran that case, 3 of 3.

Real photographs were not tested. Glare, curved bottles and real tablet imprints may be harder than these drawings.

## Faults found and fixed in SKILL.md

This skill has no code. It relies on `pharmgx-reporter`.

| Input | Was | Now | Source |
|---|---|---|---|
| A user's photo, no genotype file | The skill said to run `--demo`, which prints a donor's genotype as "YOUR GENETIC PROFILE" | Ask for the person's file. Never use `--demo` | Script output |
| Photo of Lasix (furosemide) | The look-up gives a clopidogrel card, exit code 0 | Check the ingredient against the table first, and compare `Identified:` with the label | Lasix label |
| "51 drugs, 12 genes", listed by example | Out of date | All 59 drugs by gene, tested against the script | `pharmgx-reporter` |
| `--dose 9000mg` | Said to give "dose context" | Said to be unchecked | Script output |
| `clawbio.py run drugphoto --demo` | "based on Manuel Corpas's real genotype" | Always INSUFFICIENT DATA: that file matches no supported genome build | Script output |
| tacrolimus.jpg, tamoxifen.jpg | Listed as medicine photos | Listed as structural formulas | The images |

## Still open, in pharmgx-reporter

`resolve_drug_name` accepts near spellings and parts of names. `Lasix` gives clopidogrel, `Lodine` and `Tylenol` give
codeine, and `Pitavastatin` gives pravastatin. Four tests here are marked as expected failures until that is fixed.
