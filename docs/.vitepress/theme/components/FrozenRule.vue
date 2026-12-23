<script setup lang="ts">
// How one thing an expert knows becomes code that every agent runs, in three parts that appear one
// by one: the expert says it, a block of ice holds it as code, and each agent gets the same answer.
import PixelRex from './PixelRex.vue'

export interface Rule {
  /** What the expert says. */
  says: string
  file: string
  code: readonly string[]
  agents: readonly string[]
  /** What every agent answers. */
  answer: string
}

const { rule, step } = defineProps<{ rule: Rule; step: number }>()
</script>

<template>
  <div class="rule">
    <div class="part expert">
      <div class="rex"><PixelRex crown /></div>
      <p class="says">{{ rule.says }}</p>
    </div>
    <div :class="['part', 'ice', { off: step < 1 }]">
      <p class="file">{{ rule.file }}</p>
      <pre><code v-for="c in rule.code" :key="c">{{ c }}</code></pre>
    </div>
    <div :class="['part', 'agents', { off: step < 2 }]">
      <p v-for="a in rule.agents" :key="a">
        <span>{{ a }}</span><b>{{ rule.answer }}</b>
      </p>
    </div>
  </div>
</template>

<style scoped>
.rule {
  display: grid;
  gap: var(--cb-space-32);
}

.part {
  transition: var(--cb-duration-500) var(--cb-ease-standard);
  transition-property: opacity, translate, visibility;
}

.part.off {
  visibility: hidden;
  opacity: 0;
  translate: 0 calc(-1 * var(--cb-space-32));
}

.expert {
  display: flex;
  gap: var(--cb-space-24);
  align-items: end;
  color: var(--cb-accent);
}

.expert .rex {
  flex: none;
  width: var(--cb-rex-5);
}

.vp-doc p {
  margin: 0;
}

.vp-doc .says {
  margin-bottom: var(--cb-space-36);
  padding: var(--cb-space-16) var(--cb-space-20);
  border: var(--cb-border-width-2) solid var(--cb-accent);
  font-family: var(--cb-font-heading);
  font-size: var(--cb-font-size-20-8);
  line-height: var(--cb-leading-title);
  letter-spacing: var(--cb-tracking-heading);
  color: var(--cb-text);
}

/* the block of ice: its corners are cut in pixels, and light falls on its top left */
.ice {
  --cut: var(--cb-space-8);

  padding: var(--cb-space-20) var(--cb-space-24) var(--cb-space-24);
  border: var(--cut) solid;
  border-color: var(--cb-info) var(--cb-info-soft) var(--cb-info-soft) var(--cb-info);
  color: var(--cb-text);
  background: var(--cb-info-soft);
  clip-path: polygon(
    var(--cut) 0,
    calc(100% - var(--cut)) 0,
    calc(100% - var(--cut)) var(--cut),
    100% var(--cut),
    100% calc(100% - var(--cut)),
    calc(100% - var(--cut)) calc(100% - var(--cut)),
    calc(100% - var(--cut)) 100%,
    var(--cut) 100%,
    var(--cut) calc(100% - var(--cut)),
    0 calc(100% - var(--cut)),
    0 var(--cut),
    var(--cut) var(--cut)
  );
}

.vp-doc .file {
  margin-bottom: var(--cb-space-12);
  font-size: var(--cb-font-size-13);
  color: var(--cb-info);
}

.vp-doc .ice pre {
  margin: 0;
  background: none;
}

.vp-doc .ice code {
  display: block;
  padding: 0;
  border: 0;
  font-family: var(--cb-font-mono);
  font-size: var(--cb-font-size-14);
  line-height: var(--cb-leading-relaxed);
  color: inherit;
  background: none;
}

.agents {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--cb-space-12);
}

.vp-doc .agents p {
  padding: var(--cb-space-12) var(--cb-space-16);
  border: var(--cb-border-width) solid var(--cb-border);
  font-size: var(--cb-font-size-14);
  background: var(--cb-bg-2);
}

.agents b {
  display: block;
  font-weight: var(--cb-weight-title);
  color: var(--cb-danger);
}

@media (width <= 768px) {
  .rule {
    gap: var(--cb-space-12);
  }

  .expert {
    gap: var(--cb-space-16);
  }

  .expert .rex {
    width: var(--cb-rex-4);
  }

  .vp-doc .says {
    margin-bottom: var(--cb-space-12);
    padding: var(--cb-space-8) var(--cb-space-12);
    font-size: var(--cb-font-size-16);
  }

  .ice {
    padding: var(--cb-space-8) var(--cb-space-12);
  }

  .vp-doc .file {
    margin-bottom: 0;
  }

  .vp-doc .ice code {
    font-size: var(--cb-font-size-12);
  }

  .agents {
    gap: var(--cb-space-6);
  }

  .vp-doc .agents p {
    padding: var(--cb-space-6) var(--cb-space-8);
    font-size: var(--cb-font-size-12);
  }
}

@media (prefers-reduced-motion: reduce) {
  .part {
    transition: none;
  }
}
</style>
