---
title: Charts
description: "ClawBio's chart style: four series colours, an area chart, columns, a headline number and sparklines, live on sample data."
---

<script setup lang="ts">
import DesignToken from '../.vitepress/theme/components/DesignToken.vue'
import SampleChart from '../.vitepress/theme/components/SampleChart.vue'
import StatTile from '../.vitepress/theme/components/StatTile.vue'
import samples from '../.vitepress/data/chart-samples.json'

const week = [
  { name: 'Pharmacogenomics', value: 1284 },
  { name: 'Ancestry', value: 846 },
  { name: 'Variant annotation', value: 612 },
  { name: 'Other', value: 301 },
]
const trend = (skill: keyof typeof samples.trends) =>
  samples.trends[skill].map((value, day) => ({ label: `Day ${String(day + 1)}`, value }))
</script>

# Charts

Thin, calm charts for run counts, coverage and timings. Lines are 2px, grids are hairlines, markers are squares and there are no circles. Point at a chart to read a value.

All numbers on this page are sample data, for illustration.

## Series colours

Four series in a fixed order. Series 1 is always first, and a single series always uses it, with no legend. Never cycle them, and never use the status colours as series. Press a colour to copy it. In Figma the names start with `color/`.

| Figma     | On this site   | Dark                                         | Light                          | Use for                         |
| --------- | -------------- | -------------------------------------------- | ------------------------------ | ------------------------------- |
| `chart/1` | `--cb-chart-1` | <DesignToken name="chart-1" scheme="dark" /> | <DesignToken name="chart-1" /> | Series 1, and any single series |
| `chart/2` | `--cb-chart-2` | <DesignToken name="chart-2" scheme="dark" /> | <DesignToken name="chart-2" /> | Series 2                        |
| `chart/3` | `--cb-chart-3` | <DesignToken name="chart-3" scheme="dark" /> | <DesignToken name="chart-3" /> | Series 3                        |
| `chart/4` | `--cb-chart-4` | <DesignToken name="chart-4" scheme="dark" /> | <DesignToken name="chart-4" /> | Series 4                        |

{.cb-tokens}

## Area chart

Change over time. A 2px line over an 8% wash with a 45° hatch, a dashed reference line with its name and value, and a square marker on the last point.

<SampleChart kind="area" title="Skill runs per day" :points="samples.runs" :target="400" />

## Column chart

Comparing a few categories. Columns are at most 24px wide, with the value on top.

<SampleChart kind="column" title="Median run time by skill, in seconds" :points="samples.times" />

## Headline number

One number, and a meter that splits it into parts: 2px ticks every 5px, coloured by part, then a legend of 8px squares with values.

<StatTile title="Skill runs this week" :parts="week" />

## Sparklines in tables

A trend beside each row: a 2px line in series 1, with a square on the last point and the change next to it.

| Skill          | Runs, last 14 days | Trend                                                                                     | Change |
| -------------- | ------------------ | ----------------------------------------------------------------------------------------- | ------ |
| `pharmgx`      | 424                | <SampleChart kind="spark" title="pharmgx, rising" :points="trend('pharmgx')" />           | +73%   |
| `ancestry`     | 266                | <SampleChart kind="spark" title="ancestry, falling" :points="trend('ancestry')" />        | -33%   |
| `vcf-annotate` | 188                | <SampleChart kind="spark" title="vcf-annotate, rising" :points="trend('vcf-annotate')" /> | +60%   |
| `scrna-qc`     | 95                 | <SampleChart kind="spark" title="scrna-qc, rising" :points="trend('scrna-qc')" />         | +17%   |

## Rules

- **One axis.** Never two y-scales. Two measures make two charts.
- **Legend from two series up.** Name up to four series directly as well, so colour is never the only cue.
- **Text stays in text colours.** Values and labels use text tokens, never the series colour.
- **Few labels.** Label the last point and the reference line, not every point.
- **Always a table.** Every chart has a table view, for screen readers and for copying numbers.
