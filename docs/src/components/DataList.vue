<script setup lang="ts">
// The site's one searchable list: a search box, select filters, a live count and either cards (DataCards,
// the skill catalog) or a table with sortable columns (DataTable, the benchmark leaderboard). The items and every
// word (labels, column names) come from the page's Markdown; this file holds no prose.
import { computed, onMounted, ref, watch, watchEffect } from 'vue'
import DataCards from './DataCards.vue'
import DataTable from './DataTable.vue'
import { facetValues, filterOptions, listState, sortItems } from './data-list.ts'
import { fill } from './links.ts'
import type { ListColumn, ListItem, ListLabels, ListSort, ListView } from './data-list.ts'

const { items, labels, view } = defineProps<{
  /** Everything there is to find. */
  items: ListItem[]
  /** The list's words, from the page. */
  labels: ListLabels
  /** Its filters, and its columns when it is a table. */
  view: ListView
}>()
defineSlots<{ above?: () => unknown; empty: () => unknown }>()

const filters = computed(() => view.filters ?? [])
const columns = computed(() => view.columns ?? [])
const options = computed(() => filters.value.map((f) => filterOptions(f, items)))
// Lower-cased search text per item, built once per item list.
const haystack = computed(
  () =>
    new Map(
      items.map((i) => [
        i.id,
        [i.title, i.description, i.keywords, ...(i.tags ?? [])].filter(Boolean).join(' ').toLowerCase(),
      ]),
    ),
)

const query = ref('')
// Filter on a debounced copy so typing stays responsive across 100+ items.
const search = ref('')
let timer: ReturnType<typeof setTimeout> | undefined
watch(query, (q) => {
  clearTimeout(timer)
  timer = setTimeout(() => (search.value = q), 120)
})
/** Each filter's chosen value; a filter not in here is off ("all"). */
const chosen = ref<Record<string, string>>({})
const sort = ref<ListSort>({ key: '', ascending: true })

function sortBy(column: ListColumn): void {
  sort.value = { key: column.key, ascending: sort.value.key !== column.key || !sort.value.ascending }
}

const results = computed(() => {
  const q = search.value.trim().toLowerCase()
  const shown = items.filter(
    (i) =>
      filters.value.every((f) => {
        const v = chosen.value[f.key]
        return v === undefined || facetValues(i, f.key).includes(v)
      }) &&
      (q === '' || haystack.value.get(i.id)?.includes(q) === true),
  )
  const column = columns.value.find((c) => c.key === sort.value.key)
  return column ? sortItems(shown, column, sort.value.ascending) : shown
})

/** The card being read. */
const reading = ref('')
onMounted(() => {
  watchEffect(() => {
    listState.value = { shown: results.value.map((i) => i.id), reading: reading.value }
  })
})

function reset(): void {
  query.value = ''
  search.value = ''
  chosen.value = {}
  sort.value = { key: '', ascending: true }
}
</script>

<template>
  <div class="data-list">
    <div class="controls" role="search" :aria-label="labels.filter">
      <label class="search">
        {{ labels.search }}
        <input
          :id="`${view.id}-q`"
          v-model="query"
          type="search"
          :placeholder="labels.placeholder"
          autocomplete="off"
        />
      </label>
      <fieldset v-if="filters.length">
        <legend class="off-screen">{{ labels.filter }}</legend>
        <label v-for="(f, n) in filters" :key="f.key">
          {{ f.label }}
          <select :id="`${view.id}-${f.key}`" v-model="chosen[f.key]">
            <option :value="undefined">{{ f.all }}</option>
            <optgroup :label="f.label">
              <option v-for="o in options[n]" :key="o.value" :value="o.value">{{ o.label }}</option>
            </optgroup>
          </select>
        </label>
      </fieldset>
      <button type="button" class="reset" @click="reset">{{ labels.reset }}</button>
    </div>

    <div class="top">
      <p :id="`${view.id}-count`" class="count" role="status" aria-live="polite">
        {{ fill(labels.count, { shown: results.length, total: items.length }) }}
      </p>
      <slot name="above" />
    </div>

    <DataTable
      v-if="columns.length"
      :items="results"
      :columns="columns"
      :caption="labels.list"
      :sort="sort"
      @sort="sortBy"
    />
    <DataCards v-else v-model:reading="reading" :items="results" :labels="labels" />
    <div v-show="!results.length" :id="`${view.id}-empty`"><slot name="empty" /></div>
  </div>
</template>

<style scoped>
.controls {
  display: flex;
  flex-wrap: wrap;
  gap: var(--cb-space-16);
  align-items: end;
  margin: var(--cb-space-36) 0 var(--cb-space-20);
}

.search {
  flex: 1 1 var(--cb-field-min);
}

/* A group for screen readers; its menus stand in the row with the others. */
fieldset {
  display: contents;
}

label {
  display: block;
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

input,
select,
.reset {
  width: 100%;
  height: calc(var(--cb-control-height) + var(--cb-space-4));
  margin-top: var(--cb-space-4);
  padding: var(--cb-space-12);
  border: var(--cb-border-width) solid var(--cb-input-border);
  border-radius: var(--cb-radius-md);
  font: inherit;
  font-size: var(--cb-font-size-16);
  color: var(--cb-text);
  background: var(--cb-bg-2);
}

.reset {
  width: auto;
  padding: var(--cb-space-12) var(--cb-space-16);
  cursor: pointer;
}

.reset:hover {
  border-color: var(--cb-accent);
}

.top {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: var(--cb-space-8) var(--cb-space-12);
  align-items: center;
}

.count {
  min-height: var(--cb-chip-row-min);
  font-size: var(--cb-font-size-14);
  color: var(--cb-text-muted);
}
</style>
