<script setup lang="ts">
import TagList from './TagList.vue'
import { withBase } from './links.ts'
import type { ListColumn, ListItem } from './data-list.ts'

const { item, column } = defineProps<{
  /** The row's item. */
  item: ListItem
  /** The part of it that this cell shows. */
  column: ListColumn
}>()
</script>

<template>
  <th v-if="column.key === 'title'" scope="row">
    <a v-if="item.link" :href="withBase(item.link)">{{ item.title }}</a>
    <template v-else>{{ item.title }}</template>
  </th>
  <td v-else-if="column.key === 'badge'">
    <span v-if="item.badge" class="VPBadge" :class="item.badge.type" dir="auto">{{ item.badge.text }}</span>
  </td>
  <td v-else-if="column.key === 'tags'"><TagList :tags="item.tags" /></td>
  <td v-else :class="{ num: column.numeric }">{{ item.cells?.[column.key] }}</td>
</template>

<style scoped>
.num {
  white-space: nowrap;
}
</style>
