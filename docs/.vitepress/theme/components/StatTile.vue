<script setup lang="ts">
// One headline number and the parts it is made of: a meter of ticks in the chart colours, then what
// each colour stands for.
import { computed } from 'vue'

const { title, parts } = defineProps<{
  /** What the number counts. */
  title: string
  /** What it is made of. */
  parts: readonly { name: string; value: number }[]
}>()

const TICKS = 60
const STEP = 5
const format = (n: number): string => n.toLocaleString('en-GB')
const total = computed(() => parts.reduce((sum, p) => sum + p.value, 0))
/** The part each tick belongs to, in the parts' order. */
const ticks = computed(() =>
  Array.from({ length: TICKS }, (_, tick) => {
    const reached = ((tick + 0.5) / TICKS) * total.value
    let sum = 0
    return parts.findIndex((p) => {
      sum += p.value
      return reached < sum
    })
  }),
)
</script>

<template>
  <div class="tile">
    <p>
      {{ title }} <b class="total">{{ format(total) }}</b>
    </p>
    <svg class="meter" :viewBox="`0 0 ${TICKS * STEP} 16`" preserveAspectRatio="none" aria-hidden="true">
      <rect v-for="(part, i) in ticks" :key="i" :class="`ink-${part + 1}`" :x="i * STEP" width="2" height="16" />
    </svg>
    <ul>
      <li v-for="(p, i) in parts" :key="p.name">
        <svg viewBox="0 0 8 8" aria-hidden="true"><rect :class="`ink-${i + 1}`" width="8" height="8" /></svg>
        {{ p.name }} <b>{{ format(p.value) }}</b>
      </li>
    </ul>
  </div>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component; the
   inks' numbers are the parts' places */
.tile {
  margin: var(--cb-space-16) 0;
  padding: var(--cb-space-16);
  border: var(--cb-border-width) solid var(--cb-border);
  font-size: var(--cb-font-size-14);
  background: var(--cb-bg-2);
}

.vp-doc p {
  margin: 0;
  line-height: var(--cb-leading-normal);
}

.vp-doc .total {
  display: block;
  font-family: var(--cb-font-heading);
  font-size: var(--cb-font-size-40);
  color: var(--cb-text);
}

.meter {
  width: 100%;
  height: var(--cb-space-16);
}

.vp-doc ul {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-4) var(--cb-space-20);
  margin: var(--cb-space-12) 0 0;
  padding: 0;
  list-style: none;
}

.vp-doc li {
  display: flex;
  gap: var(--cb-space-8);
  align-items: center;
  margin: 0;
}

li svg {
  width: var(--cb-space-8);
}

.ink-1 {
  fill: var(--cb-chart-1);
}

.ink-2 {
  fill: var(--cb-chart-2);
}

.ink-3 {
  fill: var(--cb-chart-3);
}

.ink-4 {
  fill: var(--cb-chart-4);
}
</style>
