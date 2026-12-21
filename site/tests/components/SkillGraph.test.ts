// Component test for SkillGraph: the catalogue's map of skills, its card, its themes and dragging.
import { mount } from '@vue/test-utils'
import type { VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import SkillGraph from '../../.vitepress/theme/components/SkillGraph.vue'
import { browser, violations } from './browser.ts'

vi.mock('vitepress', () => ({ withBase: (p: string) => `/preview${p}` }))

const skills = [
  { name: 'a', title: 'Skill A', theme: 'medicines', description: 'Does A', links: ['b', 'gone'] },
  { name: 'b', title: 'Skill B', theme: 'medicines', description: 'Does B' },
  { name: 'c', title: 'Skill C', theme: 'risk', description: 'Does C' },
]
const themes = [
  { id: 'medicines', name: 'Medicines' },
  { id: 'risk', name: 'Risk' },
]
const labels = { graph: 'Map of skills', replay: 'Replay', close: 'Close', works: 'Works with', open: 'Open' }
const graph = (): VueWrapper => mount(SkillGraph, { props: { skills, themes, labels }, attachTo: document.body })
const point = (type: string, x: number, y = 0): void => {
  dispatchEvent(new PointerEvent(type, { clientX: x, clientY: y }))
}
const places = (w: VueWrapper): (string | undefined)[] => w.findAll('circle').map((c) => c.attributes('cx'))

describe('skill graph', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('draws a dot per skill and a line per known link, and spreads them out when seen', async () => {
    expect.hasAssertions()

    const page = browser()
    const w = graph()

    expect(w.findAll('circle')).toHaveLength(3)
    expect(w.findAll('line')).toHaveLength(1)

    const settled = places(w)
    page.show(true)
    await nextTick()

    expect(places(w)).not.toStrictEqual(settled)

    page.run(20_000)
    await nextTick()

    expect(places(w)).toStrictEqual(settled)

    w.unmount()
  })

  it('shows a chosen skill, its neighbours and the way to its page', async () => {
    expect.hasAssertions()

    browser({ still: true })
    const w = graph()
    await w.findAll('circle')[0]?.trigger('pointerdown')
    point('pointerup', 0)
    await nextTick()

    expect(w.get('.card').text()).toContain('Does A')
    expect(w.get('.card .theme').text()).toBe('Medicines')
    expect(w.get('.card a').attributes('href')).toBe('/preview/docs/skills/a')
    expect(w.findAll('circle.lit')).toHaveLength(2)

    await w.get('.near button').trigger('click')

    expect(w.get('.card').text()).toContain('Does B')

    await w.get('.close').trigger('click')

    expect(w.find('.card').exists()).toBe(false)
  })

  it('picks out a theme', async () => {
    expect.hasAssertions()

    browser({ still: true })
    const w = graph()
    const [first] = w.findAll('.legend button')
    await first?.trigger('click')

    expect(first?.attributes('aria-pressed')).toBe('true')
    expect(w.findAll('circle.lit')).toHaveLength(2)

    await first?.trigger('click')

    expect(w.findAll('circle.lit')).toHaveLength(0)
  })

  it('drags a dot without choosing it', async () => {
    expect.hasAssertions()

    const page = browser({ still: true })
    const w = graph()
    w.get('svg').element.getBoundingClientRect = () => new DOMRect(0, 0, 1000, 600)
    page.show(true)
    await w.findAll('circle')[2]?.trigger('pointerdown', { clientX: 0, clientY: 0 })
    point('pointermove', 2)
    point('pointermove', 700, 200)
    page.run(50)
    await nextTick()

    expect(places(w)[2]).toBe('700')

    point('pointerup', 700, 200)
    page.run(500)
    await nextTick()

    expect(w.find('.card').exists()).toBe(false)
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    browser({ still: true })

    await expect(violations(graph())).resolves.toStrictEqual([])
  })
})
