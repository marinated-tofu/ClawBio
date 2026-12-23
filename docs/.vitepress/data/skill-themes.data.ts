// The skill themes (skill-site.ts) with how many skills each has, and how many of those bring
// demo data (skills/catalog.json), for the landing page's skyline.
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { defineLoader } from 'vitepress'
import { SKILL_THEMES, skillSite } from './skill-site.ts'
import type { Tower } from '../theme/components/SkillSkyline.vue'

export declare const data: Tower[]

const SKILLS = fileURLToPath(new URL('../../../skills', import.meta.url))

export default defineLoader({
  load(): Tower[] {
    const catalog = JSON.parse(readFileSync(`${SKILLS}/catalog.json`, 'utf8')) as {
      skills: { name: string; has_demo?: boolean }[]
    }
    const themeOf = new Map(catalog.skills.map(({ name }) => [name, skillSite(SKILLS, name).theme]))
    return SKILL_THEMES.map((t) => {
      const own = catalog.skills.filter((s) => themeOf.get(s.name) === t.id)
      return {
        id: t.id,
        name: t.name,
        skills: own.length,
        demo: own.filter((s) => s.has_demo === true).length,
        names: own.map((s) => s.name),
      }
    })
  },
})
