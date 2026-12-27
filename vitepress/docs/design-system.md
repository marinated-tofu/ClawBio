---
url: https://clawbio.ai/ClawBio/vitepress/docs/design-system.md
description: >-
  The colours, type, spacing, motion, imagery, tone, components and charts that
  every ClawBio page and design is built from.
---

# ClawBio design system

Black first, green for meaning. These are the tokens, type, motion, imagery and components that every ClawBio page is built from.

![A twisting helix drawn in green dots, flowing from left to right](/assets/design-system/dither-field.mp4)

[Duplicate the design system in Figma](https://www.figma.com/community/file/1716499167685592290){.md-button .md-button--primary}

## Who this is for

* **Designers**: build new pages from the published Figma library. Reach for a token before a hex value and a component before a new frame.
* **Developers**: use the CSS variable named beside each token, such as `var(--cb-accent)`.
* **Researchers**: use the card, tag and data styles to present pipelines and results. IDs and coordinates go in data styles.
* **AI agents**: read tokens by name, never hex. Use a component that exists before you add one.
* **Clinicians**: there are no tokens to learn. The [card and tag](/design-system/components#card) show how results should read: plain words first, technical detail second.

## The pages

| Page                                                 | What it holds                                                   |
| ---------------------------------------------------- | --------------------------------------------------------------- |
| [Colour](/design-system/colour)                      | Every colour token, dark and light, and the palette behind them |
| [Typography](/design-system/typography)              | The two families and the 15 styles of the type scale            |
| [Spacing and corners](/design-system/spacing)        | The 4px grid, corners, layout and control sizes                 |
| [Motion](/design-system/motion)                      | Durations, easing curves to try and transition recipes          |
| [Imagery](/design-system/imagery)                    | The twelve animated genomics pieces and where they go           |
| [Tone](/design-system/tone)                          | How ClawBio sounds, with examples                               |
| [Components](/design-system/components)              | Button, tag, input, switch and checkbox, card, keyboard key     |
| [Charts](/design-system/charts)                      | Series colours, area, column, headline number and sparkline     |
| [Design guidelines](/contributing/design-guidelines) | The rules for skills, reports and docs, and the check for each  |

## What it is built on

| Layer               | In Figma                         | On this site                                                                                                   |
| ------------------- | -------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Components          | Named and shaped as in shadcn/ui | VitePress' own components, and a few Vue ones                                                                  |
| Styling             | Variables                        | CSS variables in [`tokens.css`](https://github.com/ClawBio/ClawBio/blob/main/docs/.vitepress/theme/tokens.css) |
| Display type        | Geist                            | Geist                                                                                                          |
| Body type           | Inter                            | Inter                                                                                                          |
| Label and data type | Geist Medium and SemiBold        | Geist, and Geist Mono for code                                                                                 |
| Colour              | Pure greys and ClawBio green     | The same, checked for contrast in both schemes                                                                 |

## Token naming

A Figma variable is named by its role, then its variant. The site's CSS variables follow the same roles with shorter names, and each page here lists the two side by side.

| Pattern                      | In Figma                 | On this site                      |
| ---------------------------- | ------------------------ | --------------------------------- |
| `color / {role} / {variant}` | `color/bg/raised`        | `var(--cb-bg-2)`                  |
| `space / {step}`             | `space/4`                | `var(--cb-space-16)`, named in px |
| `radius / {size}`            | `radius/2xl`             | `var(--cb-radius-2xl)`            |
| `motion / ease / {name}`     | `motion/ease/smooth-out` | `var(--cb-ease-standard)`         |

::: info Where Figma and the site differ
The Figma library holds the values of 20 Dec 2026. The colours, spacing and corners on these pages are read from the site's `tokens.css` when the site is built, so they are always the ones in use. Where the two differ, the site is right.
:::
