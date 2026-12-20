<script setup lang="ts">
import { Content } from 'vitepress'
import '../styles/landing.css'
import '../styles/landing-page.css'
</script>

<!-- The landing page: home/index.md (its live numbers come from facts.ts), under the site's one top bar and above its footer. -->
<template>
  <div class="cb-landing">
    <Content />
  </div>
</template>
