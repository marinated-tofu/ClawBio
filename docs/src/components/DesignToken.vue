<script setup lang="ts">
import { computed } from 'vue'
import { useCopy } from './use-copy.ts'

const { name, value, label } = defineProps<{
  /** The token without its --cb- prefix. */
  name: string
  /** Its value. */
  value: string
  /** Shows the token's name too. */
  label?: boolean
}>()
const WORDS = { copy: 'Copy', copied: 'Copied' }
const ROOT_PX = 16
const CORNER = { width: 64, height: 32 }
const kind = computed(() => /^(?:space|radius)/u.exec(name)?.[0] ?? 'colour')
const px = computed(() => Number(value.replace(/rem|px/u, '')) * (value.endsWith('rem') ? ROOT_PX : 1))
const { copied, copy } = useCopy(1400)
</script>

<template>
  <span v-if="kind === 'colour'" class="token">
    <button type="button" @click="copy(value)">
      <span class="visually-hidden">{{ WORDS.copy }}</span>
      <svg viewBox="0 0 20 20" aria-hidden="true"><rect width="20" height="20" :fill="value" /></svg>
      <span v-if="label">{{ name.replace('palette-', '') }}</span>
      <span class="value">{{ value }}</span>
    </button>
    <span class="said" :class="[{ on: copied }]" role="status">{{ copied ? WORDS.copied : '' }}</span>
  </span>
  <svg v-else-if="kind === 'space'" class="drawn" :width="px" height="12" aria-hidden="true">
    <rect :width="px" height="12" />
  </svg>
  <svg v-else class="drawn" v-bind="CORNER" aria-hidden="true">
    <rect v-bind="CORNER" :rx="Math.min(px, CORNER.height / 2)" />
  </svg>
</template>

<style scoped>
.token {
  position: relative;
  display: inline-block;
}

.token:not(:last-child),
astro-island:not(:last-child) > .token {
  margin-inline-end: var(--cb-space-12);
}

.token button {
  display: inline-flex;
  gap: var(--cb-space-8);
  align-items: center;
  min-height: var(--cb-space-32);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-body);
}

.token button:hover {
  color: var(--cb-text);
}

.token svg {
  width: var(--cb-space-20);
  height: var(--cb-space-20);
  outline: var(--cb-border-width) solid var(--cb-border-strong);
}

.value {
  font-family: var(--cb-font-mono);
}

.said {
  position: absolute;
  inset-block-end: 100%;
  inset-inline-start: 0;
}

.said.on {
  padding: 0 var(--cb-space-8);
  font-size: var(--cb-font-size-12);
  color: var(--cb-on-action);
  background: var(--cb-action);
}

.drawn {
  fill: var(--cb-accent);
}
</style>
