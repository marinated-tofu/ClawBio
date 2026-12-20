<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import type { Component } from 'vue'
import { useData } from 'vitepress'
import NotFoundPage from './pages/NotFoundPage.vue'
import './styles/base.css'
import './styles/shared.css'
import './root-page.css'

/** Page components by the `page:` key of each home/*.md frontmatter; each loads only on its page. */
const pages: Record<string, Component> = {
  landing: defineAsyncComponent(() => import('./pages/LandingPage.vue')),
  skills: defineAsyncComponent(() => import('./pages/SkillsPage.vue')),
  benchmarks: defineAsyncComponent(() => import('./pages/BenchmarksPage.vue')),
  marketplace: defineAsyncComponent(() => import('./pages/MarketplacePage.vue')),
  'workshop-30x-wgs': defineAsyncComponent(() => import('./pages/Workshop30xWgs.vue')),
  'workshop-variant-interpretation': defineAsyncComponent(() => import('./pages/WorkshopVariant.vue')),
  'workshop-slides': defineAsyncComponent(() => import('./pages/DeckVariant.vue')),
  'workshop-gwas-slides': defineAsyncComponent(() => import('./pages/DeckGwas.vue')),
  definitions: defineAsyncComponent(() => import('./pages/DefinitionsPage.vue')),
  'release-v0.7.0': defineAsyncComponent(() => import('./pages/ReleaseV070.vue')),
}

const { frontmatter } = useData()
const current = computed(() => pages[String(frontmatter.value['page'])] ?? NotFoundPage)
</script>

<!-- A root page inside the site's one layout (ThemeLayout.vue). The shared top bar and footer
     replace each page's own: the page's top-level <nav> and <footer> are hidden (root-page.css). -->
<template>
  <div class="vp-raw cb-root">
    <component :is="current" />
  </div>
</template>
