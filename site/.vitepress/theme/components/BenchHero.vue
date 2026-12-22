<script setup lang="ts">
// The Benchmarks page's first screen: its Markdown (the headline) beside a rex made of the run's own
// tests, one square each, filled when the test passed and hollow when it failed. Under them each
// skill has its own row of squares: point at one, or choose it, to find its tests in the rex. All
// words come from the page.
import { computed, ref } from 'vue'
import { rexCells } from './benchmarks/rex-cells.ts'

const { rows, labels } = defineProps<{
  rows: { name: string; pass: number; total: number }[]
  /** `summary`: the picture in one sentence; `passed`, `failed`: the key; `list`: the skills' accessible name. */
  labels: Record<'failed' | 'list' | 'passed' | 'summary', string>
}>()
defineSlots<{ default: () => unknown }>()

/** The skills with the most tests first. */
const skills = computed(() => rows.toSorted((a, b) => b.total - a.total))
const tests = computed(() =>
  skills.value.flatMap((s) => Array.from({ length: s.total }, (_, i) => ({ skill: s.name, failed: i >= s.pass }))),
)
const rex = computed(() => rexCells(tests.value.length))
/** The skill chosen, and the one under the pointer: its tests stand out. '' for none. */
const chosen = ref('')
const pointed = ref('')
const shown = computed(() => pointed.value || chosen.value)
</script>

<template>
  <div class="bench-hero">
    <div class="words"><slot /></div>
    <figure>
      <svg :viewBox="`0 0 ${rex.width * 10} ${rex.height * 10}`" role="img" :aria-label="labels.summary">
        <rect
          v-for="(t, i) in tests"
          :key="i"
          :class="{ failed: t.failed, faint: shown !== '' && shown !== t.skill }"
          :x="(rex.cells[i]?.x ?? 0) * 10 + 1"
          :y="(rex.cells[i]?.y ?? 0) * 10 + 1"
          width="8"
          height="8"
        />
      </svg>
      <figcaption>
        <span><i></i>{{ labels.passed }}</span>
        <span><i class="failed"></i>{{ labels.failed }}</span>
      </figcaption>
    </figure>
  </div>
  <div class="skills" role="group" :aria-label="labels.list">
    <button
      v-for="s in skills"
      :key="s.name"
      type="button"
      :aria-pressed="chosen === s.name"
      @pointerenter="pointed = s.name"
      @pointerleave="pointed = ''"
      @click="chosen = chosen === s.name ? '' : s.name"
    >
      {{ s.name }} <strong>{{ s.pass }} / {{ s.total }}</strong>
      <span class="row" aria-hidden="true"><i v-for="n in s.total" :key="n" :class="{ failed: n > s.pass }"></i></span>
    </button>
  </div>
</template>

<style scoped>
.bench-hero,
.skills {
  display: grid;
  padding-inline: max(var(--cb-gutter), calc((100% - var(--cb-measure-page)) / 2));
}

.bench-hero {
  grid-template-columns: minmax(0, 7fr) minmax(0, 6fr);
  gap: var(--cb-space-64);
  align-items: center;
  min-height: var(--cb-event-hero);
  padding-block: var(--cb-space-48);
}

.words :slotted(h1) {
  margin: var(--cb-space-16) 0 0;
  font-size: var(--cb-font-size-fluid-32-5vw-51);
  line-height: var(--cb-leading-hero);
}

.words :slotted(p:last-child) {
  max-width: var(--cb-measure-hero);
  margin: var(--cb-space-24) 0 0;
  font-size: var(--cb-font-size-17-6);
}

figure {
  margin: 0;
}

svg {
  display: block;
  width: 100%;
  height: auto;
}

rect {
  fill: var(--cb-accent);
  stroke: var(--cb-accent);
  stroke-width: 1.5;
  transition: opacity var(--cb-duration-300);
}

rect.failed {
  fill: none;
  stroke: var(--cb-danger);
}

.faint {
  opacity: 0.18;
}

figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-20);
  justify-content: center;
  margin-top: var(--cb-space-24);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

i {
  display: inline-block;
  width: var(--cb-space-9-6);
  height: var(--cb-space-9-6);
  margin-inline-end: var(--cb-space-8);
  border: var(--cb-border-width-2) solid var(--cb-accent);
  background: var(--cb-accent);
}

i.failed {
  border-color: var(--cb-danger);
  background: none;
}

.skills {
  grid-template-columns: repeat(5, minmax(0, 1fr));
  padding-block: var(--cb-space-12);
  border-block: var(--cb-border-width) solid var(--cb-border);
  background: var(--cb-bg-2);
}

/* the words line up with the page; the ground under the pointer reaches past them */
button {
  display: flex;
  flex-direction: column;
  margin-inline: calc(-1 * var(--cb-space-12)) var(--cb-space-12);
  padding: var(--cb-space-16) var(--cb-space-12);
  font-size: var(--cb-font-size-13);
  text-align: start;
  color: var(--cb-text-muted);
  overflow-wrap: anywhere;
  cursor: pointer;
}

button:hover,
button[aria-pressed='true'] {
  color: var(--cb-text);
  background: var(--cb-accent-soft);
}

strong {
  font-family: var(--cb-font-heading);
  font-size: var(--cb-font-size-24);
  font-weight: var(--cb-weight-title);
  font-variant-numeric: tabular-nums;
  letter-spacing: var(--cb-tracking-heading);
  color: var(--cb-text);
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-2);
  margin-top: var(--cb-space-6);
}

.row i {
  width: var(--cb-space-6);
  height: var(--cb-space-6);
  margin: 0;
  border-width: var(--cb-border-width);
}

@media (width <= 960px) {
  .bench-hero {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--cb-space-36);
  }

  .skills {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
