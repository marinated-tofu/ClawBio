---
url: https://clawbio.ai/docs/contributing/design-guidelines.md
description: "How ClawBio skills, reports and docs should look, read and behave, and the checks that enforce each rule."
---

# ClawBio design guidelines

These are ClawBio's house rules for anything a person reads or uses: skill reports, chat replies,
figures and this docs site. They borrow the shape of Apple's
[Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/):
a few principles, each with concrete rules. Where a rule can be checked by a machine, it is,
and the table at the end links to the check. The [design system](/docs/design-system/) has the colours, type,
spacing, motion, imagery and components these rules apply to.

## Clarity

Readers are clinicians, biologists and students, often in a hurry.

- **Lead with the answer.** A report opens with the finding and its confidence, then the method.
  `result.json` carries the same summary in `chat_summary_lines` (see the
  [skill action contract](/docs/skill-action-contract)).
- **One idea per figure.** Label axes with units, keep legends next to the data, and give every
  figure a caption that says what to look at.
- **Show uncertainty and limits.** Say what the skill did not check, which reference build it
  used and when a result is not clinical advice.

## Accessibility

Meet [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA everywhere, and every AAA rule the
checkers have, in light and dark.

- **Contrast**: level AAA. Text is at least 7:1 against its background (4.5:1 for large text), and
  icons, chart marks, the edges of fields and the focus ring at least 3:1. Pick colours from the design tokens in `docs/src/styles/tokens.css`,
  never raw values: the tokens are measured in both schemes.
- **Keyboard**: everything that works with a mouse works with the keyboard, in a sensible order,
  with a visible focus ring (`--cb-focus`). Targets are at least 24 by 24 px.
- **Structure**: one `h1` per page, headings in order, tables with header cells, images with
  `alt` text that says what the image shows. Diagrams carry a title, a description and their
  source text (see [Architecture](/docs/architecture)).
- **Motion**: anything that moves respects `prefers-reduced-motion`, and nothing the reader is reading
  moves by itself. The [motion page](/docs/design-system/motion) has the durations and curves.

## Colour that works for everyone

About 1 in 12 men and 1 in 200 women have a colour-vision deficiency.

- **Never use colour alone.** Every status says its meaning in words, and where space allows an
  icon or shape too: a badge reads "Advanced" or "Core", an alert has a title, a chart line has a
  label or marker as well as a colour.
- **Status colours must stay distinct** with protanopia, deuteranopia and tritanopia, not only
  with normal vision. The check simulates all three and needs a CIEDE2000 difference of at
  least 10 between colours that mean different things.
- **For charts**, use the four [series colours](/docs/design-system/charts) in their order in the site and in
  designs, and a colour-blind-safe palette (for example Okabe-Ito) in figures a skill draws. Vary
  lightness or marker shape as well as hue. Avoid red against green.

## Plain language

- Write for a scientist outside your field: short sentences, active voice, define each acronym
  once. "Variant", not "SNV" in a heading; "the gene that processes codeine", then "CYP2D6".
- Name the action in buttons and links: "Download the report", not "Click here".
- Use British spelling in the docs, as the rest of the site does.

## Privacy and synthetic data only

ClawBio handles genomes, so the docs, tests, demos and screenshots use **synthetic data only**.

- **Never** commit, paste or screenshot real patient data: no hospital or biobank records (this
  includes Sidra Medicine, Qatar Biobank and any other clinical partner), no names with dates of
  birth, no NHS numbers or medical record numbers, no real raw genotype files.
- Use the [demo genome](/docs/demo-genome), each skill's `--demo` data and the synthetic
  fixtures under `tests/` and `skills/*/tests/`. When you need a new example, generate it and
  say in the file that it is synthetic.
- Say which skills send data off the machine, and what they send; see
  [data handling and privacy](/docs/data-handling).

## Reproducibility

- A result is only useful if someone else can get it again. Skills that use the shared helpers
  write `reproducibility/commands.sh`, an environment file and checksums
  (see the [reproducibility guide](/docs/reproducibility)).
- Pin reference data and tool versions, record them in the report, and keep random seeds fixed
  in demos.
- Docs numbers (skill counts, Python version) come from the repository at build time, never typed
  by hand.

## How each rule is enforced

| Rule                                                                                           | Check                                                                                                                                                                                                                                                                          | Runs in               |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------- |
| WCAG 2.2, with the checkers' AAA rules, on every page, light and dark, phone and desktop width | [axe-core](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/a11y.ts) (`npm run test:a11y`), [IBM Equal Access](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/a11y-visual.ts) (`npm run test:a11y-visual`)                                                   | ClawBio docs workflow |
| Lighthouse accessibility and best practices at 100, performance budgets                        | [Chrome DevTools audit](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/devtools.ts) (`npm run test:devtools`)                                                                                                                                                        | ClawBio docs workflow |
| Colours only from design tokens, no inline styles                                              | [stylelint config](https://github.com/ClawBio/ClawBio/blob/main/docs/stylelint.config.mts), [design-token lint](https://github.com/ClawBio/ClawBio/blob/main/docs/eslint.design.config.ts), [token check](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/tokens.mts) | ClawBio docs workflow |
| Status colours distinct under colour-vision deficiency, text at 7:1, no colour-only badges     | [CVD check](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/cvd.mts) (`npm run test:cvd`)                                                                                                                                                                             | ClawBio docs workflow |
| No secrets, local paths or real patient identifiers in the built site                          | [output guard](https://github.com/ClawBio/ClawBio/blob/main/docs/checks/guard.ts) (`npm run test:guard`)                                                                                                                                                                       | ClawBio docs workflow |
| Keyboard and ARIA rules in components                                                          | [ESLint with vuejs-accessibility](https://github.com/ClawBio/ClawBio/blob/main/docs/eslint.config.ts) (`npm run lint`)                                                                                                                                                         | ClawBio docs workflow |
| Networked skills listed with what they send                                                    | `tests/test_data_handling_doc.py`                                                                                                                                                                                                                                              | CI, test job          |

Plain language and clarity have no automatic check: reviewers look for them in every pull request.
