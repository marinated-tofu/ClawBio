<script setup lang="ts">
// A workshop guide's top: its section nav, hero (title in the default slot) and contents.
import type { GuideIntro } from '../../guide.ts'
import { url } from '../../url.ts'

const { intro } = defineProps<{ intro: GuideIntro }>()
defineSlots<{ default: () => unknown }>()
</script>

<template>
  <nav>
    <a :href="url('/')" class="nav-logo">ClawBio</a>
    <ul class="nav-links">
      <li v-for="[id, label] in intro.nav" :key="id">
        <a :href="`#${id}`">{{ label }}</a>
      </li>
    </ul>
  </nav>

  <div class="hero">
    <div class="hero-badge">{{ intro.badge }}</div>
    <h1><slot /></h1>
    <p class="lead">{{ intro.lead }}</p>
    <p class="hero-meta">{{ intro.meta }}</p>
    <div class="hero-ctas">
      <a :href="intro.colab" class="btn btn-primary" target="_blank">Open in Google Colab</a>
      <a href="https://github.com/ClawBio/ClawBio" class="btn btn-secondary" target="_blank">GitHub Repository</a>
    </div>
  </div>

  <section>
    <div class="section-inner">
      <div class="toc">
        <h2>Contents</h2>
        <ol>
          <li v-for="[id, label] in intro.toc" :key="id">
            <a :href="`#${id}`">{{ label }}</a>
          </li>
        </ol>
      </div>
    </div>
  </section>
</template>
