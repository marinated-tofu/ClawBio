<script setup lang="ts">
// One slide of a SlideDeck, shown when it is the deck's current slide (`n`, from 0). `kind` picks
// the deck's two set slides: `title` (the ClawBio Workshop badge, the title in the default slot, the
// subtitle and the byline) and `part` ("Part N" over the part's title, one heading; what follows the title goes
// in the `after` slot). Left out, the slide holds its default slot.
import { inject, ref } from 'vue'
import { withBase } from '../with-base.ts'
import { CURRENT_SLIDE } from './slide-deck.ts'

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
const current = inject(CURRENT_SLIDE, ref(0))
const KIND_CLASS = { '': '', title: 'title-slide center', part: 'section-slide center' } as const
</script>

<template>
  <!-- A slide taller than the screen takes the focus, to scroll with the keys, so it has a role and a name. -->
  <section
    class="slide"
    :aria-label="`Slide ${n + 1}`"
    data-scroller=""
    :class="[{ active: current === n }, KIND_CLASS[kind]]"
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
