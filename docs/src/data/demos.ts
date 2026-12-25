// The skills' example runs (skill-demos.json) with the words around them.
import type { Demo } from '../components/skills/timeline.ts'
import words from './demo-words.json' with { type: 'json' }
import demos from './skill-demos.json' with { type: 'json' }
import type { Skill } from './skills.ts'

const all = demos as unknown as Partial<Record<string, Omit<Demo, 'note'> & { note?: string }>>

/** What SkillDemo.vue shows of a skill, if it has an example run. */
export function demoOf(skill: Skill): { name: string; demo: Demo; words: typeof words } | undefined {
  const demo = all[skill.name]
  const note = skill.maturity_tier === 'spec-only' ? 'Not built yet: shows the planned output' : 'Example data'
  return demo && { name: skill.cli_alias ?? skill.name, demo: { ...demo, note: demo.note ?? note }, words }
}
