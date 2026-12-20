<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import { useData } from 'vitepress'
import DefaultTheme from 'vitepress/theme-without-fonts'

/**
 * The site's one layout, as the VoidZero sites (vite.dev, vitest.dev) do it: VitePress' own layout,
 * with its one top bar (search, theme switch, GitHub), on every page. The docs pages keep the
 * sidebar and outline; a root page of clawbio.ai (home/*.md, `page:` frontmatter; config.ts gives it
 * `layout: page` and no sidebar) renders its page component inside that layout. The component
 * loads, with its stylesheets, only on such a page.
 */
const HomeLayout = defineAsyncComponent(() => import('./HomeLayout.vue'))
const DocsHome = defineAsyncComponent(() => import('./DocsHome.vue'))

const { frontmatter } = useData()
const isRootPage = computed(() => typeof frontmatter.value['page'] === 'string')
const isDocsHome = computed(() => !isRootPage.value && frontmatter.value['layout'] === 'home')
</script>

<template>
  <DefaultTheme.Layout>
    <template v-if="isRootPage" #page-top>
      <HomeLayout />
    </template>
    <template v-if="isDocsHome" #home-hero-before>
      <DocsHome />
    </template>
  </DefaultTheme.Layout>
</template>
