<script setup lang="ts">
// A deck's first slide: the ClawBio Workshop badge, the title (default slot), its subtitle and byline.
import { url } from '../../url.ts'
import DeckSlide from './DeckSlide.vue'

const { subtitle } = defineProps<{ subtitle: string }>()
defineSlots<{ default: () => unknown }>()
</script>

<template>
  <DeckSlide :n="0" class="title-slide center">
    <div class="title-badge"><img :src="url('/img/clawbio-logo.jpeg')" alt="ClawBio logo" />ClawBio Workshop</div>
    <h1><slot /></h1>
    <p class="big">{{ subtitle }}</p>
    <p>Dr Manuel Corpas &middot; University of Westminster &middot; 2026</p>
  </DeckSlide>
</template>
