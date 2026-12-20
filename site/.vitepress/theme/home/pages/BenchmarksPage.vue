<script setup lang="ts">
import { Content } from 'vitepress'
import { url } from '../url.ts'
import '../styles/bench.css'
</script>

<template>
  <div class="cb-bench">
    <nav>
      <a class="nav-logo" :href="url('/')"><span>🦖</span> ClawBio</a>
      <ul class="nav-links">
        <li><a :href="url('/#skills')">Skills</a></li>
        <li><a :href="url('/benchmarks.html')" class="u-c-accent-fw-600">Benchmarks</a></li>
        <li><a :href="url('/#marketplace')" class="u-c-accent-fw-600">Marketplace</a></li>
        <li><a :href="url('/docs/')" class="u-c-accent2-fw-600">Docs</a></li>
        <li><a href="https://github.com/ClawBio/ClawBio" target="_blank">GitHub</a></li>
      </ul>
    </nav>

    <Content />
  </div>
</template>
