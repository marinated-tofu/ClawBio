---
title: Colour
description: ClawBio's colour tokens in dark and light, what each one is for, and the palette behind them. Press a colour to copy its hex value.
---

<script setup lang="ts">
import DesignToken from '../.vitepress/theme/components/DesignToken.vue'
import { data } from '../.vitepress/data/design-tokens.data.ts'

const palette = Object.keys(data.light).filter((name) => name.startsWith('palette-'))
</script>

# Colour

Black first, green for meaning. Neutrals are pure grey, so the green reads clearly as live, passed and do this. Designs and code use the role tokens below, never the palette.

Each token has a dark value, which is the default, and a light one. Press any colour to copy its hex value. In Figma every name here starts with `color/`.

## Background

| Figma        | On this site  | Dark                                        | Light                         | Use for                           |
| ------------ | ------------- | ------------------------------------------- | ----------------------------- | --------------------------------- |
| `bg/canvas`  | `--cb-bg`     | <DesignToken name="bg" scheme="dark" />     | <DesignToken name="bg" />     | Page background                   |
| `bg/surface` | `--cb-bg-alt` | <DesignToken name="bg-alt" scheme="dark" /> | <DesignToken name="bg-alt" /> | Sidebars, panels, sections        |
| `bg/raised`  | `--cb-bg-2`   | <DesignToken name="bg-2" scheme="dark" />   | <DesignToken name="bg-2" />   | Cards, popovers, menus, inputs    |
| `bg/hover`   | `--cb-bg-3`   | <DesignToken name="bg-3" scheme="dark" />   | <DesignToken name="bg-3" />   | Hover for rows and quiet controls |

{.cb-tokens}

## Text

| Figma            | On this site      | Dark                                            | Light                             | Use for                          |
| ---------------- | ----------------- | ----------------------------------------------- | --------------------------------- | -------------------------------- |
| `text/primary`   | `--cb-text`       | <DesignToken name="text" scheme="dark" />       | <DesignToken name="text" />       | Headings and strong text         |
| `text/secondary` | `--cb-text-body`  | <DesignToken name="text-body" scheme="dark" />  | <DesignToken name="text-body" />  | Body and supporting copy         |
| `text/muted`     | `--cb-text-muted` | <DesignToken name="text-muted" scheme="dark" /> | <DesignToken name="text-muted" /> | Captions, placeholders, metadata |
| `text/on-accent` | `--cb-on-accent`  | <DesignToken name="on-accent" scheme="dark" />  | <DesignToken name="on-accent" />  | Text on green fills              |

{.cb-tokens}

`bg/inverse` and `text/inverse` are `--cb-text` and `--cb-bg` the other way round.

## Border

| Figma            | On this site         | Dark                                               | Light                                | Use for                      |
| ---------------- | -------------------- | -------------------------------------------------- | ------------------------------------ | ---------------------------- |
| `border/default` | `--cb-border`        | <DesignToken name="border" scheme="dark" />        | <DesignToken name="border" />        | Default 1px borders          |
| `border/strong`  | `--cb-border-strong` | <DesignToken name="border-strong" scheme="dark" /> | <DesignToken name="border-strong" /> | Hover and emphasised borders |

{.cb-tokens}

`border/subtle`, for dividers inside cards, is `--cb-bg-3`.

## Accent

| Figma            | On this site        | Dark                                              | Light                               | Use for                                    |
| ---------------- | ------------------- | ------------------------------------------------- | ----------------------------------- | ------------------------------------------ |
| `accent/default` | `--cb-accent`       | <DesignToken name="accent" scheme="dark" />       | <DesignToken name="accent" />       | ClawBio green: live states, links, passes  |
| `accent/hover`   | `--cb-accent-hover` | <DesignToken name="accent-hover" scheme="dark" /> | <DesignToken name="accent-hover" /> | Hover on green                             |
| `accent/subtle`  | `--cb-accent-soft`  | <DesignToken name="accent-soft" scheme="dark" />  | <DesignToken name="accent-soft" />  | Tinted backgrounds for passed and selected |
| `accent/border`  | `--cb-accent-line`  | <DesignToken name="accent-line" scheme="dark" />  | <DesignToken name="accent-line" />  | Borders on tinted green surfaces           |

{.cb-tokens}

The site's main button and its green bands have their own token, `--cb-action`, with `--cb-on-action` for the text on it. Both are the same in dark and light. Pictures and icons use `--cb-art`, which is a darker green in the light so that it shows on white.

`bg/muted` has no token of its own here: use `--cb-bg-2`, or `--cb-bg-3` for a chip on a card.

## Status

| Figma               | On this site       | Dark                                             | Light                              | Use for                     |
| ------------------- | ------------------ | ------------------------------------------------ | ---------------------------------- | --------------------------- |
| `status/warning/fg` | `--cb-warn`        | <DesignToken name="warn" scheme="dark" />        | <DesignToken name="warn" />        | Warning text and icons      |
| `status/warning/bg` | `--cb-warn-soft`   | <DesignToken name="warn-soft" scheme="dark" />   | <DesignToken name="warn-soft" />   | Warning background          |
| `status/danger/fg`  | `--cb-danger`      | <DesignToken name="danger" scheme="dark" />      | <DesignToken name="danger" />      | Errors, destructive actions |
| `status/danger/bg`  | `--cb-danger-soft` | <DesignToken name="danger-soft" scheme="dark" /> | <DesignToken name="danger-soft" /> | Error background            |
| `status/info/fg`    | `--cb-info`        | <DesignToken name="info" scheme="dark" />        | <DesignToken name="info" />        | Information text and icons  |
| `status/info/bg`    | `--cb-info-soft`   | <DesignToken name="info-soft" scheme="dark" />   | <DesignToken name="info-soft" />   | Information background      |
| `focus/ring`        | `--cb-focus`       | <DesignToken name="focus" scheme="dark" />       | <DesignToken name="focus" />       | Focus outline, 3px          |

{.cb-tokens}

`status/success` is `--cb-tip` on `--cb-accent-soft`: the accent in the dark, and a deeper green in the light, so it stays apart from the warning for people who see red and green alike.

Large text may use `--cb-accent-large`, which is brighter than the accent in the light.

## Palette

Raw values. Only the role tokens read them, as `--cb-palette-*`.

<DesignToken v-for="name in palette" :key="name" :name="name" label />

## Rules

- **One green job at a time.** Green marks a live state, a pass or the thing to do. Never use it for decoration.
- **Status colours carry words.** A coloured tag always says what it means ("Passed", "Review"), so the meaning survives colour blindness and print.
- **Contrast is WCAG 2.2 AAA.** Text is at least 7:1 on its ground, and 4.5:1 from 24px up. Icons, the edges of cards and fields, chart marks and the focus ring are at least 3:1, so a card shows on every ground. `npm run test:cvd` checks the tokens and `npm run test:contrast` checks the pages.
- **Read tokens, never hex.** The copied hex values are for tools that cannot read a variable, such as a slide deck.
