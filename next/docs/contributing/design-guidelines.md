---
url: https://clawbio.ai/docs/contributing/design-guidelines.md
description: "ClawBio's whole design system on one page, with the colours, type, motion, imagery, tone, components and charts, and the rules for skills, reports and docs."
---

export const dark = (name) => token('dark', name)
export const light = (name) => token('light', name)
export const buttons = {
  kind: 'buttons',
  items: [
    { text: 'Run pipeline', look: 'primary' },
    { text: 'Export report', look: 'secondary' },
    { text: 'Share', look: 'outline' },
    { text: 'Cancel', look: 'ghost' },
    { text: 'Delete run', look: 'danger' },
    { text: 'Run', look: 'primary', small: true },
    { text: 'Copy', look: 'outline', small: true },
    { text: 'Disabled', look: 'primary', disabled: true },
  ],
}
export const field = {
  kind: 'field',
  label: 'Sample ID',
  hint: 'Found on the sample tube label, for example CB-2024-0193.',
  fix: 'Sample IDs start with CB- and have 8 digits, for example CB-2024-0193.',
  value: 'CB-0000',
  pattern: String.raw`^CB-\d{4}-\d{4}$`,
}
export const choices = {
  kind: 'choice',
  name: 'Run settings',
  items: [
    { text: 'Auto-run QC on upload', look: 'switch', on: true },
    { text: 'Email me when a run fails', look: 'switch', on: false },
    { text: 'Include variant calls (VCF)', look: 'checkbox', on: true },
    { text: 'Include raw reads (FASTQ)', look: 'checkbox', on: false },
  ],
}
export const cards = {
  kind: 'card',
  items: [
    {
      type: 'Pipeline',
      name: 'Germline variant calling',
      text: 'Aligns reads to GRCh38, calls small variants, and annotates them against ClinVar.',
      status: 'Passed, 12 min ago',
    },
    {
      type: 'Skill',
      name: 'Pharmacogenomics report',
      text: 'Checks 13 genes that change how patients respond to common drugs.',
      status: 'Passed, 12 min ago',
      chosen: true,
    },
  ],
}
export const week = [
  { name: 'Pharmacogenomics', value: 1284 },
  { name: 'Ancestry', value: 846 },
  { name: 'Variant annotation', value: 612 },
  { name: 'Other', value: 301 },
]

# Branding and design

Black first, green for meaning. These are the tokens, type, motion, imagery and components that every ClawBio page is built from.

![A twisting helix drawn in green dots, flowing from left to right](/docs/assets/design-system/dither-field.mp4)

