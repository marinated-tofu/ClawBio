<script setup lang="ts" generic="T">
// A table head whose column headers sort the table: one click ascending, the next descending.
import { nextSort } from '../marketplace.ts'
import type { Column, Sort } from '../marketplace.ts'

const { columns } = defineProps<{ columns: readonly Column<T>[] }>()
const sort = defineModel<Sort | null>({ required: true })

const ariaSort = (column: number): 'ascending' | 'descending' | undefined => {
  if (sort.value?.column !== column) {
    return undefined
  }
  return sort.value.ascending ? 'ascending' : 'descending'
}
const headerClass = (column: number, align?: string): (string | undefined)[] => [
  sort.value?.column === column ? 'sorted' : undefined,
  sort.value?.column === column && !sort.value.ascending ? 'desc' : undefined,
  align === 'right' ? 'u-ta-right' : undefined,
  align === 'center' ? 'u-ta-center' : undefined,
]
</script>

<template>
  <thead>
    <tr>
      <th
        v-for="(column, i) in columns"
        :key="column.label"
        scope="col"
        :class="headerClass(i, column.align)"
        :aria-sort="ariaSort(i)"
      >
        <button type="button" class="sort" @click="sort = nextSort(sort, i)">
          {{ column.label }} <span class="sort-arrow" aria-hidden="true">&#9650;</span>
        </button>
      </th>
    </tr>
  </thead>
</template>
