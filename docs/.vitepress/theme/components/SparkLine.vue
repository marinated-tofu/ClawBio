<script setup lang="ts">
// A small line for a table's row, in the design system's chart style: a trend, with a square on the last point.
import { computed } from 'vue'

const { title, values } = defineProps<{
  /** What it shows and which way it goes, for screen readers. */
  title: string
  /** The values, in order. */
  values: readonly number[]
}>()

const SIZE = { width: 96, height: 24 }
/** The room round the line, for the square. */
const EDGE = 4

const places = computed(() => {
  const low = Math.min(...values)
  const span = Math.max(...values) - low
  const slot = (SIZE.width - 2 * EDGE) / (values.length - 1)
  return values.map((value, i) => ({
    x: EDGE + slot * i,
    y: SIZE.height - EDGE - ((value - low) / span) * (SIZE.height - 2 * EDGE),
  }))
})
const line = computed(() => `M${places.value.map(({ x, y }) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L')}`)
const mark = computed(() => {
  const { x = 0, y = 0 } = places.value.at(-1) ?? {}
  return { x: x - EDGE, y: y - EDGE, width: 2 * EDGE, height: 2 * EDGE }
})
</script>

<template>
  <svg v-bind="SIZE" role="img" :aria-label="title">
    <path :d="line" />
    <rect v-bind="mark" />
  </svg>
</template>

<style scoped>
path {
  fill: none;
  stroke-width: var(--cb-border-width-2);
  stroke: var(--cb-chart-1);
}

rect {
  fill: var(--cb-chart-1);
}
</style>
