---
url: https://clawbio.ai/ClawBio/vitepress/docs/design-system/spacing.md
description: >-
  ClawBio's spacing scale on a 4px grid, its almost square corners, and the
  layout and control sizes built from them.
---

# Spacing and corners

A 4px base grid. Dense interface sits on 8 to 12px gaps, and sections breathe at 64 to 96px. Figma numbers its steps as Tailwind does (`space/4` is 16px). The site names them by their size in pixels.

## Spacing

| Figma       | On this site    | Size | Length                          |
| ----------- | --------------- | ---- | ------------------------------- |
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

{.cb-tokens}

Figma also has `space/10` (40px) and `space/20` (80px), which the site does not use.

## Corners

Almost square: enough to soften an edge without reading as rounded. The site uses two sizes and keeps the full radius for avatars and pills.

| Figma         | On this site       | Shape                              | Use for                                 |
| ------------- | ------------------ | ---------------------------------- | --------------------------------------- |
| `radius/sm`   | `--cb-radius-sm`   |    | The default: buttons, tags, cards, keys |
| `radius/md`   | `--cb-radius-md`   |    | Inputs and larger controls              |
| `radius/lg`   | `--cb-radius-lg`   |    | Panels                                  |
| `radius/xl`   | `--cb-radius-xl`   |    | Sheets and dialogs                      |
| `radius/2xl`  | `--cb-radius-2xl`  |   | Hero surfaces and imagery frames        |
| `radius/full` | `--cb-radius-full` |  | Avatars and pills                       |

{.cb-tokens}

## Layout

* New designs: content 1200px wide, in 12 columns with 24px gutters. A docs page is a 240px sidebar and a 720px reading column.
* Inside components: 4 to 12px. Between components: 16 to 24px. Between sections: 64 to 96px.
* Structure comes from 1px borders and steps in the background, not shadows.
* Controls are 28px (small), 36px (medium) or 44px (large) tall. Never go below 28px for a control.
