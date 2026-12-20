<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import { useData } from 'vitepress'
import DefaultTheme from 'vitepress/theme-without-fonts'

/**
 * The docs' one layout, chosen by each page's `layout:` frontmatter, as the VoidZero sites
 * (vite.dev, vitest.dev) do it: the docs pages (no layout, `doc` or `page`) keep VitePress'
 * default layout with its top bar, sidebar and outline; any other layout (the docs home's `home`)
 * is a clawbio.ai page: the landing page's own top bar, the page and the landing page's footer,
 * with none of VitePress' chrome. It loads, with its stylesheets, only on such a page.
 */
const MarketingLayout = defineAsyncComponent(() => import('./MarketingLayout.vue'))

const { frontmatter } = useData()
const isDocs = computed(() => {
  const layout: unknown = frontmatter.value['layout']
  return layout === undefined || layout === 'doc' || layout === 'page'
})
</script>

<template>
  <div v-if="isDocs" class="docs-layout">
    <DefaultTheme.Layout />
  </div>
  <MarketingLayout v-else />
</template>
