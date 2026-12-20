<script setup lang="ts">
import DefaultTheme from 'vitepress/theme-without-fonts'
// The theme's 404 page (not among the theme's exports; ./dist/* is in VitePress' package exports).
import NotFound from 'vitepress/dist/client/theme-default/NotFound.vue'

/**
 * The site's one layout, as the VoidZero sites (vite.dev, vitest.dev) do it: VitePress' own layout,
 * with its one top bar (search, theme switch, GitHub) and footer, on every page. VitePress picks the
 * page's layout from its `layout:` frontmatter: the docs pages keep the sidebar and outline
 * (`doc`); the docs home (`home`) and the root pages of clawbio.ai (`root-page`) are custom layouts
 * registered in theme/index.ts. The 404 page gets a <main> landmark.
 */
</script>

<template>
  <DefaultTheme.Layout>
    <template #not-found>
      <main class="cb-not-found">
        <NotFound />
      </main>
    </template>
  </DefaultTheme.Layout>
</template>
