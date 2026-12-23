// What the site shows of a skill beyond its SKILL.md: plain tags, its theme and related skills on
// the graph, and the example its page plays. Each skill keeps its own in skills/<name>/site.json,
// which only the site reads.
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Demo } from '../theme/components/skills/timeline.ts'

/** One skill's site.json. */
interface SkillSite {
  tags?: string[]
  /** A SKILL_THEMES id. */
  theme?: string
  /** Related skills, by folder name. */
  links?: string[]
  /** The example run its page plays; its note is only for real data, else the page writes one. */
  demo?: Omit<Demo, 'note'> & { note?: string }
}

/** The graph's themes, in the order it draws them. */
export const SKILL_THEMES = [
  { id: 'medicines', name: 'Medicines and genes' },
  { id: 'variants', name: 'Is a change harmful?' },
  { id: 'risk', name: 'Risk and ancestry' },
  { id: 'lifestyle', name: 'Diet and ageing' },
  { id: 'trials', name: 'Trials and new drugs' },
  { id: 'cancer', name: 'Cancer and tissue' },
  { id: 'evidence', name: 'Evidence' },
  { id: 'causes', name: 'Finding causes' },
  { id: 'activity', name: 'Gene activity' },
  { id: 'microbes', name: 'Microbes' },
  { id: 'sequence', name: 'Reading raw DNA' },
  { id: 'lab', name: 'Lab and pipelines' },
]

/** A skill's site.json; empty when the skill has none yet. */
export function skillSite(skillsDir: string, name: string): SkillSite {
  const file = join(skillsDir, name, 'site.json')
  return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as SkillSite) : {}
}

/** The skills on the graph: those with a theme, and the skills each links to. */
export function graphSkills(sites: ReadonlyMap<string, SkillSite>): Record<string, { theme: string; links: string[] }> {
  return Object.fromEntries(
    [...sites].flatMap(([name, { theme, links = [] }]) => (theme === undefined ? [] : [[name, { theme, links }]])),
  )
}

/**
 * The warning line for skills whose pages have no example run, if any; GitHub Actions shows it on the
 * run. Not an error: a new skill may be added before its example is written.
 */
export function missingDemos(sites: ReadonlyMap<string, SkillSite>, actions?: string): string[] {
  const missing = [...sites].filter(([, site]) => site.demo === undefined).map(([name]) => name)
  const start = actions === 'true' ? '::warning::' : '[generate] warning: '
  return missing.length > 0
    ? [`${start}no example run on these skill pages: ${missing.join(', ')}. Add a "demo" to skills/<name>/site.json`]
    : []
}
