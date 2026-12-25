// Every skill of the catalogue (skills/catalog.json), with what its SKILL.md and the site's own data add.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import graph from './skill-graph.json' with { type: 'json' }
import tags from './skill-tags.json' with { type: 'json' }
import type { GraphSkill } from '../components/skills/graph-data.ts'
import { REPO } from '../site.ts'

/** One entry of skills/catalog.json (written by scripts/generate_catalog.py), as the site reads it. */
interface CatalogSkill {
  readonly name: string
  readonly description: string
  readonly status: string
  readonly maturity_tier: string
  readonly maturity_evidence: { readonly has_tests: boolean; readonly has_demo: boolean }
  readonly version: string
  readonly cli_alias: string | null
  readonly demo_command: string | null
  readonly license: string
  readonly tags: readonly string[]
  readonly chaining_partners: readonly string[]
  readonly has_demo: boolean
  readonly has_script: boolean
}

export interface Skill extends CatalogSkill {
  readonly title: string
  /** Whether it is one of the core skills, with a demo and tests; the others are "Extended". */
  readonly core: boolean
  /** The site's own plain tags; `tags` are the skill's own. */
  readonly plainTags: readonly string[]
  readonly theme: string
  readonly links: readonly string[]
}

/** The first heading when it names the skill, else the folder's name ("ncbi-datasets" -> "Ncbi datasets"). */
export function titleOf(skillFile: string, name: string): string {
  const text = skillFile.replace(/^---\r?\n[\s\S]*?\n---\r?\n/u, '')
  const heading = /^\s*# (.+)/u.exec(text)?.[1] ?? ''
  const title = heading.replaceAll(/[`*_]|^[^\p{L}\p{N}]+/gu, '').trim()
  const words = name.replaceAll('-', ' ')
  return title === '' || /^(?:skill name|why this exists|overview)$/iu.test(title)
    ? words.charAt(0).toUpperCase() + words.slice(1)
    : title
}

export const skillFile = (name: string): string => readFileSync(join(REPO, 'skills', name, 'SKILL.md'), 'utf8')

const catalog = JSON.parse(readFileSync(join(REPO, 'skills/catalog.json'), 'utf8')) as { skills: CatalogSkill[] }
const nodes: Readonly<Record<string, { theme: string; links: string[] }>> = graph.skills
const ownTags: Readonly<Record<string, string[]>> = tags

export const skills: readonly Skill[] = catalog.skills.map((skill) =>
  Object.assign(skill, {
    title: titleOf(skillFile(skill.name), skill.name),
    description: skill.description.trim().replaceAll('`', ''),
    core: skill.status === 'mvp',
    plainTags: ownTags[skill.name] ?? [],
    theme: nodes[skill.name]?.theme ?? 'lab',
    links: nodes[skill.name]?.links ?? [],
  }),
)

export const { themes } = graph

/** A skill as the graphs show it (SkillGraph.vue, SkillNeighbours.astro). */
export const graphSkill = ({ name, title, description, theme, links }: Skill): GraphSkill => ({
  name,
  title,
  description,
  theme,
  links: [...links],
})

/** Up to ten skills that a skill links to, or that link to it. */
export function neighboursOf({ name, links }: Skill): Skill[] {
  const near = new Set([...links, ...skills.filter((skill) => skill.links.includes(name)).map((skill) => skill.name)])
  return [...near].flatMap((other) => skills.find((skill) => skill.name === other) ?? []).slice(0, 10)
}

/** The themes as the landing page's skyline shows them: how many skills each has, and how many bring demo data. */
export const towers = themes.map(({ id, name }) => {
  const own = skills.filter((skill) => skill.theme === id)
  return {
    id,
    name,
    skills: own.length,
    demo: own.filter((skill) => skill.has_demo).length,
    names: own.map((skill) => skill.name),
  }
})
