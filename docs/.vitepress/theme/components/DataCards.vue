<script setup lang="ts">
// DataList's cards: an item's name, badge, description and tags, and the link to its page.
import TagList from './TagList.vue'
import { QuotedText } from './quotes.ts'
import { fill, link } from './data-list.ts'
import type { ListItem, ListLabels } from './data-list.ts'

const { items, labels } = defineProps<{
  /** The cards. */
  items: ListItem[]
  /** The list's words, from the page. */
  labels: ListLabels
}>()
/** The card under the pointer or holding the focus, by id; '' for none. */
const reading = defineModel<string>('reading', { required: true })

/** Whether an item has a first line to show: its version, or its badge. */
const hasFacts = (item: ListItem): boolean => item.badge !== undefined || (item.meta ?? []).length > 0
</script>

<template>
  <ul class="cards" :aria-label="labels.list">
    <li
      v-for="i in items"
      :id="i.id"
      :key="i.id"
      class="card"
      @pointerenter="reading = i.id"
      @pointerleave="reading = ''"
      @focusin="reading = i.id"
      @focusout="reading = ''"
    >
      <div class="about">
        <h2 class="name">{{ i.title }}</h2>
        <span v-if="hasFacts(i)" class="meta">
          {{ i.meta?.[0]
          }}<span v-if="i.badge" class="VPBadge" :class="i.badge.type" dir="auto">{{ i.badge.text }}</span>
        </span>
        <span v-for="m in i.meta?.slice(1)" :key="m" class="meta">{{ m }}</span>
        <span v-if="i.description" class="description"><QuotedText :text="i.description" /></span>
        <span v-if="i.tags?.length" class="chips">
          <span class="sr-only">{{ labels.tags }} </span>
          <TagList :tags="i.tags" />
        </span>
      </div>
      <p v-if="i.link && labels.read" class="detail">
        <a :href="link(i.link)">{{ fill(labels.read, { name: i.title }) }}</a>
      </p>
    </li>
  </ul>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component */
.cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--cb-space-20);
  align-items: stretch;
  margin: 0;
  padding: 0;
  list-style: none;
}

.card {
  /* Off-screen cards skip layout and paint; the intrinsic size keeps the scrollbar steady. */
  content-visibility: auto;
  contain-intrinsic-size: auto var(--cb-card-estimate);
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin: 0;
  padding: var(--cb-space-24);
  border: var(--cb-border-width) solid var(--cb-border);
  border-radius: var(--cb-radius-lg);
  background: var(--cb-bg-2);
  scroll-margin-top: calc(var(--cb-nav-height) + var(--cb-space-20));
}

.about {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--cb-space-12);
}

.vp-doc .name {
  margin: 0;
  padding: 0;
  border: 0;
  font-size: var(--cb-font-size-18);
  font-weight: var(--cb-weight-title);
  line-height: var(--cb-leading-title);
  letter-spacing: normal;
  overflow-wrap: anywhere;
}

.meta {
  font-size: var(--cb-font-size-12);
  color: var(--cb-text-muted);
}

.description,
.detail {
  font-size: var(--cb-font-size-14);
  line-height: var(--cb-leading-normal);
  color: var(--cb-text);
}

.vp-doc .detail {
  margin: auto 0 0;
  padding-top: var(--cb-space-20);
}

.detail a {
  display: inline-block;
  min-height: var(--cb-target-min);
}

@media (width <= 1100px) {
  .cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (width <= 680px) {
  .cards {
    grid-template-columns: minmax(0, 1fr);
  }

  .card {
    padding: var(--cb-space-20);
  }
}
</style>
