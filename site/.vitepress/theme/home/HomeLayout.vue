<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import type { Component } from 'vue'
import { useData } from 'vitepress'
import NotFoundPage from './pages/NotFoundPage.vue'

/** Page components by the `page:` key of each home/*.md frontmatter; each loads only on its page. */
const pages: Record<string, Component> = {
  landing: defineAsyncComponent(() => import('./pages/LandingPage.vue')),
  benchmarks: defineAsyncComponent(() => import('./pages/BenchmarksPage.vue')),
  marketplace: defineAsyncComponent(() => import('./pages/MarketplacePage.vue')),
  'workshop-slides': defineAsyncComponent(() => import('./pages/DeckPage.vue')),
  'workshop-gwas-slides': defineAsyncComponent(() => import('./pages/DeckPage.vue')),
  definitions: defineAsyncComponent(() => import('./pages/DefinitionsPage.vue')),
  'release-v0.7.0': defineAsyncComponent(() => import('./pages/ReleaseV070.vue')),
}

/**
 * Where each root page's "Skip to content" link goes: past the site navigation to the page's first
 * content (WCAG 2.4.1). Decks and the marketplace have no navigation.
 */
const skipTargets: Record<string, string> = {
  landing: 'content',
  benchmarks: 'content',
  definitions: 'content',
  'release-v0.7.0': 'content',
}

const { frontmatter, page } = useData()
const skipTo = computed(() => (page.value.isNotFound ? undefined : skipTargets[String(frontmatter.value['page'])]))
const current = computed(() =>
  page.value.isNotFound ? NotFoundPage : (pages[String(frontmatter.value['page'])] ?? NotFoundPage),
)
</script>

<!-- vp-raw: links on these pages are ordinary page loads, not VitePress' client-side router
     (the docs at docs/ are a separate site, and every root page stands alone, as before). -->
<template>
  <div class="vp-raw">
    <a v-if="skipTo" class="skip-link" :href="`#${skipTo}`">Skip to content</a>
    <component :is="current" />
  </div>
</template>
