<script setup lang="ts">
// A slide that opens a part of the deck: "Part N" over the part's title (default slot); what
// follows the title goes in the `after` slot. `at` is the slide's index and the part's number.
import DeckSlide from './DeckSlide.vue'

const { at } = defineProps<{ at: { slide: number; part: number } }>()
defineSlots<{ default: () => unknown; after?: () => unknown }>()
</script>

<template>
  <DeckSlide :n="at.slide" class="section-slide center">
    <p class="big u-c-accent2">Part {{ at.part }}</p>
    <h1><slot /></h1>
    <slot name="after" />
  </DeckSlide>
</template>
