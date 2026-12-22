<script setup lang="ts">
// The benchmark run as a picture: a row per skill and a dot per test, filled when it passed and a
// ring when it failed. The leaderboard below it has the same numbers as text, so a screen reader
// hears one sentence here. All words come from the page's Markdown.
import { computed } from 'vue'

const { rows, labels } = defineProps<{
  rows: { name: string; pass: number; total: number }[]
  /** `summary`: the picture in one sentence; `passed`, `failed`: the key. */
  labels: Record<'failed' | 'passed' | 'summary', string>
}>()

/** The skills with the most tests first. */
const sorted = computed(() => rows.toSorted((a, b) => b.total - a.total))
</script>

<template>
  <figure class="tests">
    <div role="img" :aria-label="labels.summary">
      <div v-for="r in sorted" :key="r.name" class="row">
        <span class="name">{{ r.name }}</span>
        <span class="dots"><i v-for="n in r.total" :key="n" :class="{ failed: n > r.pass }"></i></span>
        <span class="count">{{ r.pass }} / {{ r.total }}</span>
      </div>
    </div>
    <figcaption>
      <span><i></i>{{ labels.passed }}</span>
      <span><i class="failed"></i>{{ labels.failed }}</span>
    </figcaption>
  </figure>
</template>

<style scoped>
.tests {
  margin: var(--cb-space-36) 0;
}

.row {
  display: grid;
  grid-template-columns: minmax(0, 4fr) minmax(0, 8fr) auto;
  gap: var(--cb-space-16);
  align-items: center;
  padding: var(--cb-space-8) 0;
  font-size: var(--cb-font-size-14);
}

.name {
  color: var(--cb-text);
}

.dots {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-4);
}

i {
  display: inline-block;
  width: var(--cb-space-9-6);
  height: var(--cb-space-9-6);
  border: var(--cb-border-width-2) solid var(--cb-accent);
  border-radius: 50%;
  background: var(--cb-accent);
}

.failed {
  border-color: var(--cb-danger);
  background: none;
}

.count {
  font-variant-numeric: tabular-nums;
  color: var(--cb-text-muted);
}

figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-20);
  margin-top: var(--cb-space-16);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

figcaption i {
  margin-inline-end: var(--cb-space-8);
}

@media (width <= 680px) {
  .row {
    grid-template-columns: 1fr auto;
  }

  .dots {
    grid-row: 2;
    grid-column: 1 / -1;
  }
}

@media (prefers-reduced-motion: no-preference) {
  .dots {
    animation: run var(--cb-duration-1000) ease-out;
  }
}

@keyframes run {
  from {
    clip-path: inset(0 100% 0 0);
  }
}
</style>
