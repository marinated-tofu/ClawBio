// The BioSkill Marketplace's sorting and filtering (marketplace.html), over the rows of its Markdown.
import { describe, expect, it } from 'vitest'
import {
  nextSort,
  repoColumns,
  repoCount,
  repoMatches,
  skillColumns,
  sortRows,
} from '../../.vitepress/theme/home/marketplace.ts'
import type { Filter } from '../../.vitepress/theme/home/marketplace.ts'
import { nativeSkills, repos } from '../marketplace-rows.ts'

const names = (rows: readonly { name: string }[]): string[] => rows.map((r) => r.name)
const column = (columns: readonly { label: string }[], label: string): number =>
  columns.findIndex((c) => c.label === label)

const matching = (query: string, filter: Filter): string[] =>
  repos.filter((r) => repoMatches(r, query, filter)).map((r) => r.name)

describe('marketplace sorting', () => {
  it('sorts ascending on the first click and flips on the next', () => {
    expect(nextSort(null, 2)).toStrictEqual({ column: 2, ascending: true })
    expect(nextSort({ column: 2, ascending: true }, 2)).toStrictEqual({ column: 2, ascending: false })
    expect(nextSort({ column: 2, ascending: false }, 3)).toStrictEqual({ column: 3, ascending: true })
  })

  it('keeps the page order unsorted, and for an unknown column', () => {
    expect(names(sortRows(repos, repoColumns, null))).toStrictEqual(names(repos))
    expect(names(sortRows(repos, repoColumns, { column: 99, ascending: true }))).toStrictEqual(names(repos))
  })

  it('sorts numbers by value and text without case', () => {
    const stars = sortRows(repos, repoColumns, { column: column(repoColumns, 'Stars'), ascending: false })

    expect(stars[0]?.name).toBe('claude-scientific-skills')
    expect(stars.at(-1)?.name).toBe('bioclaw')
    expect(sortRows(repos, repoColumns, { column: column(repoColumns, 'Repository'), ascending: true })[0]?.org).toBe(
      'ClawBio',
    )
    expect(
      sortRows(repos, repoColumns, { column: column(repoColumns, 'OpenClaw Ready'), ascending: false })[0]?.readiness,
    ).toBe('not-ready')

    for (const label of ['Description', 'Skills', 'Forks', 'Domains']) {
      expect(sortRows(repos, repoColumns, { column: column(repoColumns, label), ascending: true })).toHaveLength(
        repos.length,
      )
    }
  })

  it('sorts the native skills, unknown test counts as 0', () => {
    expect(
      sortRows(nativeSkills, skillColumns, { column: column(skillColumns, 'Tests'), ascending: false })[0]?.name,
    ).toBe('clinpgx')

    for (const label of ['Skill', 'Description', 'Status', 'Python', 'Demo']) {
      expect(
        sortRows(nativeSkills, skillColumns, { column: column(skillColumns, label), ascending: true }),
      ).toHaveLength(nativeSkills.length)
    }
  })
})

describe('marketplace search and filter', () => {
  it('matches the search words in the keywords and the row text, and the readiness filter', () => {
    expect(matching('', 'all')).toHaveLength(repos.length)
    expect(matching('NUTRIGENOMICS', 'all')).toStrictEqual(['ClawBio'])
    expect(matching('★ 342', 'all')).toStrictEqual(['ClawBio'])
    expect(matching('galaxy', 'partial')).toStrictEqual([])
    expect(matching('no such words', 'ready')).toStrictEqual([])
    expect(matching('stanford', 'all')).toHaveLength(3)
  })

  it('counts repos in words', () => {
    expect(repoCount(1)).toBe('1 repo')
    expect(repoCount(9)).toBe('9 repos')
  })
})
