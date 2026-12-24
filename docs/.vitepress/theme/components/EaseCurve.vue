<script setup lang="ts">
// An easing curve: its graph, and a square that travels by it when pressed and comes back when pressed
// again. Under reduced motion the square changes sides without travelling.
import { computed, ref, useTemplateRef } from 'vue'

const { name, curve } = defineProps<{
  /** What the curve is called. */
  name: string
  /** Its two control points, as in cubic-bezier(). */
  curve: readonly [number, number, number, number]
}>()

const PLAY_MS = 600
const SIZE = 100
/** The graph's room above, for curves that overshoot, and below. */
const ABOVE = 105
const BELOW = 5

const mark = useTemplateRef<HTMLElement>('mark')
const across = ref(false)
const css = computed(() => `cubic-bezier(${curve.join(', ')})`)
const path = computed(() => {
  const [x1, y1, x2, y2] = curve.map((n) => n * SIZE) as [number, number, number, number]
  return `M0 ${SIZE}C${x1} ${SIZE - y1} ${x2} ${SIZE - y2} ${SIZE} 0`
})

function play(): void {
  const sides = ['0%', '70%']
  across.value = !across.value
  mark.value?.animate(
    { insetInlineStart: across.value ? sides : sides.toReversed() },
    {
      duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : PLAY_MS,
      easing: css.value,
      fill: 'forwards',
    },
  )
}
</script>

<template>
  <button type="button" class="ease" @click="play">
    <svg :viewBox="`-4 ${-ABOVE} ${SIZE + 8} ${ABOVE + SIZE + BELOW}`" aria-hidden="true">
      <path class="frame" :d="`M0 0H${SIZE}M0 ${SIZE}H${SIZE}`" />
      <path class="line" :d="path" />
    </svg>
    <span class="words">
      <b>{{ name }}</b>
      <span class="value">{{ css }}</span>
      <span class="track"><i ref="mark" /></span>
    </span>
  </button>
</template>

<style scoped>
.ease {
  display: flex;
  gap: var(--cb-space-20);
  align-items: center;
  width: 100%;
  margin-block: var(--cb-space-12);
  padding: var(--cb-space-12) var(--cb-space-16);
  border: var(--cb-border-width) solid var(--cb-border);
  text-align: start;
  background: var(--cb-bg-2);
}

.ease:hover {
  border-color: var(--cb-border-strong);
}

svg {
  flex: none;
  width: var(--cb-space-64);
}

path {
  fill: none;
  stroke-width: var(--cb-border-width);
  stroke: var(--cb-border-strong);
}

.line {
  stroke-width: var(--cb-border-width-4);
  stroke: var(--cb-accent);
}

.words {
  display: grid;
  flex: 1;
  gap: var(--cb-space-8);
  justify-items: start;
}

.value {
  font-family: var(--cb-font-mono);
  font-size: var(--cb-font-size-13);
}

.track {
  position: relative;
  width: 100%;
  height: var(--cb-space-16);
  border-bottom: var(--cb-border-width) solid var(--cb-border-strong);
}

.track i {
  position: absolute;
  inset-inline-start: 0;
  width: var(--cb-space-12);
  height: var(--cb-space-12);
  background: var(--cb-accent);
}
</style>
