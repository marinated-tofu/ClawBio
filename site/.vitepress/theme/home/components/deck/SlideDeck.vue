<script setup lang="ts">
// A workshop slide deck: progress bar, slide counter, the slides (default slot, DeckSlide each)
// and the Prev and Next buttons.
import { provide } from 'vue'
import { CURRENT_SLIDE, useSlideDeck } from '../../slide-deck.ts'
import '../../styles/deck.css'

const { total } = defineProps<{ total: number }>()
defineSlots<{ default: () => unknown }>()
const deck = useSlideDeck(total)
provide(CURRENT_SLIDE, deck.current)
</script>

<template>
  <div class="cb-deck">
    <svg class="progress" aria-hidden="true"><rect :width="`${deck.progress.value}%`" height="100%" /></svg>
    <div class="counter">{{ deck.counter.value }}</div>

    <main class="deck">
      <slot />
    </main>

    <div class="controls">
      <button type="button" :disabled="deck.current.value === 0" @click="deck.go(-1)">&larr; Prev</button>
      <button type="button" :disabled="deck.current.value === deck.total - 1" @click="deck.go(1)">Next &rarr;</button>
    </div>
  </div>
</template>
