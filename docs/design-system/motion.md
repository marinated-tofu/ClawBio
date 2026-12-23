---
title: Motion
description: ClawBio's durations, easing curves you can play, transition recipes, and how the animated imagery moves.
---

<script setup lang="ts">
import EaseCurve from '../.vitepress/theme/components/EaseCurve.vue'
</script>

# Motion

Quiet, quick and purposeful. Motion explains what changed: where a menu came from, that a number updated, that a run finished. One curve does most of the work, `cubic-bezier(0.22, 1, 0.36, 1)`: a fast start with a long soft landing. Keep almost everything between 150 and 400ms.

- **Fast in, soft out.** Enter with smooth-out. Exit faster than you enter: open in 250ms, close in 150ms.
- **Small distances.** Move 4 to 12px, and scale from 0.96 or 0.97. Big travel is only for sheets and pages.
- **Blur hides swaps.** Swap text and numbers with a 2px blur and a 4px rise, so changes feel continuous.
- **Respect reduced motion.** With reduced motion on, keep opacity fades and drop all movement and scale.

## Duration

| Figma                       | Time  | Use for                          |
| --------------------------- | ----- | -------------------------------- |
| `motion/duration/stagger`   | 40ms  | Delay between list items         |
| `motion/duration/micro`     | 80ms  | Press feedback, colour swaps     |
| `motion/duration/quick`     | 150ms | Hover, tooltips, dropdown close  |
| `motion/duration/fast`      | 250ms | Dropdown open, toggles, tabs     |
| `motion/duration/medium`    | 350ms | Dialogs, sheets, card resize     |
| `motion/duration/slow`      | 400ms | Reveals, text swap with blur     |
| `motion/duration/very-slow` | 600ms | Page-level moves and drag return |

{.cb-tokens}

The site's own animations use `--cb-duration-300`, `--cb-duration-400` and `--cb-duration-500`.

## Easing

Press a curve to play it over 600ms, and press it again to bring the square back.

**`motion/ease/smooth-out`**: the default for entering interface. On this site it is `--cb-ease-standard`.

<EaseCurve name="smooth-out" :curve="[0.22, 1, 0.36, 1]" />

**`motion/ease/glide`**: moving between positions, such as a tab indicator or a navigation wipe.

<EaseCurve name="glide" :curve="[0.77, 0, 0.175, 1]" />

**`motion/ease/bounce`**: playful pop-ins, such as tags and counters.

<EaseCurve name="bounce" :curve="[0.34, 1.56, 0.64, 1]" />

**`motion/ease/bounce-strong`**: avatar lift and celebratory checks. Use it sparingly.

<EaseCurve name="bounce-strong" :curve="[0.34, 3.85, 0.64, 1]" />

**`motion/ease/in-out`**: loops and shimmer.

<EaseCurve name="in-out" :curve="[0.42, 0, 0.58, 1]" />

**`motion/ease/exit`**: exits and dismissals.

<EaseCurve name="exit" :curve="[0.42, 0, 1, 1]" />

## Transition recipes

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

## Motion in imagery

The [genomics pieces](/design-system/imagery) move at a slow, constant rate, so nothing in them snaps. Anything around them that eases, such as a hero fading in, uses smooth-out at 350ms.

| Rule           | Setting                                                                           |
| -------------- | --------------------------------------------------------------------------------- |
| Speed          | Between 0.5 and 1.5. In a hero: 1. Behind body text: 0.5                          |
| Reduced motion | One still frame, with no animation                                                |
| Off screen     | Paused when scrolled out of view, and playing again when visible                  |
| Clips          | 8 seconds at 30 frames a second, in H.264, for Figma prototypes, decks and social |
