<script setup lang="ts">
// A row of headline numbers, each over its label.
const { stats } = defineProps<{ stats: [string, string][] }>()
</script>

<template>
  <div class="stats-row">
    <div v-for="[num, label] in stats" :key="label" class="stat-box">
      <span class="num">{{ num }}</span><span class="label">{{ label }}</span>
    </div>
  </div>
</template>
