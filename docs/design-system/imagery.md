---
title: Imagery
description: ClawBio's twelve animated genomics pieces as clips to play, the colour tokens they use, and where each kind goes on a page.
---

# Imagery

Twelve animated genomics pieces, each drawn with small marks: text characters, Braille, halftone dots or dither. In Figma they take their colours from the design system, so they follow dark and light. The clips here show the dark version. Play one to see it move.

## Structure

:::photos

- ![Clip of the particle helix](/docs/assets/design-system/particle-helix.mp4) **Particle helix**: a double helix of particles turns on its axis, and the near strands brighten.
- ![Clip of the bead helix](/docs/assets/design-system/bead-helix.mp4) **Bead helix**: a pearl helix rotates as it crosses the frame.
- ![Clip of the chromatin](/docs/assets/design-system/chromatin.mp4) **Chromatin**: fibres of nucleosome beads drift at different depths, in soft focus.
- ![Clip of the chromosome](/docs/assets/design-system/chromosome.mp4) **Chromosome**: a chromosome sways and turns slowly.
- ![Clip of the molecule](/docs/assets/design-system/molecule.mp4) **Molecule**: a ball-and-stick molecule rotates, with its heteroatoms lit.

:::

## Data

:::photos

- ![Clip of the sequence wall](/docs/assets/design-system/sequence-wall.mp4) **Sequence wall**: sequencing reads scroll past, and one variant column glows amber.
- ![Clip of the skill terminal](/docs/assets/design-system/skill-terminal.mp4) **Skill terminal**: a ClawBio skill run types itself out. Synthetic data.
- ![Clip of the Manhattan plot](/docs/assets/design-system/manhattan.mp4) **Manhattan plot**: a scan line sweeps the genome and lights the hits above the line. Synthetic data.

:::

The Manhattan plot and the terminal use synthetic data. Label them as illustrative wherever they appear.

## Texture

:::photos

- ![Clip of the dither field](/docs/assets/design-system/dither-field.mp4) **Dither field**: a twisting helix field flows from left to right, and the left 30% stays clear.
- ![Clip of the halftone virion](/docs/assets/design-system/halftone-virion.mp4) **Halftone virion**: a soft light crosses the dots of a virus particle.
- ![Clip of the halftone cells](/docs/assets/design-system/halftone-cells.mp4) **Halftone cells**: a soft light crosses the dots of a field of cells.
- ![Clip of the halftone karyotype](/docs/assets/design-system/halftone-karyotype.mp4) **Halftone karyotype**: a soft light crosses the dots of a set of chromosomes.

:::

## Colour tokens

These are the names in the Figma library. Each reads a role or a palette step.

:::tokens

| Token           | Dark                | Light               | Use for                           |
| --------------- | ------------------- | ------------------- | --------------------------------- |
| `--ascii-ink`   | `accent/default`    | `accent/default`    | The marks of every piece          |
| `--ascii-paper` | `bg/canvas`         | `bg/canvas`         | The ground behind the marks       |
| `--helix-lit`   | `green/200`         | `green/500`         | Near strands, heteroatoms, hits   |
| `--halftone-1`  | `green/950`         | `green/100`         | Halftone shadow step              |
| `--halftone-2`  | `green/600`         | `green/600`         | Halftone middle step              |
| `--halftone-3`  | `green/400`         | `green/800`         | Halftone light step               |
| Warning amber   | `status/warning/fg` | `status/warning/fg` | Variant column, terminal warnings |

:::

The helix on this site's landing page draws with `--cb-helix-1` to `--cb-helix-5`, from faint to strong.

## Placement

- **Galleries**: square crops on black, in a `radius/2xl` frame.
- **Page hero**: the piece fills the right half, with the headline on the left.
- **Behind text**: use the dither field, whose left 30% stays clear for a headline. Text never sits on a busy area.
- **Meaning**: the terminal, the Manhattan plot and the halftones carry a text description. The rest are decoration, so screen readers skip them.

## Files

Every piece ships in the [Figma library](https://www.figma.com/community/file/1716499167685592290) as a still (PNG and SVG, 2048 by 2048). The clips on this page are 480 by 480 and 8 seconds long.
