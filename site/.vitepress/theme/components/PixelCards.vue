<script setup lang="ts">
// Cards with a pixel drawing, a title, a line of text and any number of links, in one of three
// layouts: `poster` (the drawing on a coloured ground above the words), `row` (beside them) and
// `portrait` (above them, for people). All words come from the page's Markdown.
import PixelRex from './PixelRex.vue'
import type { Dino } from './community/dinos.ts'
import { linkTo } from './community/links.ts'
import type { Link } from './community/links.ts'
import { pixelPath } from './home/pixel-art.ts'
import type { PixelArt } from './home/pixel-art.ts'

export interface Card {
  title: string
  text: string
  /** A small line of its own: when, where, by whom. */
  note?: string
  /** A nine by nine drawing; without one, a rex or another dino. */
  art?: PixelArt
  dino?: Dino | undefined
  crown?: boolean
  /** Where the title links to. */
  link?: string
  links?: readonly Link[]
  /** A place still open: drawn as an outline. */
  open?: boolean
}

const { cards, layout } = defineProps<{ cards: readonly Card[]; layout: 'poster' | 'row' | 'portrait' }>()
</script>

<template>
  <div :class="['cards', layout]">
    <article v-for="(c, i) in cards" :key="c.title" :class="['card', `shade-${i % 4}`, { open: c.open }]">
      <div class="art">
        <svg v-if="c.art" viewBox="0 0 9 9" shape-rendering="crispEdges" aria-hidden="true">
          <path :d="pixelPath(c.art)" />
        </svg>
        <PixelRex v-else :dino="c.dino" :crown="c.crown ?? false" />
      </div>
      <div class="words">
        <h3>
          <a v-if="c.link" v-bind="linkTo(c.link)">{{ c.title }}</a>
          <template v-else>{{ c.title }}</template>
        </h3>
        <p>{{ c.text }}</p>
        <p v-if="c.note" class="note">{{ c.note }}</p>
        <p v-if="c.links?.length" class="links">
          <a v-for="l in c.links" :key="l.href" v-bind="linkTo(l.href)" :class="{ main: l.main, 'no-icon': l.main }">{{
            l.text
          }}</a>
        </p>
      </div>
    </article>
  </div>
</template>

<style scoped src="./community/cards.css"></style>
