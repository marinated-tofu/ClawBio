<script setup lang="ts">
import DefaultTheme from 'vitepress/theme-without-fonts'
// The theme's 404 page (not among the theme's exports; ./dist/* is in VitePress' package exports).
import NotFound from 'vitepress/dist/client/theme-default/NotFound.vue'

/**
 * The site's one layout, as the VoidZero sites (vite.dev, vitest.dev) do it: VitePress' own layout,
 * with its one top bar (search, theme switch, GitHub) and footer, on every page. VitePress picks the
 * page's layout from its `layout:` frontmatter: `doc` (with the sidebar and outline), `home` (the
 * landing page) and `page` (the two workshop slide decks), all VitePress' own. The 404 page gets a
 * <main> landmark.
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
