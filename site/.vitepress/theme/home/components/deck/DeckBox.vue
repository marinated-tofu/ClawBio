<script setup lang="ts">
// A deck's layout wrapper in Markdown (the deck pages hold no raw HTML): renders `tag` (a div by
// default) around its slot, with the classes and attributes the page gives it. `src` (video,
// iframe) and `href` (a) are root-relative URLs under the site's base.
import { computed } from 'vue'
import { url } from '../../url.ts'

const { tag = 'div', src = '', href = '' } = defineProps<{ tag?: string; src?: string; href?: string }>()
defineSlots<{ default?: () => unknown }>()
function based(u: string): string | undefined {
  if (u === '') {
    return undefined
  }
  return u.startsWith('/') ? url(u) : u
}
const source = computed(() => based(src))
const link = computed(() => based(href))
</script>

<template>
  <component :is="tag" v-if="$slots.default" :src="source" :href="link"><slot /></component>
  <!-- An empty element (iframe, video) gets no slot: its content would be the iframe's fallback text. -->
  <component :is="tag" v-else :src="source" :href="link" />
</template>
