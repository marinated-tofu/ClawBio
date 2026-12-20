<script setup lang="ts">
import { Content } from 'vitepress'
import { url } from '../url.ts'
import '../styles/definitions.css'
</script>

<template>
  <div class="cb-definitions">
    <nav>
      <a class="nav-logo" :href="url('/')"><span>🦖</span> ClawBio</a>
      <ul class="nav-links">
        <li><a :href="url('/')">Home</a></li>
        <li><a :href="url('/definitions/')" class="u-c-accent-fw-600">Definitions</a></li>
        <li><a :href="url('/benchmarks.html')">Benchmarks</a></li>
        <li><a href="https://github.com/ClawBio/ClawBio">GitHub</a></li>
      </ul>
    </nav>

    <Content />
  </div>
</template>
