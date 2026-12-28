<script setup lang="ts">
import { computed } from 'vue'

interface TypeStyle {
  face: 'heading' | 'body'
  size: number
  weight: number
  tracking: number
}
const { text, type } = defineProps<{
  /** The line to draw. */
  text: string
  /** Its style. */
  type: TypeStyle
}>()
const LETTER = 0.62
const LINE = 1.3
const width = computed(() => Math.ceil(text.length * type.size * (LETTER + type.tracking)))
const height = computed(() => Math.ceil(type.size * LINE))
</script>

<template>
  <svg :width="width" :height="height" :viewBox="`0 0 ${width} ${height}`" :class="type.face">
    <text :y="type.size" :font-size="type.size" :font-weight="type.weight" :letter-spacing="type.tracking * type.size">
      {{ text }}
    </text>
  </svg>
</template>

<style scoped>
svg {
  max-width: 100%;
  height: auto;
  font-family: var(--cb-font);
  fill: var(--cb-text);
}

.heading {
  font-family: var(--cb-font-heading);
}
</style>
