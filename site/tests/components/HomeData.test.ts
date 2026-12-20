// Component tests for the live parts of the root pages of clawbio.ai (.vitepress/theme/home/components):
// the benchmark leaderboard, and the marketplace's counts, sorting, filters and checklists over the
// rows of home/marketplace/index.md.
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import BenchLeaderboard from '../../.vitepress/theme/home/components/BenchLeaderboard.vue'
import MarketplaceBrowser from '../../.vitepress/theme/home/components/MarketplaceBrowser.vue'
import { nativeSkills, repos } from '../marketplace-rows.ts'

vi.mock('vitepress', () => ({
  withBase: (path: string) => `/preview${path}`,
}))
vi.mock('../../.vitepress/data/site-facts.data.ts', () => ({
  data: {
    stars: 1175,
    forks: 293,
    contributors: 76,
    skills: 111,
    demo: 103,
    cli: 104,
    tests: 7087,
    githubSource: 'api',
    githubDate: '2026-12-19',
  },
}))
vi.mock('../../.vitepress/data/leaderboard.data.ts', () => ({
  data: {
    date: '2026-07-26',
    suite: '0.1.5',
    author: 'Bench Author',
    commit: 'abcdef0',
    baseline: { date: '2026-04-05', commit: '1234567', pass: 80, total: 140 },
    note: '',
    rows: [
      { skill: 'a', folder: 'a', pass: 9, evaluated: 10, harnessErrors: 0, findings: ['x (2)', 'y'], status: 'clear' },
      { skill: 'b', folder: 'b', pass: 0, evaluated: 10, harnessErrors: 0, findings: [], status: 'regressed' },
      { skill: 'c', folder: 'c', pass: 0, evaluated: 0, harnessErrors: 2, findings: [], status: 'infra' },
    ],
  },
}))

/** A <main> landmark to mount in, as the page's Markdown places these parts inside <main>. */
function landmark(): HTMLElement {
  const main = document.createElement('main')
  document.body.append(main)
  return main
}

/** axe-core over everything mounted in the page (the components render more than one root). */
async function violations(): Promise<string[]> {
  // Contrast needs real layout; the browser audit checks it on the built site.
  const result = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false } } })
  return result.violations.map((v) => `${v.id}: ${v.help}`)
}

const marketplace = (): ReturnType<typeof mount> =>
  mount(MarketplaceBrowser, {
    attachTo: landmark(),
    props: { repos, skills: nativeSkills, totalSkills: '2,000+' },
    slots: { legend: 'Legend', repos: 'Repositories', skills: 'ClawBio Native Skills' },
  })

describe('root page data', () => {
  // Links to other sites must not load anything while the tests click through the tables.
  beforeEach(() => {
    document.addEventListener('click', (event) => {
      event.preventDefault()
    })
  })

  afterEach(() => {
    document.body.innerHTML = ''
  })

  describe('benchmarks/', () => {
    it('renders the run, the totals and one row per skill with its pill and bar', () => {
      expect.hasAssertions()

      const w = mount(BenchLeaderboard)

      expect(w.get('.summary-headline').text()).toBe('9 / 20 tests passing (45.0%)')
      expect(w.get('.summary-rest').text()).toContain('3 of 111 skills audited')

      const rows = w.findAll('tbody tr')

      expect(rows).toHaveLength(3)
      expect(rows[0]?.findAll('.finding-tag').map((f) => f.text())).toStrictEqual(['x (2)', 'y'])
      expect(rows[0]?.get('rect').attributes('width')).toBe('90%')
      expect(rows[1]?.get('.pill-status').classes()).toContain('status-regressed')
      expect(rows[2]?.get('.pill-status').text()).toBe('Infra')
      expect(rows[2]?.get('.rate-cell').classes()).toContain('tone-muted')
      expect(rows[0]?.get('th[scope="row"] a').attributes('href')).toBe('/preview/docs/skills/a')
    })
  })

  describe('marketplace/', () => {
    it('sorts by a header, filters by readiness and search, and opens a checklist', async () => {
      expect.hasAssertions()

      const w = marketplace()

      expect(w.findAll('.stat-value').map((v) => v.text())).toStrictEqual(['9', '2,000+', '4', '3'])
      expect(w.findAll('.section-header h2').map((v) => v.text())).toStrictEqual([
        'Repositories',
        'ClawBio Native Skills',
      ])

      const stars = w.findAll('thead th').find((th) => th.text().startsWith('Stars'))

      await stars?.get('button').trigger('click')
      await stars?.get('button').trigger('click')

      expect(stars?.attributes('aria-sort')).toBe('descending')
      expect(w.get('tbody tr.clickable a').text()).toBe('claude-scientific-skills')

      await w
        .findAll('button.pill')
        .find((b) => b.text() === 'Partial')
        ?.trigger('click')

      expect(w.get('.section-header .count').text()).toBe('3 repos')

      await w.get('input').setValue('stanford')

      expect(w.get('.section-header .count').text()).toBe('1 repo')

      const first = w.get('tbody tr.clickable')
      const button = first.get('button.org')

      await button.trigger('click')

      expect(button.attributes('aria-expanded')).toBe('true')
      expect(w.get(`#${String(button.attributes('aria-controls'))}`).classes()).toContain('open')

      await first.get('a').trigger('click')

      expect(button.attributes('aria-expanded')).toBe('true')

      await first.get('td.col-desc').trigger('click')

      expect(button.attributes('aria-expanded')).toBe('false')

      await first.trigger('click')

      expect(button.attributes('aria-expanded')).toBe('true')

      const skillHeader = w.findAll('thead th').find((th) => th.text().startsWith('Tests'))

      await skillHeader?.get('button').trigger('click')

      expect(skillHeader?.classes()).toContain('sorted')
    })
  })

  it('the leaderboard has no axe-core violations', async () => {
    expect.hasAssertions()

    const w = mount(BenchLeaderboard, { attachTo: landmark() })

    await expect(violations()).resolves.toStrictEqual([])

    w.unmount()
  })

  it('the marketplace tables have no axe-core violations', { timeout: 20_000 }, async () => {
    expect.hasAssertions()

    const w = marketplace()

    await expect(violations()).resolves.toStrictEqual([])

    w.unmount()
  })
})
