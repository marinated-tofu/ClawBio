// The skill pages' hand-kept data against the catalogue: every skill has a demo and a place in the
// graph, one to three plain tags, and a link between two skills is one that a SKILL.md names.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import demos from '../../.vitepress/data/skill-demos.json' with { type: 'json' }
import graph from '../../.vitepress/data/skill-graph.json' with { type: 'json' }
import tags from '../../.vitepress/data/skill-tags.json' with { type: 'json' }

const REPO = join(import.meta.dirname, '../../..')
const { skills } = JSON.parse(readFileSync(join(REPO, 'skills/catalog.json'), 'utf8')) as { skills: { name: string }[] }
const names = skills.map((s) => s.name).toSorted()
const text = (name: string): string => readFileSync(join(REPO, 'skills', name, 'SKILL.md'), 'utf8')
const linked = (a: string, b: string): boolean => text(a).includes(b) || text(b).includes(a)

describe('skill data', () => {
  it('has a demo for every skill in the catalogue, and no other', () => {
    expect(Object.keys(demos).toSorted()).toStrictEqual(names)
  })

  it('places every skill in one of the themes', () => {
    const themes = new Set(graph.themes.map((t) => t.id))

    expect(Object.keys(graph.skills).toSorted()).toStrictEqual(names)
    expect(Object.values(graph.skills).filter((s) => !themes.has(s.theme))).toStrictEqual([])
  })

  it('gives every skill one to three plain tags', () => {
    expect(Object.keys(tags).toSorted()).toStrictEqual(names)
    expect(Object.values(tags).filter((t) => ![1, 2, 3].includes(t.length))).toStrictEqual([])
  })

  it('links only skills that one of their SKILL.md files names', () => {
    const unnamed = Object.entries(graph.skills).flatMap(([a, { links }]) =>
      links.filter((b) => !linked(a, b)).map((b) => `${a} - ${b}`),
    )

    expect(unnamed).toStrictEqual([])
  })
})
