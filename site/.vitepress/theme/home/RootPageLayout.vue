<script setup lang="ts">
import { useData } from 'vitepress'
import HomeLayout from './HomeLayout.vue'

const { title } = useData()

/**
 * `layout: root-page` (config.ts gives it to every root page of clawbio.ai, home/*.md): the page's
 * component (which holds the page's <main>) between the site's one top bar and footer, with no
 * sidebar. A custom layout, as vite.dev's home is one. The wrapper is a named <section>, so the
 * page's own <header> and <footer> are scoped to it rather than becoming a second banner and
 * contentinfo beside VitePress' top bar and footer, and a deck's controls sit in a landmark.
 */
</script>

<template>
  <section class="cb-root-main" :aria-label="title">
    <HomeLayout />
  </section>
</template>
