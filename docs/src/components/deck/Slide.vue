<script setup lang="ts">
import { withBase } from '../links.ts'

const {
  n,
  kind = '',
  subtitle = '',
  part = 0,
} = defineProps<{
  /** Its place in the deck, from 0. */
  n: number
  /** A set slide, or none. */
  kind?: '' | 'title' | 'part'
  /** The title slide's second line. */
  subtitle?: string
  /** The part slide's number. */
  part?: number
}>()
defineSlots<{ default: () => unknown; after?: () => unknown }>()
const KIND_CLASS = { '': '', title: 'title-slide center', part: 'section-slide center' } as const
</script>

<template>
  <section
    class="slide"
    :aria-label="`Slide ${n + 1}`"
    data-scroller=""
    :class="[{ active: n === 0 }, KIND_CLASS[kind]]"
  >
    <div class="slide-inner">
      <template v-if="kind === 'title'">
        <div class="title-badge">
          <img :src="withBase('/img/clawbio-logo.jpeg')" alt="ClawBio logo" width="22" height="22" />ClawBio Workshop
        </div>
        <h1>
          <slot /> <span class="big">{{ subtitle }}</span>
        </h1>
        <p>Dr Manuel Corpas &middot; University of Westminster &middot; 2026</p>
      </template>
      <template v-else-if="kind === 'part'">
        <h2>
          <span class="big u-c-accent2">Part {{ part }}</span> <slot />
        </h2>
        <slot name="after" />
      </template>
      <slot v-else />
    </div>
  </section>
</template>
