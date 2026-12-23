---
title: Typography
description: "ClawBio's two type families, the 15 styles of the type scale shown at their real size, and the rules for using them."
---

<script setup lang="ts">
import TypeSample from '../.vitepress/theme/components/TypeSample.vue'
</script>

# Typography

Two families, both free and open source (SIL Open Font License). Geist is for display and headings, with tight negative tracking. Inter is for body and interface text at 13 to 15px. Labels, IDs and numbers use heavier Geist weights. On this site, code and commands are set in Geist Mono.

## Type scale

Each line is drawn at its real size, except where a phone is too narrow for it. The numbers are the size in pixels, the line height and the letter spacing.

### Display and headings

**Display/2XL**: Geist Regular, 72 / 100%, −5%.

<TypeSample text="Genomics, explained." :type="{ face: 'heading', size: 72, weight: 400, tracking: -0.05 }" />

**Display/XL**: Geist Regular, 56 / 105%, −4.5%.

<TypeSample text="Run a pipeline in plain words" :type="{ face: 'heading', size: 56, weight: 400, tracking: -0.045 }" />

**Heading/H1**: Geist Medium, 36 / 110%, −2.5%.

<TypeSample text="Pharmacogenomics report" :type="{ face: 'heading', size: 36, weight: 500, tracking: -0.025 }" />

**Heading/H2**: Geist Medium, 28 / 115%, −2%.

<TypeSample text="Variants found" :type="{ face: 'heading', size: 28, weight: 500, tracking: -0.02 }" />

**Heading/H3**: Geist Medium, 22 / 125%, −2%.

<TypeSample text="CYP2D6 poor metaboliser" :type="{ face: 'heading', size: 22, weight: 500, tracking: -0.02 }" />

**Heading/H4**: Geist Medium, 17 / 125%, −1%.

<TypeSample text="Sample CB-2024-0193" :type="{ face: 'heading', size: 17, weight: 500, tracking: -0.01 }" />

### Body and labels

**Body/LG**: Inter Regular, 17 / 155%, −1%.

<TypeSample text="A lower dose may be needed." :type="{ face: 'body', size: 17, weight: 400, tracking: -0.01 }" />

**Body/MD**: Inter Regular, 15 / 155%, −1%.

<TypeSample text="Skills explain their results in plain words." :type="{ face: 'body', size: 15, weight: 400, tracking: -0.01 }" />

**Body/SM**: Inter Regular, 13 / 150%, −1%.

<TypeSample text="Aligned 48.2M reads to GRCh38." :type="{ face: 'body', size: 13, weight: 400, tracking: -0.01 }" />

**Label/MD**: Inter Medium, 13 / 140%, −1%.

<TypeSample text="Run pipeline" :type="{ face: 'body', size: 13, weight: 500, tracking: -0.01 }" />

**Label/SM**: Inter Medium, 12 / 135%, 0%.

<TypeSample text="Passed" :type="{ face: 'body', size: 12, weight: 500, tracking: 0 }" />

**Caption**: Inter Regular, 11 / 140%, 0%.

<TypeSample text="Updated 12 min ago by agent" :type="{ face: 'body', size: 11, weight: 400, tracking: 0 }" />

**Data/MD**: Geist Medium, 13 / 150%, 0%.

<TypeSample text="chr22:42,126,499 G>A" :type="{ face: 'heading', size: 13, weight: 500, tracking: 0 }" />

**Data/SM**: Geist Medium, 11 / 145%, 0%.

<TypeSample text="CB-2024-0193" :type="{ face: 'heading', size: 11, weight: 500, tracking: 0 }" />

**Label/Eyebrow**: Geist SemiBold, 11 / 130%, 8%, upper case.

<TypeSample text="PIPELINE" :type="{ face: 'heading', size: 11, weight: 600, tracking: 0.08 }" />

## Rules

- Sentence case everywhere except Label/Eyebrow, which is upper case.
- One display style per page. Headings step down one level at a time.
- Body text is never below 13px. Captions, at 11px, are only for metadata.
- Numbers, IDs and coordinates use the data styles with tabular numerals, so columns line up.
- Tighten tracking as size grows: 0% at 12px, about −2.5% at 36px, −5% at 72px.
