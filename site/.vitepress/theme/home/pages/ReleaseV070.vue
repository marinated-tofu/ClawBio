<script setup lang="ts">
import { Content } from 'vitepress'
import { url } from '../url.ts'
import '../styles/release.css'
</script>

<template>
  <div class="cb-release">
    <nav>
      <a class="nav-logo" href="https://clawbio.ai"
        ><img :src="url('/img/clawbio-logo.jpeg')" alt="ClawBio" />ClawBio</a
      >
      <div class="nav-links">
        <a href="https://clawbio.ai/#skills">Skills</a>
        <a href="https://docs.clawbio.ai">Docs</a>
        <a href="https://github.com/ClawBio/ClawBio">GitHub</a>
        <a href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0">Release notes</a>
      </div>
    </nav>

    <Content />
  </div>
</template>
