// Build-time skill directory for clawbio.ai/skills.html: skills/directory.json (written with
// catalog.json by scripts/generate_catalog.py from each SKILL.md's frontmatter), sorted by name.
import { readFileSync } from 'node:fs'
import { defineLoader } from 'vitepress'

export interface DirectorySkill {
  name: string
  slug: string
  license: string | null
  description: string
  version: string | null
  trigger_keywords: string[]
  tags: string[]
}

export declare const data: DirectorySkill[]

export default defineLoader({
  load(): DirectorySkill[] {
    const file = new URL('../../../skills/directory.json', import.meta.url)
    const { skills } = JSON.parse(readFileSync(file, 'utf8')) as { skills: DirectorySkill[] }
    // Code-point order, as Python's sorted() wrote the page before.
    const order = (a: DirectorySkill, b: DirectorySkill): number => Number(a.name > b.name) - Number(a.name < b.name)
    return skills.toSorted(order)
  },
})
