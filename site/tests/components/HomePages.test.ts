// Component tests for the root pages of clawbio.ai (.vitepress/theme/home): the data they render
// and their interactions (skill search, marketplace sort/filter/expand, slide deck keys, menu).
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import BenchmarksPage from '../../.vitepress/theme/home/pages/BenchmarksPage.vue'
import LandingPage from '../../.vitepress/theme/home/pages/LandingPage.vue'
import MarketplacePage from '../../.vitepress/theme/home/pages/MarketplacePage.vue'
import NotFoundPage from '../../.vitepress/theme/home/pages/NotFoundPage.vue'
import SkillsPage from '../../.vitepress/theme/home/pages/SkillsPage.vue'

const frontmatter = { value: { page: 'skills' } }
const page = { value: { isNotFound: false } }
vi.mock('vitepress', () => ({
  withBase: (path: string) => `/preview${path}`,
  useData: () => ({ frontmatter, page }),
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
vi.mock('../../.vitepress/data/skills-directory.data.ts', () => ({
  data: [
    {
      name: 'Alpha',
      slug: 'alpha',
      license: 'MIT',
      description: 'RNA-seq counts',
      version: '1.0',
      trigger_keywords: ['bulk'],
      tags: ['rna', 'rna'],
    },
    {
      name: 'Beta',
      slug: 'beta',
      license: null,
      description: 'Variants',
      version: null,
      trigger_keywords: [],
      tags: [],
    },
  ],
}))

describe('root pages', () => {
  // Links to other sites must not load anything while the tests click through the pages.
  beforeEach(() => {
    document.addEventListener('click', (event) => {
      event.preventDefault()
    })
  })

  afterEach(() => {
    document.body.innerHTML = ''
  })

  describe('skills.html', () => {
    it('lists every skill and filters by every word of the search, keywords included', async () => {
      expect.hasAssertions()

      const w = mount(SkillsPage)

      expect(w.findAll('article')).toHaveLength(2)
      expect(w.get('#alpha .badge').text()).toBe('v1.0')
      expect(w.get('#beta .license').text()).toBe('Licence not specified')
      expect(w.findAll('#alpha .keyword').map((k) => k.text())).toStrictEqual(['rna'])

      await w.get('#search').setValue('bulk rna')

      expect(w.get('.count').text()).toBe('1 of 2 skills')
      expect(w.get('#beta').attributes()).toHaveProperty('hidden')

      await w.get('#search').setValue('nothing-matches')

      expect(w.get('#empty').attributes()).not.toHaveProperty('hidden')
      expect(w.get('a[href$="directory.json"]').attributes('href')).toBe('/preview/skills/directory.json')
    })
  })

  describe('benchmarks.html', () => {
    it('renders the run, the totals and one row per skill with its pill and bar', () => {
      expect.hasAssertions()

      const w = mount(BenchmarksPage)

      expect(w.get('.summary-headline').text()).toBe('9 / 20 tests passing (45.0%)')
      expect(w.get('.summary-rest').text()).toContain('3 of 111 skills audited')

      const rows = w.findAll('tbody tr')

      expect(rows).toHaveLength(3)
      expect(rows[0]?.findAll('.finding-tag').map((f) => f.text())).toStrictEqual(['x (2)', 'y'])
      expect(rows[0]?.get('rect').attributes('width')).toBe('90%')
      expect(rows[1]?.get('.pill-status').classes()).toContain('status-regressed')
      expect(rows[2]?.get('.pill-status').text()).toBe('Infra')
      expect(rows[2]?.get('.rate-cell').classes()).toContain('tone-muted')
    })
  })

  describe('marketplace.html', () => {
    it('sorts by a header, filters by readiness and search, and opens a checklist', async () => {
      expect.hasAssertions()

      const w = mount(MarketplacePage, { attachTo: document.body })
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

  describe('landing page', () => {
    it('fills in the live numbers and opens, closes and refocuses the menu', async () => {
      expect.hasAssertions()

      let wide: ((event: MediaQueryListEvent) => void) | undefined
      vi.stubGlobal('matchMedia', () => ({
        addEventListener: (_type: string, listener: (event: MediaQueryListEvent) => void) => {
          wide = listener
        },
        removeEventListener: vi.fn<() => void>(),
      }))
      const w = mount(LandingPage, { attachTo: document.body })

      expect(w.get('.hero-badge').text()).toContain('1,175 stars · 111 skills · 76 contributors · 7,087 tests')
      expect(w.text()).toContain('+ 106 more skills')

      const toggle = w.get('.nav-toggle')

      await toggle.trigger('click')

      expect(w.get('nav').attributes('data-open')).toBe('true')

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
      await nextTick()

      expect(w.get('nav').attributes()).not.toHaveProperty('data-open')
      expect(document.activeElement).toBe(toggle.element)

      // Each link closes the menu (one after another: they share the menu).
      const closes: boolean[] = []
      for (const link of w.findAll('#nav-links a')) {
        // oxlint-disable-next-line no-await-in-loop -- the links share one menu, so they are clicked in turn
        await toggle.trigger('click')
        // oxlint-disable-next-line no-await-in-loop -- as above
        await link.trigger('click')
        closes.push(w.get('nav').attributes('data-open') === undefined)
      }

      expect(closes).toStrictEqual(Array.from({ length: closes.length }, () => true))

      await toggle.trigger('click')
      wide?.({ matches: false } as MediaQueryListEvent)
      await nextTick()

      expect(w.get('nav').attributes('data-open')).toBe('true')

      wide?.({ matches: true } as MediaQueryListEvent)
      await nextTick()

      expect(w.get('nav').attributes()).not.toHaveProperty('data-open')

      w.unmount()
      vi.unstubAllGlobals()
    })
  })

  describe('root pages and axe-core', () => {
    it.each([
      ['skills', SkillsPage],
      ['benchmarks', BenchmarksPage],
      ['marketplace', MarketplacePage],
      ['404', NotFoundPage],
    ])('%s has no axe-core violations', async (_name, component) => {
      expect.hasAssertions()

      const w = mount(component, { attachTo: document.body })
      // Contrast needs real layout; the browser audit checks it on the built site.
      const result = await axe.run(w.element as Element, { rules: { 'color-contrast': { enabled: false } } })

      expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toStrictEqual([])

      w.unmount()
    })
  })
})
