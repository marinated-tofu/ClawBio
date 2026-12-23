<script setup lang="ts">
// One line to install ClawBio, with a button that copies it: a terminal command, or the prompt that
// asks an AI agent to do it (the code block in .vitepress/parts/install-prompt.md, which the landing
// page's #mcp section shows whole). If the browser refuses the clipboard, it goes to that section.
import { computed, onBeforeUnmount, ref } from 'vue'
import part from '../../parts/install-prompt.md?raw'

const { ways, labels, compact } = defineProps<{
  /** Each way to install: its tab and its command. Without a command it is the prompt for an agent. */
  ways: readonly { name: string; command?: string }[]
  labels: Record<'copied' | 'copy' | 'ways', string>
  /** One line, for a row of buttons: the ways are a menu, not tabs. */
  compact?: boolean
}>()

const SHOWN_MS = 4000
const prompt = /```text\n(?<text>[\s\S]*?)\n```/u.exec(part)?.groups?.['text'] ?? ''
const at = ref(0)
const copied = ref(false)
const command = computed(() => ways[at.value]?.command)
let timer: ReturnType<typeof setTimeout> | undefined

function show(i: number): void {
  at.value = i
  copied.value = false
}
const way = computed({ get: () => at.value, set: show })
async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(command.value ?? prompt)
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
  <div :class="['install', { compact }]">
    <select v-if="compact" v-model="way" :aria-label="labels.ways">
      <option v-for="(w, i) in ways" :key="w.name" :value="i">{{ w.name }}</option>
    </select>
    <div v-else class="ways" role="group" :aria-label="labels.ways">
      <button v-for="(w, i) in ways" :key="w.name" type="button" :aria-pressed="i === at" @click="show(i)">
        {{ w.name }}
      </button>
    </div>
    <div class="line">
      <p :class="{ command }">{{ command ?? prompt }}</p>
      <button type="button" class="copy" @click="copy">{{ copied ? labels.copied : labels.copy }}</button>
    </div>
    <span class="visually-hidden" role="status">{{ copied ? labels.copied : '' }}</span>
  </div>
</template>

<style scoped>
.install {
  width: 100%;
  max-width: var(--cb-measure-prompt);
  border: var(--cb-border-width) solid var(--cb-border);
  text-align: start;
  color: var(--cb-text);
  background: var(--cb-bg-2);
}

.ways {
  display: flex;
  gap: var(--cb-space-20);
  padding: 0 var(--cb-space-20);
  border-bottom: var(--cb-border-width) solid var(--cb-border);
}

.ways button {
  padding: var(--cb-space-12) 0;
  border-bottom: var(--cb-border-width-2) solid transparent;
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
}

.ways button:hover {
  color: var(--cb-text);
}

.ways button[aria-pressed='true'] {
  border-bottom-color: var(--cb-accent);
  color: var(--cb-text);
}

.line {
  display: flex;
  gap: var(--cb-space-12);
  align-items: center;
  padding: var(--cb-space-12) var(--cb-space-12) var(--cb-space-12) var(--cb-space-20);
}

.vp-doc .line p {
  flex: 1;
  overflow: hidden;
  min-width: 0;
  margin: 0;
  font-size: var(--cb-font-size-14);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.vp-doc .line .command {
  font-family: var(--cb-font-mono);
  color: var(--cb-accent);
}

.command::before {
  content: '$ ' / '';
  color: var(--cb-text-muted);
}

.copy {
  flex: none;
  padding: var(--cb-space-8) var(--cb-space-16);
  font-size: var(--cb-font-size-14);
  font-weight: var(--cb-weight-title);
  color: var(--cb-on-accent);
  background: var(--cb-accent);
}

.copy:hover {
  background: var(--cb-accent-hover);
}

/* as tall as the buttons beside it */
.compact {
  display: flex;
  width: auto;
  max-width: min(100%, var(--cb-measure-event));
}

.compact select {
  padding: 0 var(--cb-space-8);
  border-inline-end: var(--cb-border-width) solid var(--cb-border);
  font-size: var(--cb-font-size-13);
  color: var(--cb-text-muted);
  background: var(--cb-bg-2);
}

.compact .line {
  gap: 0;
  min-width: 0;
  padding: 0 0 0 var(--cb-space-12);
}

.compact .copy {
  align-self: stretch;
  padding: var(--cb-space-8) var(--cb-space-12);
  color: var(--cb-accent);
  background: none;
}

.compact .copy:hover {
  color: var(--cb-text);
}
</style>