[Duplicate the design system in Figma](https://www.figma.com/community/file/1716499167685592290)

## Who this is for

- **Designers**: build new pages from the published Figma library. Reach for a token before a hex value and a component before a new frame.
- **Developers**: use the CSS variable named beside each token, such as `var(--cb-accent)`.
- **Researchers**: use the card, tag and data styles to present pipelines and results. IDs and coordinates go in data styles.
- **AI agents**: read tokens by name, never hex. Use a component that exists before you add one.
- **Clinicians**: there are no tokens to learn. The [card and tag](#card) show how results should read: plain words first, technical detail second.

## The sections

| Section                                         | What it holds                                                   |
| ----------------------------------------------- | --------------------------------------------------------------- |
| [Colour](#colour)                               | Every colour token, dark and light, and the palette behind them |
| [Typography](#typography)                       | The two families and the 15 styles of the type scale            |
| [Spacing and corners](#spacing-and-corners)     | The 4px grid, corners, layout and control sizes                 |
| [Motion](#motion)                               | Durations, easing curves to try and transition recipes          |
| [Imagery](#imagery)                             | The twelve animated genomics pieces and where they go           |
| [Tone](#tone)                                   | How ClawBio sounds, with examples                               |
| [Components](#components)                       | Button, tag, input, switch and checkbox, card, keyboard key     |
| [Charts](#charts)                               | Series colours, area, column, headline number and sparkline     |
| [Design guidelines](#clawbio-design-guidelines) | The rules for skills, reports and docs, and the check for each  |

## What it is built on

| Layer               | In Figma                         | On this site                                                                                             |
| ------------------- | -------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Components          | Named and shaped as in shadcn/ui | Astro components, and Vue ones where a part reacts to its reader                                         |
| Styling             | Variables                        | CSS variables in [`tokens.css`](https://github.com/ClawBio/ClawBio/blob/main/docs/src/styles/tokens.css) |
| Display type        | Geist                            | Geist                                                                                                    |
| Body type           | Inter                            | Inter                                                                                                    |
| Label and data type | Geist Medium and SemiBold        | Geist, and Geist Mono for code                                                                           |
| Colour              | Pure greys and ClawBio green     | The same, checked for contrast in both schemes                                                           |

## Token naming

A Figma variable is named by its role, then its variant. The site's CSS variables follow the same roles with shorter names, and each section here lists the two side by side.

| Pattern                      | In Figma                 | On this site                      |
| ---------------------------- | ------------------------ | --------------------------------- |
| `color / {role} / {variant}` | `color/bg/raised`        | `var(--cb-bg-2)`                  |
| `space / {step}`             | `space/4`                | `var(--cb-space-16)`, named in px |
| `radius / {size}`            | `radius/2xl`             | `var(--cb-radius-2xl)`            |
| `motion / ease / {name}`     | `motion/ease/smooth-out` | `var(--cb-ease-standard)`         |

The Figma library holds the values of 20 Dec 2026. The colours, spacing and corners on this page are read from the site's `tokens.css` when the site is built, so they are always the ones in use. Where the two differ, the site is right.

## Colour

Black first, green for meaning. Neutrals are pure grey, so the green reads clearly as live, passed and do this. Designs and code use the role tokens below, never the palette.

Each token has a dark value, which is the default, and a light one. Press any colour to copy its hex value. In Figma every name here starts with `color/`.

### Background

| Figma        | On this site  | Dark                                               | Light                                               | Use for                           |
| ------------ | ------------- | -------------------------------------------------- | --------------------------------------------------- | --------------------------------- |
| `bg/canvas`  | `--cb-bg`     |      |      | Page background                   |
| `bg/surface` | `--cb-bg-alt` |  |  | Sidebars, panels, sections        |
| `bg/raised`  | `--cb-bg-2`   |    |    | Cards, popovers, menus, inputs    |
| `bg/hover`   | `--cb-bg-3`   |    |    | Hover for rows and quiet controls |

### Text

| Figma            | On this site      | Dark                                                   | Light                                                   | Use for                          |
| ---------------- | ----------------- | ------------------------------------------------------ | ------------------------------------------------------- | -------------------------------- |
| `text/primary`   | `--cb-text`       |        |        | Headings and strong text         |
| `text/secondary` | `--cb-text-body`  |   |   | Body and supporting copy         |
| `text/muted`     | `--cb-text-muted` |  |  | Captions, placeholders, metadata |
| `text/on-accent` | `--cb-on-accent`  |   |   | Text on green fills              |

`bg/inverse` and `text/inverse` are `--cb-text` and `--cb-bg` the other way round.

### Border

| Figma            | On this site         | Dark                                                      | Light                                                      | Use for                      |
| ---------------- | -------------------- | --------------------------------------------------------- | ---------------------------------------------------------- | ---------------------------- |
| `border/default` | `--cb-border`        |         |         | Default 1px borders          |
| `border/strong`  | `--cb-border-strong` |  |  | Hover and emphasised borders |

`border/subtle`, for dividers inside cards, is `--cb-bg-3`.

### Accent

| Figma            | On this site        | Dark                                                     | Light                                                     | Use for                                    |
| ---------------- | ------------------- | -------------------------------------------------------- | --------------------------------------------------------- | ------------------------------------------ |
| `accent/default` | `--cb-accent`       |        |        | ClawBio green: live states, links, passes  |
| `accent/hover`   | `--cb-accent-hover` |  |  | Hover on green                             |
| `accent/subtle`  | `--cb-accent-soft`  |   |   | Tinted backgrounds for passed and selected |
| `accent/border`  | `--cb-accent-line`  |   |   | Borders on tinted green surfaces           |

The site's main button and its green bands have their own token, `--cb-action`, with `--cb-on-action` for the text on it. Both are the same in dark and light. Pictures and icons use `--cb-art`, which is a darker green in the light so that it shows on white.

`bg/muted` has no token of its own here: use `--cb-bg-2`, or `--cb-bg-3` for a chip on a card.

### Status

| Figma               | On this site       | Dark                                                    | Light                                                    | Use for                     |
| ------------------- | ------------------ | ------------------------------------------------------- | -------------------------------------------------------- | --------------------------- |
| `status/warning/fg` | `--cb-warn`        |         |         | Warning text and icons      |
| `status/warning/bg` | `--cb-warn-soft`   |    |    | Warning background          |
| `status/danger/fg`  | `--cb-danger`      |       |       | Errors, destructive actions |
| `status/danger/bg`  | `--cb-danger-soft` |  |  | Error background            |
| `status/info/fg`    | `--cb-info`        |         |         | Information text and icons  |
| `status/info/bg`    | `--cb-bg-3`        |         |         | Information background      |
| `focus/ring`        | `--cb-focus`       |        |        | Focus outline, 3px          |

`status/success` is `--cb-tip` on `--cb-accent-soft`: the accent in the dark, and a deeper green in the light, so it stays apart from the warning for people who see red and green alike.

Large text may use `--cb-accent-large`, which is brighter than the accent in the light.

### Palette

Raw values. Only the role tokens read them, as `--cb-palette-*`.

### Colour rules

- **One green job at a time.** Green marks a live state, a pass or the thing to do. Never use it for decoration.
- **Status colours carry words.** A coloured tag always says what it means ("Passed", "Review"), so the meaning survives colour blindness and print.
- **Contrast is WCAG 2.2 AAA.** Text is at least 7:1 on its ground, and 4.5:1 from 24px up. Icons, the edges of fields, chart marks and the focus ring are at least 3:1. Other lines are quiet on purpose: nothing depends on seeing them. `npm run test:cvd` checks the tokens and `npm run test:contrast` checks the pages.
- **Read tokens, never hex.** The copied hex values are for tools that cannot read a variable, such as a slide deck.

## Typography

Two families, both free and open source (SIL Open Font License). Geist is for display and headings, with tight negative tracking. Inter is for body and interface text at 13 to 15px. Labels, IDs and numbers use heavier Geist weights. On this site, code and commands are set in Geist Mono.

### Type scale

Each line is drawn at its real size, except where a phone is too narrow for it. The numbers are the size in pixels, the line height and the letter spacing.

#### Display and headings

**Display/2XL**: Geist Regular, 72 / 100%, −5%.

**Display/XL**: Geist Regular, 56 / 105%, −4.5%.

**Heading/H1**: Geist Medium, 36 / 110%, −2.5%.

**Heading/H2**: Geist Medium, 28 / 115%, −2%.

**Heading/H3**: Geist Medium, 22 / 125%, −2%.

**Heading/H4**: Geist Medium, 17 / 125%, −1%.

#### Body and labels

**Body/LG**: Inter Regular, 17 / 155%, −1%.

**Body/MD**: Inter Regular, 15 / 155%, −1%.

**Body/SM**: Inter Regular, 13 / 150%, −1%.

**Label/MD**: Inter Medium, 13 / 140%, −1%.

**Label/SM**: Inter Medium, 12 / 135%, 0%.

**Caption**: Inter Regular, 11 / 140%, 0%.

**Data/MD**: Geist Medium, 13 / 150%, 0%.

A" type={{ face: 'heading', size: 13, weight: 500, tracking: 0 }} />

**Data/SM**: Geist Medium, 11 / 145%, 0%.

**Label/Eyebrow**: Geist SemiBold, 11 / 130%, 8%, upper case.

### Type rules

- Sentence case everywhere except Label/Eyebrow, which is upper case.
- One display style per page. Headings step down one level at a time.
- Body text is never below 13px. Captions, at 11px, are only for metadata.
- Numbers, IDs and coordinates use the data styles with tabular numerals, so columns line up.
- Tighten tracking as size grows: 0% at 12px, about −2.5% at 36px, −5% at 72px.

## Spacing and corners

A 4px base grid. Dense interface sits on 8 to 12px gaps, and sections breathe at 64 to 96px. Figma numbers its steps as Tailwind does (`space/4` is 16px). The site names them by their size in pixels.

### Spacing

| Figma       | On this site    | Size | Length                                 |
| ----------- | --------------- | ---- | -------------------------------------- |
| `space/0-5` | `--cb-space-2`  | 2px  |   |
| `space/1`   | `--cb-space-4`  | 4px  |   |
| `space/1-5` | `--cb-space-6`  | 6px  |   |
| `space/2`   | `--cb-space-8`  | 8px  |   |
| `space/3`   | `--cb-space-12` | 12px |  |
| `space/4`   | `--cb-space-16` | 16px |  |
| `space/5`   | `--cb-space-20` | 20px |  |
| `space/6`   | `--cb-space-24` | 24px |  |
| `space/8`   | `--cb-space-32` | 32px |  |
| `space/12`  | `--cb-space-48` | 48px |  |
| `space/16`  | `--cb-space-64` | 64px |  |
| `space/24`  | `--cb-space-96` | 96px |  |

Figma also has `space/10` (40px) and `space/20` (80px), which the site does not use.

### Corners

Almost square: enough to soften an edge without reading as rounded. The site uses two sizes and keeps the full radius for avatars and pills.

| Figma         | On this site       | Shape                                     | Use for                                 |
| ------------- | ------------------ | ----------------------------------------- | --------------------------------------- |
| `radius/sm`   | `--cb-radius-sm`   |    | The default: buttons, tags, cards, keys |
| `radius/md`   | `--cb-radius-md`   |    | Inputs and larger controls              |
| `radius/lg`   | `--cb-radius-lg`   |    | Panels                                  |
| `radius/xl`   | `--cb-radius-xl`   |    | Sheets and dialogs                      |
| `radius/2xl`  | `--cb-radius-2xl`  |   | Hero surfaces and imagery frames        |
| `radius/full` | `--cb-radius-full` |  | Avatars and pills                       |

### Layout

- New designs: content 1200px wide, in 12 columns with 24px gutters. A docs page is a 240px sidebar and a 720px reading column.
- Inside components: 4 to 12px. Between components: 16 to 24px. Between sections: 64 to 96px.
- Structure comes from 1px borders and steps in the background, not shadows.
- Icons are [Phosphor](https://phosphoricons.com/), always in the bold weight. Each one is named in `docs/src/styles/site.css`, so a page loads only the icons it can show.
- Controls are 28px (small), 36px (medium) or 44px (large) tall. Never go below 28px for a control.

## Motion

Quiet, quick and purposeful. Motion explains what changed: where a menu came from, that a number updated, that a run finished. One curve does most of the work, `cubic-bezier(0.22, 1, 0.36, 1)`: a fast start with a long soft landing. Keep almost everything between 150 and 400ms.

- **Fast in, soft out.** Enter with smooth-out. Exit faster than you enter: open in 250ms, close in 150ms.
- **Small distances.** Move 4 to 12px, and scale from 0.96 or 0.97. Big travel is only for sheets and pages.
- **Blur hides swaps.** Swap text and numbers with a 2px blur and a 4px rise, so changes feel continuous.
- **Respect reduced motion.** With reduced motion on, keep opacity fades and drop all movement and scale.

### Duration

| Figma                       | Time  | Use for                          |
| --------------------------- | ----- | -------------------------------- |
| `motion/duration/stagger`   | 40ms  | Delay between list items         |
| `motion/duration/micro`     | 80ms  | Press feedback, colour swaps     |
| `motion/duration/quick`     | 150ms | Hover, tooltips, dropdown close  |
| `motion/duration/fast`      | 250ms | Dropdown open, toggles, tabs     |
| `motion/duration/medium`    | 350ms | Dialogs, sheets, card resize     |
| `motion/duration/slow`      | 400ms | Reveals, text swap with blur     |
| `motion/duration/very-slow` | 600ms | Page-level moves and drag return |

The site's own animations use `--cb-duration-300`, `--cb-duration-400` and `--cb-duration-500`.

### Easing

Press a curve to play it over 600ms, and press it again to bring the square back.

**`motion/ease/smooth-out`**: the default for entering interface. On this site it is `--cb-ease-standard`.

**`motion/ease/glide`**: moving between positions, such as a tab indicator or a navigation wipe.

**`motion/ease/bounce`**: playful pop-ins, such as tags and counters.

**`motion/ease/bounce-strong`**: avatar lift and celebratory checks. Use it sparingly.

**`motion/ease/in-out`**: loops and shimmer.

**`motion/ease/exit`**: exits and dismissals.

### Transition recipes

Patterns built only from the tokens above, so each reads the same in CSS, in Figma or in a prompt to a coding agent.

| Recipe                   | What moves                                                    | Tokens                                          | Use for                                         |
| ------------------------ | ------------------------------------------------------------- | ----------------------------------------------- | ----------------------------------------------- |
| Dropdown or popover open | Opacity 0 to 1, scale 0.97 to 1, y −4 to 0                    | `duration/fast`, `ease/smooth-out`              | Menus. Close in `duration/quick`, scale to 0.99 |
| Dialog or sheet          | Opacity 0 to 1, scale 0.96 to 1 (dialog) or y 30 to 0 (sheet) | `duration/medium`, `ease/smooth-out`            | The backdrop fades over `duration/fast`         |
| Text state swap          | Old: opacity 1 to 0, y 0 to −4, blur 2px. New: the reverse    | `duration/slow`, `ease/in-out`                  | "Running" to "Passed" in a run's status         |
| Number pop-in            | Each digit drops 8px with blur, one after another             | `duration/very-slow`, `ease/bounce`, 70ms apart | Variant counts, coverage percentages            |
| Card resize              | Height animates to its content, and the content cross-fades   | `duration/medium`, `ease/smooth-out`            | Expanding a pipeline card                       |
| Button press             | Scale 1 to 0.97 on press, back on release                     | `duration/micro`, `ease/smooth-out`             | All buttons                                     |
| Tab indicator            | The indicator slides between tabs                             | 520ms, `ease/glide`                             | Tabs, segmented controls                        |
| Skeleton shimmer         | A gradient sweeps from left to right, in a loop               | 2000ms, `ease/in-out`                           | Loading tables and cards                        |

### Motion in imagery

The [genomics pieces](#imagery) move at a slow, constant rate, so nothing in them snaps. Anything around them that eases, such as a hero fading in, uses smooth-out at 350ms.

| Rule           | Setting                                                                           |
| -------------- | --------------------------------------------------------------------------------- |
| Speed          | Between 0.5 and 1.5. In a hero: 1. Behind body text: 0.5                          |
| Reduced motion | One still frame, with no animation                                                |
| Off screen     | Paused when scrolled out of view, and playing again when visible                  |
| Clips          | 8 seconds at 30 frames a second, in H.264, for Figma prototypes, decks and social |

## Imagery

Twelve animated genomics pieces, each drawn with small marks: text characters, Braille, halftone dots or dither. In Figma they take their colours from the design system, so they follow dark and light. The clips here show the dark version. Play one to see it move.

### Structure

- ![Clip of the particle helix](/docs/assets/design-system/particle-helix.mp4) **Particle helix**: a double helix of particles turns on its axis, and the near strands brighten.
- ![Clip of the bead helix](/docs/assets/design-system/bead-helix.mp4) **Bead helix**: a pearl helix rotates as it crosses the frame.
- ![Clip of the chromatin](/docs/assets/design-system/chromatin.mp4) **Chromatin**: fibres of nucleosome beads drift at different depths, in soft focus.
- ![Clip of the chromosome](/docs/assets/design-system/chromosome.mp4) **Chromosome**: a chromosome sways and turns slowly.
- ![Clip of the molecule](/docs/assets/design-system/molecule.mp4) **Molecule**: a ball-and-stick molecule rotates, with its heteroatoms lit.

### Data

- ![Clip of the sequence wall](/docs/assets/design-system/sequence-wall.mp4) **Sequence wall**: sequencing reads scroll past, and one variant column glows amber.
- ![Clip of the skill terminal](/docs/assets/design-system/skill-terminal.mp4) **Skill terminal**: a ClawBio skill run types itself out. Synthetic data.
- ![Clip of the Manhattan plot](/docs/assets/design-system/manhattan.mp4) **Manhattan plot**: a scan line sweeps the genome and lights the hits above the line. Synthetic data.

The Manhattan plot and the terminal use synthetic data. Label them as illustrative wherever they appear.

### Texture

- ![Clip of the dither field](/docs/assets/design-system/dither-field.mp4) **Dither field**: a twisting helix field flows from left to right, and the left 30% stays clear.
- ![Clip of the halftone virion](/docs/assets/design-system/halftone-virion.mp4) **Halftone virion**: a soft light crosses the dots of a virus particle.
- ![Clip of the halftone cells](/docs/assets/design-system/halftone-cells.mp4) **Halftone cells**: a soft light crosses the dots of a field of cells.
- ![Clip of the halftone karyotype](/docs/assets/design-system/halftone-karyotype.mp4) **Halftone karyotype**: a soft light crosses the dots of a set of chromosomes.

### Colour tokens

These are the names in the Figma library. Each reads a role or a palette step.

| Token           | Dark                | Light               | Use for                           |
| --------------- | ------------------- | ------------------- | --------------------------------- |
| `--ascii-ink`   | `accent/default`    | `accent/default`    | The marks of every piece          |
| `--ascii-paper` | `bg/canvas`         | `bg/canvas`         | The ground behind the marks       |
| `--helix-lit`   | `green/200`         | `green/500`         | Near strands, heteroatoms, hits   |
| `--halftone-1`  | `green/950`         | `green/100`         | Halftone shadow step              |
| `--halftone-2`  | `green/600`         | `green/600`         | Halftone middle step              |
| `--halftone-3`  | `green/400`         | `green/800`         | Halftone light step               |
| Warning amber   | `status/warning/fg` | `status/warning/fg` | Variant column, terminal warnings |

The helix on this site's landing page draws with `--cb-helix-1` to `--cb-helix-5`, from faint to strong.

### Placement

- **Galleries**: square crops on black, in a `radius/2xl` frame.
- **Page hero**: the piece fills the right half, with the headline on the left.
- **Behind text**: use the dither field, whose left 30% stays clear for a headline. Text never sits on a busy area.
- **Meaning**: the terminal, the Manhattan plot and the halftones carry a text description. The rest are decoration, so screen readers skip them.

### Files

Every piece ships in the [Figma library](https://www.figma.com/community/file/1716499167685592290) as a still (PNG and SVG, 2048 by 2048). The clips here are 480 by 480 and 8 seconds long.

## Tone

How ClawBio sounds on the site, in the docs and in pull requests.

### Who we write for

Three readers, often at once. Write so the least technical one can follow and the most technical one is not slowed down.

| Reader                                                                                                      | What they want                                                                 |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| ![Pixel drawing of a researcher](/docs/assets/design-system/who-researcher.webp)Researchers                 | Will run a skill on their own data. They want the method, inputs and outputs.  |
| ![Pixel drawing of a developer](/docs/assets/design-system/who-developer.webp)Contributors and their agents | Will open a pull request. They want exact steps and the checks that must pass. |
| ![Pixel drawing of a clinician](/docs/assets/design-system/who-clinician.webp)Clinicians with no code       | Want to know what it does and whether to trust it. Write so they can follow.   |

### Five rules

1. **Say what it does, then why it matters.** Lead with the verb and the object. Specifics carry the confidence.
2. **Show the evidence, with date and scope.** A number never stands alone. If it is partial or stale, say so in the same sentence.
3. **Be honest about limits.** ClawBio is a trust layer. Name what does not work yet. Never imply clinical use.
4. **Plain words, exact terms.** Use real names (CPIC, ClinVar, PLINK2) so experts can search, and plain outcomes so everyone follows.
5. **Calm, not hyped.** No "revolutionary", "seamless", "unlock" or "supercharge". No exclamation marks.

### Write this, not that

| Write                                                                             | Not                                                       |
| --------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Calculate polygenic risk scores from consumer genetic data using the PGS Catalog. | A powerful, cutting-edge solution for polygenic insights. |
| 161 of 182 tests passing, as of 26 Jul 2026, across 10 skills.                    | 88.5% accuracy!                                           |
| Exact files vary by skill, and some replays still need local tools.               | Fully reproducible, every time.                           |
| Your genome is analysed on your machine.                                          | Enterprise-grade, privacy-first data handling.            |
| No skills match your search. Check the spelling or browse by domain.              | Oops! Something went wrong.                               |

### Mechanics

| What     | How                                                                                                |
| -------- | -------------------------------------------------------------------------------------------------- |
| Spelling | British: analyse, personalised, summarise, colour, licence, catalogue                              |
| Case     | Sentence case for headings, buttons and labels. Names keep their casing: ClawBio, ClinVar, nf-core |
| Dashes   | No em dashes in new copy. Use a colon, comma, full stop or brackets                                |
| Numbers  | Digits for counts. Dates as 26 Jul 2026. Live counts come from the build, never typed              |
| Person   | "You" for the reader, in the active voice. "We" only for the ClawBio project                       |
| Code     | Backticks inline, and one runnable command per line in blocks                                      |
| Links    | Say where they go: "Read the contribution guide", not "Click here"                                 |
| Health   | "Risk score", "association", "may affect". Never "diagnosis", "you have" or "you will"             |

### Required disclaimer

Any page that shows results or describes a skill close to clinical use carries this, word for word.

> ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.

## Components

Each component is live and follows the site's theme: use the page's "Dark mode" switch to see it in dark and in light. Names and numbers in the samples are made up.

### Button

Triggers an action. Labels are in sentence case, one to three words, verb first ("Run pipeline", "Export report"). One primary button per view.

| Variant   | Fill                                        | Use for                                    |
| --------- | ------------------------------------------- | ------------------------------------------ |
| Primary   | `--cb-action`, with `--cb-on-action`        | The one main action of the view            |
| Secondary | `bg/inverse`, with `text/inverse`           | A strong second action                     |
| Outline   | `bg/raised`, with `border/default`          | Neutral actions in toolbars                |
| Ghost     | None, and `bg/hover` on hover               | Cancel and other quiet actions             |
| Danger    | `status/danger/bg`, with `status/danger/fg` | Destructive actions, always with a confirm |

A small button is 28px tall and a medium one 36px. A press scales it to 0.97 over 80ms with smooth-out. In a page's Markdown, the links of an `:::actions` block are the site's own buttons, and `:::actions{.primary}` makes the first one green.

### Tag

A square label for a status, a category or a version: a flat box, never a pill. Text only, with no status dot, in one or two words.

Passed Needs review Failed GRCh38

| Run            | Status                   |
| -------------- | ------------------------ |
| `CB-2024-0193` | Passed     |
| `CB-2024-0194` | Review |
| `CB-2024-0195` | Failed  |
| `CB-2024-0196` | Queued                   |

If the column header already says "Status", coloured text without the box is usually enough. In a page's Markdown a tag is `Core`.

### Input

Collects short text. Always pair it with a visible label, and use the help text to explain the format before an error happens. Write an error as a fix, not a fault: "Sample IDs start with CB-" rather than "Invalid input". Change the sample ID to see the check.

36px tall, `radius/md`, filled with `bg/muted`. Focus draws a 3px `focus/ring`.

### Switch and checkbox

Use a switch for a setting that takes effect straight away. Use a checkbox when the choice is submitted later, or when several options can be picked. The label is always on the right.

### Card

Groups everything about one object. The line at the top says what kind of thing it is, the title says which one, the body says what it does in plain words a clinician can follow, and the last line carries its status and time.

On hover the border is `border/strong`. A selected card is `accent/subtle` with an accent border.

### Keyboard key

Shows a keyboard shortcut. Keep shortcuts visible next to the action they trigger, so people and agents can learn them.

| Action          | Keys                         |
| --------------- | ---------------------------- |
| Open the search | <kbd>Ctrl</kbd> <kbd>K</kbd> |
| Search samples  | <kbd>/</kbd>                 |

## Charts

Thin, calm charts for run counts, coverage and timings. Lines are 2px, grids are hairlines, markers are squares and there are no circles. Point at a chart to read a value.

All numbers in these charts are sample data, for illustration.

### Series colours

Four series in a fixed order. Series 1 is always first, and a single series always uses it, with no legend. Never cycle them, and never use the status colours as series. Press a colour to copy it. In Figma the names start with `color/`.

| Figma     | On this site   | Dark                                                | Light                                                | Use for                         |
| --------- | -------------- | --------------------------------------------------- | ---------------------------------------------------- | ------------------------------- |
| `chart/1` | `--cb-chart-1` |  |  | Series 1, and any single series |
| `chart/2` | `--cb-chart-2` |  |  | Series 2                        |
| `chart/3` | `--cb-chart-3` |  |  | Series 3                        |
| `chart/4` | `--cb-chart-4` |  |  | Series 4                        |

### Area chart

Change over time. A 2px line over an 8% wash with a 45° hatch, a dashed reference line with its name and value, and a square marker on the last point.

### Column chart

Comparing a few categories. Columns are at most 24px wide, with the value on top.

### Headline number

One number, and a meter that splits it into parts: 2px ticks every 5px, coloured by part, then a legend of 8px squares with values.

### Sparklines in tables

A trend beside each row: a 2px line in series 1, with a square on the last point and the change next to it.

| Skill          | Runs, last 14 days | Trend                                                                              | Change |
| -------------- | ------------------ | ---------------------------------------------------------------------------------- | ------ |
| `pharmgx`      | 424                |            | +73%   |
| `ancestry`     | 266                |         | -33%   |
| `vcf-annotate` | 188                |  | +60%   |
| `scrna-qc`     | 95                 |          | +17%   |

### Chart rules

- **One axis.** Never two y-scales. Two measures make two charts.
- **Legend from two series up.** Name up to four series directly as well, so colour is never the only cue.
- **Text stays in text colours.** Values and labels use text tokens, never the series colour.
- **Few labels.** Label the last point and the reference line, not every point.
- **Always a table.** Every chart has a table view, for screen readers and for copying numbers.

## ClawBio design guidelines

These are ClawBio's house rules for anything a person reads or uses: skill reports, chat replies,
figures and this docs site. They borrow the shape of Apple's
[Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/):
a few principles, each with concrete rules. Where a rule can be checked by a machine, it is,
and the table at the end links to the check. The design system above has the colours, type,
spacing, motion, imagery and components these rules apply to.

### Clarity

Readers are clinicians, biologists and students, often in a hurry.

- **Lead with the answer.** A report opens with the finding and its confidence, then the method.
  `result.json` carries the same summary in `chat_summary_lines` (see the
  [skill action contract](/docs/skill-action-contract)).
- **One idea per figure.** Label axes with units, keep legends next to the data, and give every
  figure a caption that says what to look at.
- **Show uncertainty and limits.** Say what the skill did not check, which reference build it
  used and when a result is not clinical advice.

### Accessibility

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
  moves by itself. The [motion section](#motion) has the durations and curves.

### Colour that works for everyone

About 1 in 12 men and 1 in 200 women have a colour-vision deficiency.

- **Never use colour alone.** Every status says its meaning in words, and where space allows an
  icon or shape too: a badge reads "Advanced" or "Core", an alert has a title, a chart line has a
  label or marker as well as a colour.
- **Status colours must stay distinct** with protanopia, deuteranopia and tritanopia, not only
  with normal vision. The check simulates all three and needs a CIEDE2000 difference of at
  least 10 between colours that mean different things.
- **For charts**, use the four [series colours](#charts) in their order in the site and in
  designs, and a colour-blind-safe palette (for example Okabe-Ito) in figures a skill draws. Vary
  lightness or marker shape as well as hue. Avoid red against green.

### Plain language

- Write for a scientist outside your field: short sentences, active voice, define each acronym
  once. "Variant", not "SNV" in a heading; "the gene that processes codeine", then "CYP2D6".
- Name the action in buttons and links: "Download the report", not "Click here".
- Use British spelling in the docs, as the rest of the site does.

### Privacy and synthetic data only

ClawBio handles genomes, so the docs, tests, demos and screenshots use **synthetic data only**.

- **Never** commit, paste or screenshot real patient data: no hospital or biobank records (this
  includes Sidra Medicine, Qatar Biobank and any other clinical partner), no names with dates of
  birth, no NHS numbers or medical record numbers, no real raw genotype files.
- Use the [demo genome](/docs/demo-genome), each skill's `--demo` data and the synthetic
  fixtures under `tests/` and `skills/*/tests/`. When you need a new example, generate it and
  say in the file that it is synthetic.
- Say which skills send data off the machine, and what they send; see
  [data handling and privacy](/docs/data-handling).

### Reproducibility

- A result is only useful if someone else can get it again. Skills that use the shared helpers
  write `reproducibility/commands.sh`, an environment file and checksums
  (see the [reproducibility guide](/docs/reproducibility)).
- Pin reference data and tool versions, record them in the report, and keep random seeds fixed
  in demos.
- Docs numbers (skill counts, Python version) come from the repository at build time, never typed
  by hand.

### How each rule is enforced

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
