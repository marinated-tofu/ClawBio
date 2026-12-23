<script setup lang="ts">
// One design token as it looks, read from tokens.css: a colour (press it to copy its hex value), a
// spacing (a bar of that length) or a corner. A name tokens.css does not have fails the build, so the
// design system pages cannot fall behind the site.
import { computed } from 'vue'
import { data } from '../../data/design-tokens.data.ts'
import { useCopy } from './use-copy.ts'

const {
  name,
  scheme = 'light',
  label,
} = defineProps<{
  /** The token without its --cb- prefix. */
  name: string
  /** Which mode's value to show. */
  scheme?: 'light' | 'dark'
  /** Shows the token's name too. */
  label?: boolean
}>()

const WORDS = { copy: 'Copy', copied: 'Copied' }
const ROOT_PX = 16
const CORNER = { width: 64, height: 32 }

const value = computed(() => {
  const found = data[scheme][name]
  if (found === undefined) {
    throw new Error(`tokens.css has no --cb-${name}`)
  }
  return found
})
const kind = computed(() => /^(?:space|radius)/u.exec(name)?.[0] ?? 'colour')
const px = computed(() => Number(value.value.replace(/rem|px/u, '')) * (value.value.endsWith('rem') ? ROOT_PX : 1))
const { copied, copy } = useCopy(1400)
</script>

<template>
  <span v-if="kind === 'colour'" class="token">
    <button type="button" @click="copy(value)">
      <span class="visually-hidden">{{ WORDS.copy }}</span>
      <svg viewBox="0 0 20 20" aria-hidden="true"><rect width="20" height="20" :fill="value" /></svg>
      <span v-if="label">{{ name.replace('palette-', '') }}</span>
      <code>{{ value }}</code>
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
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component */
.token {
  position: relative;
  display: inline-block;
}

.token:not(:last-child) {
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

.vp-doc .token code {
  padding: 0;
  border: 0;
  font-size: inherit;
  color: inherit;
  background: none;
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
