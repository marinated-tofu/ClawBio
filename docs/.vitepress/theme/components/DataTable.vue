<script setup lang="ts">
// DataList's table: a row for each item, a column for each of the view's, and a button in every
// heading that asks the list to sort by it.
import DataCell from './DataCell.vue'
import type { ListColumn, ListItem, ListSort } from './data-list.ts'

const { items, columns, caption, sort } = defineProps<{
  /** The rows. */
  items: ListItem[]
  /** What each row shows. */
  columns: ListColumn[]
  /** The accessible name of the table. */
  caption: string
  /** The column it is sorted by. */
  sort: ListSort
}>()
defineEmits<{ sort: [column: ListColumn] }>()

type Direction = 'ascending' | 'descending'
const directionOf = (key: string): Direction | undefined => {
  const direction = sort.ascending ? 'ascending' : 'descending'
  return sort.key === key ? direction : undefined
}
</script>

<template>
  <table>
    <caption class="sr-only">
      {{
        caption
      }}
    </caption>
    <thead>
      <tr>
        <th v-for="c in columns" :key="c.key" scope="col" :aria-sort="directionOf(c.key)">
          <button type="button" class="sort" @click="$emit('sort', c)">{{ c.label }}</button>
        </th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="i in items" :id="i.id" :key="i.id">
        <DataCell v-for="c in columns" :key="c.key" :item="i" :column="c" />
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.sort {
  padding: 0;
  border: 0;
  font: inherit;
  text-align: inherit;
  color: inherit;
  background: none;
  cursor: pointer;
}

[aria-sort='ascending'] .sort::after {
  content: ' ▲';
}

[aria-sort='descending'] .sort::after {
  content: ' ▼';
}
</style>
