<script setup lang="ts">
// An item's tags as chips, in DataList's cards and in its table.
const { tags = [] } = defineProps<{
  /** The words, a chip each. */
  tags?: string[] | undefined
}>()
</script>

<template>
  <span v-for="t in tags" :key="t" class="chip">{{ t }}</span>
</template>

<style scoped>
.chip {
  display: inline-block;
  margin: var(--cb-space-2) var(--cb-space-4) var(--cb-space-2) 0;
  padding: var(--cb-space-2) var(--cb-space-8);
  border-radius: var(--cb-radius-sm);
  font-size: var(--cb-font-size-12);
  color: var(--cb-text-muted);
  background: var(--cb-bg-3);
}
</style>
