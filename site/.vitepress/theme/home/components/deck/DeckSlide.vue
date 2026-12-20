<script setup lang="ts">
// One slide of a SlideDeck, shown when it is the deck's current slide (`n`, from 0).
import { inject, ref } from 'vue'
import { CURRENT_SLIDE } from '../../slide-deck.ts'

const { n } = defineProps<{ n: number }>()
defineSlots<{ default: () => unknown }>()
const current = inject(CURRENT_SLIDE, ref(0))
</script>

<template>
  <div class="slide" :class="{ active: current === n }">
    <div class="slide-inner">
      <slot />
    </div>
  </div>
</template>
