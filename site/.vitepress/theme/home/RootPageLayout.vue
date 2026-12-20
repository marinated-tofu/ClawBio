<script setup lang="ts">
import HomeLayout from './HomeLayout.vue'

/**
 * `layout: root-page` (config.ts gives it to every root page of clawbio.ai, home/*.md): the page's
 * component as the page's <main>, between the site's one top bar and footer, with no sidebar.
 * A custom layout, as vite.dev's home is one.
 */
</script>

<template>
  <main class="cb-root-main">
    <HomeLayout />
  </main>
</template>
