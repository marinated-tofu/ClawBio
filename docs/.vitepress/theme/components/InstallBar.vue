<script setup lang="ts">
// One line to install ClawBio, with a button that copies it: a terminal command, or the prompt that
// asks an AI agent to do it (the code block in .vitepress/parts/install-prompt.md, which the landing
// page's #mcp section shows whole). If the browser refuses the clipboard, it goes to that section.
import { ref } from 'vue'
import part from '../../parts/install-prompt.md?raw'
import { useCopy } from './use-copy.ts'

const {
  ways,
  labels,
  button = '',
} = defineProps<{
  /** Each way to install: its tab and its command. Without a command it is the prompt for an agent. */
  ways: readonly { name: string; command?: string }[]
  /** `ways`: the accessible name of the choice; `copy`, `copied`: the button. */
  labels: Record<'copied' | 'copy' | 'ways', string>
  /** Only a button with this text, which copies the first way. */
  button?: string
}>()

const prompt = /```text\n(?<text>[\s\S]*?)\n```/u.exec(part)?.groups?.['text'] ?? ''
const at = ref(0)
const { copied, copy: copyText } = useCopy(4000)

function show(i: number): void {
  at.value = i
  copied.value = false
}
async function copy(): Promise<void> {
  if (!(await copyText(ways[at.value]?.command ?? prompt))) {
    location.hash = 'mcp'
  }
}
</script>

<template>
  <div v-if="button">
    <button type="button" class="copy one" @click="copy">
      <span :class="{ off: copied }">{{ button }}</span><span :class="{ off: !copied }">{{ labels.copied }}</span>
    </button>
    <span class="visually-hidden" role="status">{{ copied ? labels.copied : '' }}</span>
  </div>
  <div v-else class="install">
    <div class="ways" role="group" :aria-label="labels.ways">
      <button v-for="(w, i) in ways" :key="w.name" type="button" :aria-pressed="i === at" @click="show(i)">
        {{ w.name }}
      </button>
    </div>
    <div class="line">
      <!-- Every way is in the page's text, for search engines and for people without scripts. -->
      <p v-for="(w, i) in ways" v-show="i === at" :key="w.name" :class="{ command: w.command }">
        <code>{{ w.command ?? prompt }}</code>
      </p>
      <button type="button" class="copy" @click="copy">{{ copied ? labels.copied : labels.copy }}</button>
    </div>
    <span class="visually-hidden" role="status">{{ copied ? labels.copied : '' }}</span>
  </div>
</template>

<style scoped>
/* fallow-ignore-file css-dead-surface -- .vp-doc is VitePress' content wrapper, an ancestor outside this component */
.install {
  --cb-focus: var(--cb-accent);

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

.vp-doc .line code {
  padding: 0;
  border: 0;
  font: inherit;
  color: inherit;
  background: none;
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
  color: var(--cb-on-action);
  background: var(--cb-action);
}

/* both words take the same place, so the button keeps its size */
.one {
  display: grid;
  border-radius: var(--cb-radius-sm);
}

.one span {
  grid-area: 1 / 1;
}

.off {
  visibility: hidden;
}

.copy:hover {
  background: var(--cb-action-hover);
}
</style>
