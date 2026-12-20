<script setup lang="ts">
import { Content } from 'vitepress'
import '../styles/market-fonts.css'
import '../styles/market.css'
</script>

<!-- marketplace.html: its words and rows are in home/marketplace.md; MarketplaceBrowser.vue sorts and filters them. -->
<template>
  <div class="cb-market">
    <div class="ambient"></div>

    <div class="container">
      <Content />
    </div>
  </div>
</template>
