<script setup lang="ts">
// A workshop guide's closing call to action and footer.
const { colab } = defineProps<{ colab: string }>()
</script>

<template>
  <section>
    <div class="section-inner u-ta-center">
      <p class="section-label">Get involved</p>
      <h2 class="section-title">Continue exploring</h2>
      <p class="section-sub u-m-0-auto-2rem">
        ClawBio has 39 skills covering pharmacogenomics, ancestry analysis, equity scoring, single-cell RNA-seq, GWAS,
        proteomics, metagenomics, and more.
      </p>
      <div class="hero-ctas">
        <a :href="colab" class="btn btn-primary" target="_blank">Open the Colab Notebook</a>
        <a href="https://github.com/ClawBio/ClawBio" class="btn btn-secondary" target="_blank"
          >Browse Skills on GitHub</a
        >
        <a href="https://clawbio.ai/join/slack/" class="btn btn-secondary" target="_blank">Join the Slack</a>
      </div>
    </div>
  </section>

  <footer>
    <p>
      <a href="https://github.com/ClawBio/ClawBio">GitHub</a> &middot;
      <a href="https://clawbio.ai/join/slack/">Slack</a> &middot;
      <a href="https://t.me/ClawBioContributors">Telegram</a> &middot;
      <a href="https://t.me/RoboTerri_bot">Try RoboTerri</a>
    </p>
    <p class="u-mt-0p8rem">ClawBio is open-source under MIT licence. Made by the ClawBio community.</p>
  </footer>
</template>
