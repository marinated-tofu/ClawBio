<script setup lang="ts">
import type { Contributor } from '../../data/contributors.data.ts'

const { contributors } = defineProps<{ contributors: Contributor[] }>()
</script>

<template>
  <ul class="contributor-grid">
    <li v-for="c in contributors" :key="c.login">
      <a :href="c.html_url" class="contributor" target="_blank" rel="noopener">
        <img :src="`${c.avatar_url}?s=96`" :alt="c.login" width="48" height="48" loading="lazy" decoding="async" />
        <span class="contributor-login">{{ c.login }}</span>
        <span class="contributor-count">{{ c.contributions }} {{ c.contributions === 1 ? 'commit' : 'commits' }}</span>
      </a>
    </li>
  </ul>
</template>

<style scoped>
.contributor-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr));
  gap: var(--cb-space-12);
  margin: var(--cb-space-24) 0;
  padding: 0;
  list-style: none;
}

.contributor-grid li {
  margin: 0;
}

.contributor {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--cb-space-4);
  height: 100%;
  padding: var(--cb-space-12) var(--cb-space-8);
  border: 1px solid var(--cb-border);
  border-radius: var(--cb-radius-lg);
  text-align: center;
  text-decoration: none;
  background: var(--cb-bg-2);
}

.contributor:hover {
  border-color: var(--cb-accent-line);
}

.contributor img {
  border-radius: var(--cb-radius-full);
  background: var(--cb-bg-3);
}

.contributor-login {
  max-width: 100%;
  overflow-wrap: anywhere;
  font-weight: var(--cb-weight-semibold);
  color: var(--cb-link);
}

.contributor-count {
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}
</style>
