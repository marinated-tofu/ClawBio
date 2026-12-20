<script setup lang="ts">
// One ClawBio skill of the marketplace's native-skills table.
import { MARK_ICON } from '../marketplace.ts'
import type { NativeSkill } from '../marketplace.ts'

const { skill } = defineProps<{ skill: NativeSkill }>()
</script>

<template>
  <tr>
    <td>
      <div class="skill-name-cell">
        <span class="skill-emoji">{{ skill.emoji }}</span><span class="skill-name">{{ skill.name }}</span>
      </div>
    </td>
    <td class="skill-desc-text">{{ skill.description }}</td>
    <td>
      <span class="status-dot" :class="skill.live ? 'live' : 'beta'"></span
      ><span class="status-label">{{ skill.status }}</span>
    </td>
    <td :class="skill.python ? 'u-ta-center-c-accent-green' : 'u-ta-center-c-text-muted'">
      {{ skill.python ? MARK_ICON.y : MARK_ICON.n }}
    </td>
    <td :class="skill.tests === null ? 'u-ta-center-c-text-muted' : 'u-ta-center-c-accent-green-plus2'">
      {{ skill.tests ?? MARK_ICON.n }}
    </td>
    <td :class="skill.demo ? 'u-ta-center-c-accent-green' : 'u-ta-center-c-text-muted'">
      {{ skill.demo ? MARK_ICON.y : MARK_ICON.n }}
    </td>
  </tr>
</template>
