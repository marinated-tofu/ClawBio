// Each skill's site.json (.vitepress/data/skill-site.ts): it names only skills that exist, with a
// known theme and one to three plain tags, and a link between two skills is one that a SKILL.md names.
// A new skill may have none (its page leaves the picture out), so adding one never fails.
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { SKILL_THEMES, graphSkills, missingDemos, skillSite } from '../../.vitepress/data/skill-site.ts'

const REPO = join(import.meta.dirname, '../../..')
const SKILLS = join(REPO, 'skills')
const { skills } = JSON.parse(readFileSync(join(SKILLS, 'catalog.json'), 'utf8')) as { skills: { name: string }[] }
const names = new Set(skills.map((s) => s.name))
const folders = readdirSync(SKILLS, { recursive: false, withFileTypes: true }).filter((d) => d.isDirectory())
const sites = new Map(folders.map(({ name }) => [name, skillSite(SKILLS, name)]))
const filled = [...sites].filter(([, site]) => Object.keys(site).length > 0)
const text = (name: string): string => readFileSync(join(SKILLS, name, 'SKILL.md'), 'utf8')
const linked = (a: string, b: string): boolean => text(a).includes(b) || text(b).includes(a)

/** What breaks a rule, worked out here so each test only compares. */
const themes = new Set(SKILL_THEMES.map((t) => t.id))
const outsideCatalog = filled.map(([name]) => name).filter((name) => !names.has(name))
const unknownThemes = filled.filter(([, s]) => s.theme !== undefined && !themes.has(s.theme))
const oddTags = filled.filter(([, s]) => s.tags !== undefined && ![1, 2, 3].includes(s.tags.length))
const unnamedLinks = filled.flatMap(([a, { links = [] }]) =>
  links.filter((b) => !names.has(b) || !linked(a, b)).map((b) => `${a} - ${b}`),
)

describe("skills' site.json", () => {
  it('is kept by skills in the catalogue only', () => {
    expect(filled.length).toBeGreaterThan(0)
    expect(outsideCatalog).toStrictEqual([])
  })

  it('places skills in the themes', () => {
    expect(unknownThemes).toStrictEqual([])
  })

  it('gives a skill one to three plain tags', () => {
    expect(oddTags).toStrictEqual([])
  })

  it('links only skills that one of their SKILL.md files names', () => {
    expect(unnamedLinks).toStrictEqual([])
  })

  it('may be missing, which gives a warning that names the skill', () => {
    const dir = mkdtempSync(join(tmpdir(), 'skills-'))
    mkdirSync(join(dir, 'done'))
    writeFileSync(join(dir, 'done', 'site.json'), '{ "demo": { "result": "A report." } }')
    const site = (name: string): [string, ReturnType<typeof skillSite>] => [name, skillSite(dir, name)]
    const both = new Map([site('done'), site('new')])

    expect(skillSite(dir, 'new')).toStrictEqual({})
    expect(graphSkills(new Map([['a', { theme: 'lab' }], site('new')]))).toStrictEqual({
      a: { theme: 'lab', links: [] },
    })
    expect(missingDemos(new Map([site('done')]))).toStrictEqual([])
    expect(missingDemos(both)[0]).toContain('[generate] warning: no example run on these skill pages: new.')
    expect(missingDemos(both, 'true')[0]).toMatch(/^::warning::/u)

    rmSync(dir, { recursive: true })
  })
})
