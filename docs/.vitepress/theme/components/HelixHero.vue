<script setup lang="ts">
// The landing page's first screen: its Markdown (the headline, how to install and the buttons) over
// the helix.
import { onBeforeUnmount, onMounted, useTemplateRef } from 'vue'
import { startHelix } from './home/helix.ts'

defineSlots<{ default: () => unknown }>()

const canvas = useTemplateRef<HTMLCanvasElement>('canvas')
const stage = useTemplateRef<HTMLElement>('stage')
let stop: (() => void) | null = null
onMounted(() => {
  if (canvas.value && stage.value) {
    stop = startHelix(canvas.value, stage.value)
  }
})
onBeforeUnmount(() => {
  stop?.()
})
</script>

<template>
  <div ref="stage" class="hero">
    <canvas ref="canvas" aria-hidden="true"></canvas>
    <div class="words">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.hero {
  position: relative;
  overflow: hidden;
  min-height: calc(var(--cb-viewport-min) - var(--cb-nav-height));
  padding: var(--cb-hero-top) var(--cb-gutter) var(--cb-hero-bottom);
}

canvas {
  --ink-1: var(--cb-helix-1);
  --ink-2: var(--cb-helix-2);
  --ink-3: var(--cb-helix-3);
  --ink-4: var(--cb-helix-4);
  --ink-5: var(--cb-helix-5);

  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  font-family: var(--cb-font-mono);
  pointer-events: none;
}

.words {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: var(--cb-measure-wide);
  margin: 0 auto;
  text-align: center;
}
</style>
