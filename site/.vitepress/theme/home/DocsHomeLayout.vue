<script setup lang="ts">
import { Content } from 'vitepress'
import './styles/shared.css'
import './styles/landing.css'
import './styles/docs-home.css'

/**
 * `layout: home` (the docs home, as vite.dev's home is a Markdown page with `layout: home`): the
 * page's Markdown as the page's <main>, made of the landing page's parts (.hero, .btn, section
 * cards; .cb-landing from config.ts' pageClass) rather than VitePress' hero and features.
 */
</script>

<template>
  <main class="cb-landing cb-docs-home-main">
    <Content />
  </main>
</template>
