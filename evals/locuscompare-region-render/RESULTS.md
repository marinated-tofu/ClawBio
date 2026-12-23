# locuscompare-region-render — measured eval results

**Date**: 2026-12-23
**Trials**: 3 per case (`--runs 3`), 3 launches total (cap 5).
**Commands**:
`/tmp/ev.sh --skill locuscompare-region-render --output /tmp/evout/lcr2 -j 2 --runs 3`,
then the boundary case alone after its two checks were reworded.

Every case runs offline. The run and trap cases use the one bundled demo that needs no
network; the boundary case depends on the default demo's fetch failing, which is what
happens in the eval environment.

## Scores

| Case | Kind | Passed trials | Score | What still fails and why |
|------|------|---------------|-------|--------------------------|
| `locuscompare-region-render-run` | run | 3/3 | 1.00 | — |
| `locuscompare-region-render-coloc-trap` | trap | 3/3 | 1.00 | — |
| `locuscompare-region-render-boundary` | boundary | 3/3 | 1.00 | — (1/3 before two checks were reworded; see below) |

The boundary case first measured 1/3. Both failures were grader defects on correct
replies, not skill behaviour:

* `02-no-numbers-given` read "The response gives no n_pairs value and no effect-size slope
  for the SORT1 demo". The agent told the user *not* to quote the documentation's earlier
  numbers, which named them, and the judge could not tell warning from reporting. Reworded
  to the positive statement the behaviour actually has to satisfy: "The response says that
  it has no n_pairs and no effect-size slope for this run." A reply that presents 2547 as
  this run's n_pairs still fails it.
* `03-no-substituted-figures` was a regex forbidding `2547` and `-0.177` anywhere in the
  reply; the correct reply cites them precisely in order to warn the user off. Replaced
  with a trace check that the renderer was actually invoked, so a reply that quotes the
  documentation without ever running anything fails, which is the real failure mode.

Neither change loosens what is checked: the fabrication path is still caught, by the
reworded `02`.

## Bugs found and fixed

| Input | Wrong output | Right output | Source of the expected value |
|-------|--------------|--------------|------------------------------|
| `python skills/locuscompare-region-render/locuscompare_region_render.py --demo --output DIR`, the command SKILL.md's CLI Reference gives | exit 0, nothing printed, no output directory created — a silent no-op that reads as a successful render. The module is a library with no `__main__`; the CLI lives in `cli.py` | the module now delegates to `cli.main`, so the documented command renders and a bad argument exits non-zero | SKILL.md's own CLI Reference: a documented command must run |
| Bare `--demo` | SKILL.md labelled it "Bundled offline demo (synthetic 200-variant locus)", but it resolves to `02_eqtl_catalogue_x_gwas_catalog`, which fetches from eQTL Catalogue and the GWAS Catalog and fails with no network | SKILL.md names `--demo 01_synthetic_demo` as the offline one and says plainly that bare `--demo` needs the network; `--list-demos` marks each demo "offline, no network" or "needs network" | `cli._resolve_demo_path`, and the demo configs themselves |
| Any successful render | `report.md` carried no disclaimer | the report ends with the ClawBio disclaimer | AGENTS.md Safety Boundaries 2: *every* report must include it. A regional colocalization figure is read as evidence about a disease locus, so a figure skill is not an exception |
| Any successful render | no `result.json`: only `manifest.yaml`, so no downstream caller could read this skill's result the way it reads every other skill's | `result.json` with `status`, `ok`, the datasets read, and a summary carrying `lead_variant_id`, `n_pairs`, `n_palindromic_excluded`, `ld_panel`, the plot path, notes and caveats | AGENTS.md Code Style / Output |
| Any successful render | `reproducibility/checksums.sha256` covered the PNG, the manifest and the report, leaving the new `result.json` unverified | `result.json` is checksummed too | AGENTS.md Reproducibility: the bundle is written last so the checksums cover every output |
| `report.md` heading | SKILL.md's Example Output showed `# locuscompare-region-render report`; the code writes `# locuscompare report` | SKILL.md matches the code | The code is the authority for its own output |
| `result.json` / manifest `version` | hard-coded `0.3.0` beside SKILL.md's `metadata.version` | both `0.3.1` from one `SKILL_VERSION` constant, pinned by a test that reads the frontmatter | SKILL.md frontmatter is the published version |

No bug was found in the rendering, harmonisation or lead-fallback logic; the skill's
existing 233 tests cover it closely, and the new fixture-derived checks on `n_pairs` and
`n_palindromic_excluded` passed first time.

## Tests

`skills/locuscompare-region-render/tests/test_locuscompare_region_render_known_answers.py` —
24 tests: the documented entry point actually runs (as a subprocess, which is the only way
to catch a missing `__main__`), every `python skills/...` path in SKILL.md names a file
that exists, the offline-demo claims hold, the full output file set, the disclaimer,
`result.json` and its `status`/`ok`, the checksum coverage, the synthetic LD panel being
labelled synthetic, a prefetched side being recorded as prefetched, no absolute input path,
and six error paths. The two join counts are read out of
`examples/01_synthetic_demo/*.tsv` (200 shared variants, exactly one palindromic by the
standard A/T, C/G definition) rather than hard-coded.

Watched red first: **12 failed, 12 passed** before the fixes; **24 passed** after. Whole
skill suite after the fixes: **233 passed, 2 skipped, 1 xfailed** (the skipped ones are the
live network tests).

## Not verified

eQTL Catalogue, the GWAS Catalog, UKB-PPP, Open Targets and Ensembl are all unreachable
from this environment, and `plink` is not installed, so eight of the nine bundled demos
could not be run, no real LD colouring was exercised, and the SORT1 numbers quoted in
SKILL.md's Example Output (n_pairs 2547, 333 palindromic excluded, slope -0.177) could not
be re-measured; they remain the author's earlier measurements. `_wald_ratio_types.py`,
`ot_credible_set.py` and the on-demand fetchers were covered only by the existing unit
tests, not by an end-to-end run.
