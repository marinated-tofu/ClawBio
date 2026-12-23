<script setup lang="ts">
// A chart in the design system's style: an area over time, columns to compare, or a sparkline for a
// table's row. The pointer picks a point, which is read out above the chart; every chart but a
// sparkline also has its numbers as a table.
import { computed, onBeforeUnmount, onMounted, ref, useId, useTemplateRef } from 'vue'

export interface Point {
  label: string
  value: number
}
const {
  kind,
  title,
  points,
  target = 0,
} = defineProps<{
  kind: 'area' | 'column' | 'spark'
  /** What the chart measures, with its unit. */
  title: string
  points: readonly Point[]
  /** A dashed reference line. */
  target?: number
}>()

const WORDS = { target: 'Target', table: 'Show as table' }
const SPARK = { width: 96, height: 24, top: 4, bottom: 4, side: 4 }
/** The widest a column gets. */
const COLUMN = 24
/** The room a column's name needs. */
const NAME = 90
const GRID = [0, 0.5, 1]

const hatch = useId()
const figure = useTemplateRef<HTMLElement>('figure')
const width = ref(640)
const picked = ref<number>()
let watcher: ResizeObserver | undefined

const format = (n: number): string => n.toLocaleString('en-GB')
const box = computed(() =>
  kind === 'spark' ? SPARK : { width: width.value, height: 200, top: 24, bottom: 36, side: kind === 'area' ? 4 : 0 },
)
const values = computed(() => points.map((p) => p.value))
const low = computed(() => (kind === 'spark' ? Math.min(...values.value) : 0))
const high = computed(() => {
  const most = Math.max(...values.value, target)
  const step = 10 ** Math.floor(Math.log10(most))
  return kind === 'spark' ? most : Math.ceil(most / step) * step
})
/** A column has a slot of its own; a line runs from edge to edge. */
const slot = computed(
  () => (box.value.width - 2 * box.value.side) / (kind === 'column' ? points.length : points.length - 1),
)
const x = (i: number): number => box.value.side + slot.value * (kind === 'column' ? i + 0.5 : i)
const y = (value: number): number => {
  const { top, bottom, height } = box.value
  return height - bottom - ((value - low.value) / (high.value - low.value)) * (height - top - bottom)
}
const line = computed(() => `M${values.value.map((v, i) => `${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('L')}`)
/** Columns' names take turns on two lines where they are close together. */
const labelY = (i: number): number => box.value.height - (slot.value < NAME && i % 2 === 1 ? 6 : 20)
const last = computed(() => points.length - 1)
const at = computed(() => picked.value ?? last.value)
const mark = computed(() => ({ x: x(at.value) - 4, y: y(values.value[at.value] ?? 0) - 4, width: 8, height: 8 }))

function pick(e: PointerEvent): void {
  const from = (e.currentTarget as Element).getBoundingClientRect().left
  const i = (e.clientX - from - box.value.side) / slot.value
  picked.value = Math.min(last.value, Math.max(0, kind === 'column' ? Math.floor(i) : Math.round(i)))
}
onMounted(() => {
  if (figure.value) {
    watcher = new ResizeObserver(() => {
      width.value = figure.value?.querySelector('svg')?.getBoundingClientRect().width || width.value
    })
    watcher.observe(figure.value)
  }
})
onBeforeUnmount(() => {
  watcher?.disconnect()
})
</script>

<template>
  <svg v-if="kind === 'spark'" class="spark" v-bind="SPARK" role="img" :aria-label="title">
    <path class="line" :d="line" />
    <rect class="mark" v-bind="mark" />
  </svg>
  <figure v-else ref="figure" class="chart">
    <figcaption>
      {{ title }}
      <span v-if="picked !== undefined"
        >{{ points[picked]?.label }} <b>{{ format(values[picked] ?? 0) }}</b></span
      >
    </figcaption>
    <svg
      :viewBox="`0 0 ${box.width} ${box.height}`"
      role="img"
      :aria-label="title"
      @pointermove="pick"
      @pointerleave="picked = undefined"
    >
      <path v-for="g in GRID" :key="g" class="grid" :d="`M0 ${y(high * g)}H${box.width}`" />
      <template v-if="kind === 'area'">
        <pattern :id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <path class="hatch" d="M0 0V6" />
        </pattern>
        <path class="wash" :d="`${line}V${y(0)}H${x(0)}Z`" />
        <path :fill="`url(#${hatch})`" :d="`${line}V${y(0)}H${x(0)}Z`" />
        <template v-if="target > 0">
          <path class="target" :d="`M0 ${y(target)}H${box.width}`" />
          <text x="4" :y="y(target) - 6">{{ WORDS.target }} {{ format(target) }}</text>
        </template>
        <path class="line" :d="line" />
        <path v-if="picked !== undefined" class="cross" :d="`M${x(picked)} ${box.top}V${y(0)}`" />
        <rect class="mark" v-bind="mark" />
        <text x="4" :y="box.height - 20">{{ points[0]?.label }}</text>
        <text :x="box.width - 4" :y="box.height - 20" text-anchor="end">{{ points[last]?.label }}</text>
      </template>
      <g v-for="(p, i) in kind === 'column' ? points : []" :key="p.label" :class="{ dim: i !== (picked ?? i) }">
        <rect
          class="mark"
          :x="x(i) - Math.min(COLUMN, slot / 2) / 2"
          :y="y(p.value)"
          :width="Math.min(COLUMN, slot / 2)"
          :height="y(0) - y(p.value)"
          rx="1"
        />
        <text :x="x(i)" :y="y(p.value) - 6" text-anchor="middle">{{ format(p.value) }}</text>
        <text :x="x(i)" :y="labelY(i)" text-anchor="middle">{{ p.label }}</text>
      </g>
    </svg>
    <details>
      <summary>{{ WORDS.table }}</summary>
      <table>
        <tbody>
          <tr v-for="p in points" :key="p.label">
            <th scope="row">{{ p.label }}</th>
            <td>{{ format(p.value) }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </figure>
</template>

<style scoped>
.chart {
  margin: var(--cb-space-16) 0;
  padding: var(--cb-space-16);
  border: var(--cb-border-width) solid var(--cb-border);
  background: var(--cb-raised);
}

figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-8);
  justify-content: space-between;
  margin-bottom: var(--cb-space-8);
  font-size: var(--cb-font-size-14);
}

.chart > svg {
  overflow: visible;
  width: 100%;
}

path {
  fill: none;
  stroke-width: var(--cb-border-width);
}

text {
  font-size: var(--cb-font-size-graph);
  fill: var(--cb-text-muted);
}

.grid {
  stroke: var(--cb-border);
}

.line {
  stroke-width: var(--cb-border-width-2);
  stroke: var(--cb-chart-1);
}

.mark {
  fill: var(--cb-chart-1);
}

.wash {
  opacity: var(--cb-tint-8);
  fill: var(--cb-chart-1);
}

.hatch {
  opacity: var(--cb-tint-20);
  stroke: var(--cb-chart-1);
}

.target {
  stroke: var(--cb-text-muted);
  stroke-dasharray: 4 4;
}

.cross {
  stroke: var(--cb-border-strong);
}

.dim .mark {
  opacity: 0.4;
}

summary {
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
  cursor: pointer;
}

th {
  text-align: start;
}
</style>
