<script setup lang="ts">
// Cards with a pixel drawing, a title, a line of text and any number of links, in one of four
// layouts: `poster` (the drawing on a coloured ground above the words), `row` (beside them),
// `portrait` (above them, for people) and `mosaic` (tiles of three sizes and grounds). All words come from the page's Markdown.
import CardArt from './CardArt.vue'
import type { Card } from './community/cards.ts'
import { linkTo, newTab } from './links.ts'

const { cards, layout } = defineProps<{
  /** The cards, in order. */
  cards: readonly Card[]
  /** How they are laid out (above). */
  layout: 'mosaic' | 'poster' | 'row' | 'portrait'
}>()
</script>

<template>
  <div class="cards" :class="layout">
    <article v-for="(c, i) in cards" :key="c.title" class="card" :class="[`shade-${i % 4}`, c.size, { open: c.open }]">
      <div class="art">
        <CardArt :card="c" />
      </div>
      <div class="words">
        <h3>
          <a v-if="c.link" v-bind="linkTo(c.link)"
            >{{ c.title }}<span class="visually-hidden">{{ newTab(c.link) }}</span></a
          >
          <template v-else>{{ c.title }}</template>
        </h3>
        <p v-if="c.text">{{ c.text }}</p>
        <p v-if="c.note" class="note">{{ c.note }}</p>
        <p v-if="c.links?.length" class="links">
          <a v-for="l in c.links" :key="l.href" v-bind="linkTo(l.href)" :class="{ main: l.main, 'no-icon': l.main }"
            >{{ l.text }}<span class="visually-hidden">: {{ c.title }}{{ newTab(l.href) }}</span></a
          >
        </p>
      </div>
    </article>
  </div>
</template>

<style scoped src="./community/cards.css"></style>
