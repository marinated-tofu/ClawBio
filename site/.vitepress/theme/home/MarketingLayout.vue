<script setup lang="ts">
import { Content } from 'vitepress'
import SiteFooter from './components/SiteFooter.vue'
import SiteNav from './components/SiteNav.vue'
import { rootUrl } from './url.ts'
import './styles/base.css'
import './styles/shared.css'
import './styles/landing.css'
import './styles/docs-home.css'

/** The landing page's URL, for the top bar's logo and its "Why ClawBio" and "Community" links. */
const home = rootUrl('/')
</script>

<!-- A clawbio.ai page inside the docs (ThemeLayout.vue): the landing page's top bar and footer around
     the page's own content, in the landing page's stylesheet (.cb-landing). -->
<template>
  <div class="marketing-layout cb-landing cb-docs-home">
    <a class="skip-link" href="#content">Skip to content</a>
    <SiteNav :home="home" />
    <main id="content">
      <Content />
    </main>
    <SiteFooter />
  </div>
</template>
