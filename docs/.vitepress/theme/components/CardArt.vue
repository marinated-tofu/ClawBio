<script setup lang="ts">
// The picture of a PixelCards card: a large word, the lines of a command, a row of tests, a drawing, or a dino.
import PixelRex from './PixelRex.vue'
import type { Card } from './community/cards.ts'
import { pixelPath } from './home/pixel-art.ts'

const { card } = defineProps<{
  /** The card whose picture this is. */
  card: Card
}>()
</script>

<template>
  <p v-if="card.word" class="word" :data-word="card.word" aria-hidden="true"></p>
  <pre v-else-if="card.code"><code v-for="line in card.code" :key="line">{{ line }}</code></pre>
  <div v-else-if="card.tests" class="tests" aria-hidden="true">
    <i v-for="n in card.tests.total" :key="n" :class="{ failed: n > card.tests.pass }"></i>
  </div>
  <svg v-else-if="card.art" viewBox="0 0 9 9" shape-rendering="crispEdges" aria-hidden="true">
    <path :d="pixelPath(card.art)" />
  </svg>
  <PixelRex v-else :dino="card.dino" :crown="card.crown ?? false" />
</template>

<style scoped>
pre code {
  display: block;
  padding: 0;
  border: 0;
  font-family: var(--cb-font-mono);
  font-size: var(--cb-font-size-15);
  line-height: var(--cb-leading-relaxed);
  color: var(--cb-accent);
  background: none;
}

.tests {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-4);
}

.tests i {
  width: var(--cb-space-12);
  height: var(--cb-space-12);
  border: var(--cb-border-width-2) solid var(--cb-art);
  background: var(--cb-art);
}

.tests .failed {
  border-color: var(--cb-danger);
  background: none;
}
</style>
