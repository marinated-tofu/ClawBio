---
title: Spacing and corners
description: ClawBio's spacing scale on a 4px grid, its almost square corners, and the layout and control sizes built from them.
---

<script setup lang="ts">
import DesignToken from '../.vitepress/theme/components/DesignToken.vue'
</script>

# Spacing and corners

A 4px base grid. Dense interface sits on 8 to 12px gaps, and sections breathe at 64 to 96px. Figma numbers its steps as Tailwind does (`space/4` is 16px). The site names them by their size in pixels.

## Spacing

| Figma       | On this site    | Size | Length                          |
| ----------- | --------------- | ---- | ------------------------------- |
| `space/0-5` | `--cb-space-2`  | 2px  | <DesignToken name="space-2" />  |
| `space/1`   | `--cb-space-4`  | 4px  | <DesignToken name="space-4" />  |
| `space/1-5` | `--cb-space-6`  | 6px  | <DesignToken name="space-6" />  |
| `space/2`   | `--cb-space-8`  | 8px  | <DesignToken name="space-8" />  |
| `space/3`   | `--cb-space-12` | 12px | <DesignToken name="space-12" /> |
| `space/4`   | `--cb-space-16` | 16px | <DesignToken name="space-16" /> |
| `space/5`   | `--cb-space-20` | 20px | <DesignToken name="space-20" /> |
| `space/6`   | `--cb-space-24` | 24px | <DesignToken name="space-24" /> |
| `space/8`   | `--cb-space-32` | 32px | <DesignToken name="space-32" /> |
| `space/12`  | `--cb-space-48` | 48px | <DesignToken name="space-48" /> |
| `space/16`  | `--cb-space-64` | 64px | <DesignToken name="space-64" /> |
| `space/24`  | `--cb-space-96` | 96px | <DesignToken name="space-96" /> |

{.cb-tokens}

Figma also has `space/10` (40px) and `space/20` (80px), which the site does not use.

## Corners

Almost square: enough to soften an edge without reading as rounded. The site uses two sizes and keeps the full radius for avatars and pills.

| Figma         | On this site       | Shape                              | Use for                                 |
| ------------- | ------------------ | ---------------------------------- | --------------------------------------- |
| `radius/sm`   | `--cb-radius-sm`   | <DesignToken name="radius-sm" />   | The default: buttons, tags, cards, keys |
| `radius/md`   | `--cb-radius-md`   | <DesignToken name="radius-md" />   | Inputs and larger controls              |
| `radius/lg`   | `--cb-radius-lg`   | <DesignToken name="radius-lg" />   | Panels                                  |
| `radius/xl`   | `--cb-radius-xl`   | <DesignToken name="radius-xl" />   | Sheets and dialogs                      |
| `radius/2xl`  | `--cb-radius-2xl`  | <DesignToken name="radius-2xl" />  | Hero surfaces and imagery frames        |
| `radius/full` | `--cb-radius-full` | <DesignToken name="radius-full" /> | Avatars and pills                       |

{.cb-tokens}

## Layout

- New designs: content 1200px wide, in 12 columns with 24px gutters. A docs page is a 240px sidebar and a 720px reading column.
- Inside components: 4 to 12px. Between components: 16 to 24px. Between sections: 64 to 96px.
- Structure comes from 1px borders and steps in the background, not shadows.
- Controls are 28px (small), 36px (medium) or 44px (large) tall. Never go below 28px for a control.
