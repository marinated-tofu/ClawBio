<script setup lang="ts">
// The design system's controls, live: buttons, a text field that checks what is typed, switches and
// checkboxes, and cards. Their words come from the page. It takes one kind at a time.
import { computed, ref, useId } from 'vue'

export type Sample =
  | { kind: 'buttons'; items: readonly { text: string; look: string; small?: boolean; disabled?: boolean }[] }
  | { kind: 'field'; label: string; hint: string; fix: string; value: string; pattern: string }
  | { kind: 'choice'; name: string; items: readonly { text: string; look: 'switch' | 'checkbox'; on: boolean }[] }
  | { kind: 'card'; items: readonly { type: string; name: string; text: string; status: string; chosen?: boolean }[] }

const { sample } = defineProps<{
  /** The kind of control, and its items or words. */
  sample: Sample
}>()

const id = useId()
/** What the reader typed into the field, once they have. */
const typed = ref<string>()
const text = computed(() => typed.value ?? (sample.kind === 'field' ? sample.value : ''))
const wrong = computed(
  () => sample.kind === 'field' && text.value !== '' && !new RegExp(sample.pattern, 'u').test(text.value),
)
</script>

<template>
  <div class="sample" :class="[sample.kind]">
    <template v-if="sample.kind === 'buttons'">
      <button
        v-for="b in sample.items"
        :key="b.text"
        type="button"
        :class="[b.look, { small: b.small }]"
        :disabled="b.disabled"
      >
        {{ b.text }}
      </button>
    </template>
    <template v-else-if="sample.kind === 'field'">
      <label :for="id">{{ sample.label }}</label>
      <input
        :id="id"
        :value="text"
        type="text"
        autocomplete="off"
        :aria-invalid="wrong"
        :aria-describedby="`${id}-help`"
        @input="typed = ($event.target as HTMLInputElement).value"
      />
      <small :id="`${id}-help`" :class="{ wrong }">{{ wrong ? sample.fix : sample.hint }}</small>
    </template>
    <fieldset v-else-if="sample.kind === 'choice'">
      <legend>{{ sample.name }}</legend>
      <label v-for="c in sample.items" :key="c.text">
        <input type="checkbox" :class="c.look" :role="c.look === 'switch' ? 'switch' : undefined" :checked="c.on" />
        {{ c.text }}
      </label>
    </fieldset>
    <template v-else>
      <div v-for="c in sample.items" :key="c.name" class="tile" :class="[{ chosen: c.chosen }]">
        <span>{{ c.type }}</span>
        <b>{{ c.name }}</b>
        <p>{{ c.text }}</p>
        <small>{{ c.status }}</small>
      </div>
    </template>
  </div>
</template>

<style scoped src="./design-sample.css"></style>
