<script setup lang="ts">
import { url } from '../url.ts'
import '../styles/landing.css'
</script>

<!-- 404.html of the root pages, in the landing page's style. -->
<template>
  <div class="cb-landing">
    <nav aria-label="Main">
      <a class="nav-logo" :href="url('/')"><span>🦖</span> ClawBio</a>
    </nav>
    <main class="hero">
      <div class="hero-badge">404</div>
      <h1>Page not <em>found</em></h1>
      <p>
        This address has no page on clawbio.ai. The skills, the benchmarks and the documentation are one click away.
      </p>
      <div class="hero-ctas">
        <a class="btn btn-primary" :href="url('/')">ClawBio home &rarr;</a>
        <a class="btn btn-secondary" :href="url('/docs/skills/')">Browse skills</a>
        <a class="btn btn-secondary" :href="url('/docs/')">Documentation</a>
      </div>
    </main>
  </div>
</template>
