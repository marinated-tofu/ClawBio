<script setup lang="ts">
// A workshop guide's walkthrough: the setup step both notebooks share, then the guide's own
// steps (default slot).
import type { GuideSetup } from '../../guide.ts'

const { setup } = defineProps<{ setup: GuideSetup }>()
defineSlots<{ default: () => unknown }>()
</script>

<template>
  <section id="walkthrough" class="alt-bg">
    <div class="section-inner">
      <p class="section-label">Walkthrough</p>
      <h2 class="section-title">Step-by-step workshop instructions</h2>
      <p class="section-sub">
        Open the
        <a :href="setup.colab" target="_blank" class="u-c-accent2">Colab notebook</a>
        and follow along.
      </p>

      <div class="slide-deck">
        <div class="slide" data-num="Step 0">
          <h3>Setup (2 minutes)</h3>
          <p>
            Run the first two code cells. They clone the ClawBio repository and install dependencies
            (<code>pysam</code>, <code>requests</code>, <code>pandas</code>, <code>matplotlib</code>). You should see:
          </p>
          <div class="code-block">
            <template v-for="(line, i) in setup.outputs" :key="line">
              <br v-if="i > 0" /><span class="out">{{ line }}</span>
            </template>
          </div>
          <div class="callout warn">
            <strong>If Colab is slow</strong>
            <p>
              The git clone takes 10-20 seconds. If it times out, click "Runtime > Restart and run all". The Colab free
              tier occasionally throttles new sessions.
            </p>
          </div>
        </div>

        <slot />
      </div>
    </div>
  </section>
</template>
