<script setup lang="ts">
import { rootUrl } from '../url.ts'
</script>

<!-- clawbio.ai's footer, shared by the landing page and the docs home. -->
<template>
  <footer class="vp-raw">
    <div class="footer-links">
      <a href="https://github.com/ClawBio/ClawBio" target="_blank">GitHub</a>
      <a href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer">📅 Events Calendar</a>
      <a href="https://clawbio.ai/join/slack/" target="_blank">Slack</a>
      <a :href="rootUrl('/docs/')">Docs</a>
      <a :href="rootUrl('/docs/research/')">Research</a>
      <a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" target="_blank">Contributing</a>
      <a href="https://github.com/ClawBio/ClawBio/blob/main/LICENSE" target="_blank">MIT License</a>
      <a href="mailto:mc@manuelcorpas.com">Contact</a>
    </div>
    <p>
      🦖 ClawBio — MIT License · Built by
      <a href="https://www.linkedin.com/in/manuelcorpas" target="_blank">Manuel Corpas</a> and the community
    </p>
  </footer>
</template>
