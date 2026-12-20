// Component tests for the root pages of clawbio.ai (.vitepress/theme/home/pages): the page shells
// around their Markdown (home/*.md, a stub here), the landing page's live numbers and its menu.
// The live parts the Markdown places are in HomeData.test.ts.
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { benchDate, benchRows, n, passing } from '../../.vitepress/theme/home/facts.ts'
import BenchmarksPage from '../../.vitepress/theme/home/pages/BenchmarksPage.vue'
import DefinitionsPage from '../../.vitepress/theme/home/pages/DefinitionsPage.vue'
import LandingPage from '../../.vitepress/theme/home/pages/LandingPage.vue'
import MarketplacePage from '../../.vitepress/theme/home/pages/MarketplacePage.vue'
import NotFoundPage from '../../.vitepress/theme/home/pages/NotFoundPage.vue'

const frontmatter = { value: { page: 'landing' } }
const page = { value: { isNotFound: false } }
vi.mock('vitepress', async () => {
  const { defineComponent: define, h: render } = await import('vue')
  return {
    withBase: (path: string) => `/preview${path}`,
    useData: () => ({ frontmatter, page }),
    // The page's Markdown, which the page shells place.
    Content: define({ render: () => render('main', { id: 'content' }, 'Markdown') }),
  }
})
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

  describe('landing page', () => {
    it('reads the live numbers its Markdown shows', () => {
      expect(n).toStrictEqual({
        stars: '1,175',
        forks: '293',
        contributors: '76',
        skills: '111',
        demo: '103',
        cli: '104',
        tests: '7,087',
        moreSkills: '106',
      })
      expect(passing).toStrictEqual({ pass: 9, total: 20, rate: '45.0' })
      expect(benchRows).toBe(3)
      expect(benchDate).toBe('26 Jul 2026')
    })

    it('opens, closes and refocuses the menu', async () => {
      expect.hasAssertions()

      let wide: ((event: MediaQueryListEvent) => void) | undefined
      vi.stubGlobal('matchMedia', () => ({
        addEventListener: (_type: string, listener: (event: MediaQueryListEvent) => void) => {
          wide = listener
        },
        removeEventListener: vi.fn<() => void>(),
      }))
      const w = mount(LandingPage, { attachTo: document.body })

      expect(w.get('main#content').text()).toBe('Markdown')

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
      ['benchmarks', BenchmarksPage],
      ['marketplace', MarketplacePage],
      ['definitions', DefinitionsPage],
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
