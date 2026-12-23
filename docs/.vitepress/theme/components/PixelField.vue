<script setup lang="ts">
// A thousand squares that stand for everything a study began with. At each step the squares it
// loses turn into red outlines, then fade, until only those that got to the end are green.
import { computed } from 'vue'
import { ROW, SQUARES, pathsOf } from './story/field.ts'

const { counts, step } = defineProps<{
  /** How many there were at each step, the first being all of them. */
  counts: readonly number[]
  step: number
  /** What one square stands for, and what a red one means. */
  labels: { scale: string; lost: string }
}>()

const paths = computed(() => pathsOf(counts))
const last = computed(() => counts.length - 1)
const state = (i: number): string => {
  if (i === last.value || i >= step) {
    return 'here'
  }
  return i === step - 1 ? 'lost' : 'gone'
}
</script>

<template>
  <div class="field">
    <svg :viewBox="`0 0 ${ROW * 10} ${(SQUARES / ROW) * 10}`" shape-rendering="crispEdges">
      <path v-for="(d, i) in paths" :key="i" :class="state(i)" :d="d" />
    </svg>
    <p>
      <span><i></i>{{ labels.scale }}</span>
      <span :class="['key', { on: step > 0 }]"><i class="red"></i>{{ labels.lost }}</span>
    </p>
  </div>
</template>

<style scoped>
svg {
  display: block;
  width: 100%;
  height: auto;
}

path {
  stroke: transparent;
  stroke-width: 1.5;
  transition: var(--cb-duration-500) var(--cb-ease-standard);
  transition-property: fill, stroke;
}

.here {
  fill: var(--cb-accent);
}

.lost {
  fill: var(--cb-danger-soft);
  stroke: var(--cb-danger);
}

.gone {
  fill: var(--cb-bg-3);
}

.vp-doc p {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-4) var(--cb-space-20);
  margin: var(--cb-space-16) 0 0;
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

i {
  display: inline-block;
  width: var(--cb-space-9-6);
  height: var(--cb-space-9-6);
  margin-inline-end: var(--cb-space-8);
  background: var(--cb-accent);
}

.red {
  border: var(--cb-border-width-2) solid var(--cb-danger);
  background: none;
}

.key {
  visibility: hidden;
}

.key.on {
  visibility: visible;
}

@media (prefers-reduced-motion: reduce) {
  path {
    transition: none;
  }
}
</style>
