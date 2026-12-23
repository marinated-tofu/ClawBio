<script setup lang="ts">
// Copies the install prompt, ready to paste into an AI agent, which then downloads ClawBio and all its
// skills. The text is the code block in .vitepress/parts/install-prompt.md, which the landing page's
// #mcp section shows too. If the browser refuses the clipboard, it goes to that section instead.
import { onBeforeUnmount, ref } from 'vue'
import { VPButton } from 'vitepress/theme-without-fonts'
import part from '../../parts/install-prompt.md?raw'

const LABEL = 'Copy install prompt'
const DONE = 'Copied. Paste it into your agent'
const SHOWN_MS = 4000

const prompt = /```text\n(?<text>[\s\S]*?)\n```/u.exec(part)?.groups?.['text'] ?? ''
const copied = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(prompt)
  } catch {
    location.hash = 'mcp'
    return
  }
  copied.value = true
  clearTimeout(timer)
  timer = setTimeout(() => {
    copied.value = false
  }, SHOWN_MS)
}
onBeforeUnmount(() => {
  clearTimeout(timer)
})
</script>

<template>
  <div class="cb-actions copy-prompt">
    <VPButton tag="button" type="button" theme="alt" :text="copied ? DONE : LABEL" @click="copy" />
    <span class="visually-hidden" role="status">{{ copied ? DONE : '' }}</span>
  </div>
</template>

<style scoped>
.vp-doc .hero .copy-prompt {
  margin-top: 0;
}
</style>
