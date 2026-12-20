<script setup lang="ts">
const { status } = defineProps<{ status: string }>()
</script>

<template>
  <span :class="['status-badge', status]">
    <span class="sr-only">Status: </span>{{ status === 'mvp' ? 'MVP' : 'Planned' }}
  </span>
</template>
