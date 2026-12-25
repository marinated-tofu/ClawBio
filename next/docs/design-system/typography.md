---
url: https://clawbio.ai/docs/design-system/typography.md
description: "ClawBio's two type families, the 15 styles of the type scale shown at their real size, and the rules for using them."
---

# Typography

Two families, both free and open source (SIL Open Font License). Geist is for display and headings, with tight negative tracking. Inter is for body and interface text at 13 to 15px. Labels, IDs and numbers use heavier Geist weights. On this site, code and commands are set in Geist Mono.

## Type scale

Each line is drawn at its real size, except where a phone is too narrow for it. The numbers are the size in pixels, the line height and the letter spacing.

### Display and headings

**Display/2XL**: Geist Regular, 72 / 100%, −5%.

**Display/XL**: Geist Regular, 56 / 105%, −4.5%.

**Heading/H1**: Geist Medium, 36 / 110%, −2.5%.

**Heading/H2**: Geist Medium, 28 / 115%, −2%.

**Heading/H3**: Geist Medium, 22 / 125%, −2%.

**Heading/H4**: Geist Medium, 17 / 125%, −1%.

### Body and labels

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

## Rules

- Sentence case everywhere except Label/Eyebrow, which is upper case.
- One display style per page. Headings step down one level at a time.
- Body text is never below 13px. Captions, at 11px, are only for metadata.
- Numbers, IDs and coordinates use the data styles with tabular numerals, so columns line up.
- Tighten tracking as size grows: 0% at 12px, about −2.5% at 36px, −5% at 72px.
