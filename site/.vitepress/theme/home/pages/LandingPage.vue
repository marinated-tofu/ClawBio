<script setup lang="ts">
import { Content } from 'vitepress'
import SiteFooter from '../components/SiteFooter.vue'
import SiteNav from '../components/SiteNav.vue'
import '../styles/landing.css'
import '../styles/landing-page.css'
</script>

<!-- The landing page: the top bar and footer around home/index.md, whose live numbers come from facts.ts. -->
<template>
  <div class="cb-landing">
    <SiteNav />

    <Content />

    <SiteFooter />
  </div>
</template>
