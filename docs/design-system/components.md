---
title: Components
description: ClawBio's button, tag, input, switch and checkbox, card and keyboard key, live on the page, with when and how to use each.
---

<script setup lang="ts">
import DesignSample from '../.vitepress/theme/components/DesignSample.vue'

const buttons = {
  kind: 'button',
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
} as const
const field = {
  kind: 'field',
  label: 'Sample ID',
  hint: 'Found on the sample tube label, for example CB-2024-0193.',
  fix: 'Sample IDs start with CB- and have 8 digits, for example CB-2024-0193.',
  value: 'CB-0000',
  pattern: String.raw`^CB-\d{4}-\d{4}$`,
} as const
const choices = {
  kind: 'choice',
  name: 'Run settings',
  items: [
    { text: 'Auto-run QC on upload', look: 'switch', on: true },
    { text: 'Email me when a run fails', look: 'switch', on: false },
    { text: 'Include variant calls (VCF)', look: 'checkbox', on: true },
    { text: 'Include raw reads (FASTQ)', look: 'checkbox', on: false },
  ],
} as const
const cards = {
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
      text: 'Checks 12 genes that change how patients respond to common drugs.',
      status: 'Passed, 12 min ago',
      chosen: true,
    },
  ],
} as const
</script>

# Components

Each component is live and follows the site's theme: use the page's "Dark mode" switch to see it in dark and in light. Names and numbers in the samples are made up.

## Button

Triggers an action. Labels are in sentence case, one to three words, verb first ("Run pipeline", "Export report"). One primary button per view.

<DesignSample :sample="buttons" />

| Variant   | Fill                                        | Use for                                    |
| --------- | ------------------------------------------- | ------------------------------------------ |
| Primary   | `--cb-action`, with `--cb-on-action`        | The one main action of the view            |
| Secondary | `bg/inverse`, with `text/inverse`           | A strong second action                     |
| Outline   | `bg/raised`, with `border/default`          | Neutral actions in toolbars                |
| Ghost     | None, and `bg/hover` on hover               | Cancel and other quiet actions             |
| Danger    | `status/danger/bg`, with `status/danger/fg` | Destructive actions, always with a confirm |

A small button is 28px tall and a medium one 36px. A press scales it to 0.97 over 80ms with smooth-out. In a page's Markdown, `{.md-button .md-button--primary}` after a link gives the site's own button.

## Tag

A square label for a status, a category or a version: a flat box, never a pill. Text only, with no status dot, in one or two words.

<Badge type="tip" text="Passed" /> <Badge type="warning" text="Needs review" /> <Badge type="danger" text="Failed" /> <Badge type="info" text="GRCh38" />

| Run            | Status                                 |
| -------------- | -------------------------------------- |
| `CB-2024-0193` | <Badge type="tip" text="Passed" />     |
| `CB-2024-0194` | <Badge type="warning" text="Review" /> |
| `CB-2024-0195` | <Badge type="danger" text="Failed" />  |
| `CB-2024-0196` | Queued                                 |

If the column header already says "Status", coloured text without the box is usually enough. In a page's Markdown a tag is VitePress' `Badge`.

## Input

Collects short text. Always pair it with a visible label, and use the help text to explain the format before an error happens. Write an error as a fix, not a fault: "Sample IDs start with CB-" rather than "Invalid input". Change the sample ID to see the check.

<DesignSample :sample="field" />

36px tall, `radius/md`, filled with `bg/muted`. Focus draws a 2px `focus/ring`.

## Switch and checkbox

Use a switch for a setting that takes effect straight away. Use a checkbox when the choice is submitted later, or when several options can be picked. The label is always on the right.

<DesignSample :sample="choices" />

## Card

Groups everything about one object. The line at the top says what kind of thing it is, the title says which one, the body says what it does in plain words a clinician can follow, and the last line carries its status and time.

<DesignSample :sample="cards" />

On hover the border is `border/strong`. A selected card is `accent/subtle` with an accent border.

## Keyboard key

Shows a keyboard shortcut. Keep shortcuts visible next to the action they trigger, so people and agents can learn them.

| Action          | Keys                         |
| --------------- | ---------------------------- |
| Open the search | <kbd>Ctrl</kbd> <kbd>K</kbd> |
| Search samples  | <kbd>/</kbd>                 |
