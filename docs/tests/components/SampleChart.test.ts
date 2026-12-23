// Component test for SampleChart: the area, the columns and the sparkline, and what the pointer does.
import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SampleChart from '../../.vitepress/theme/components/SampleChart.vue'
import { browser, violations } from './browser.ts'
import type { Browser } from './browser.ts'

const points = [
  { label: 'Mon', value: 10 },
  { label: 'Tue', value: 1234 },
  { label: 'Wed', value: 600 },
]
const chart = (kind: 'area' | 'column' | 'spark', target = 0): ReturnType<typeof mount> =>
  mount(SampleChart, { props: { kind, title: 'Runs', points, target }, attachTo: document.body })
let b: Browser

describe('sample chart', () => {
  beforeEach(() => {
    b = browser()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('reads out the point under the pointer', async () => {
    expect.hasAssertions()

    const w = chart('area', 400)

    expect(w.find('figcaption').text()).toBe('Runs')
    expect(w.text()).toContain('Target 400')

    await w.find('svg').trigger('pointermove', { clientX: 330 })

    expect(w.find('figcaption').text()).toContain('Tue 1,234')
    expect(w.find('.cross').exists()).toBe(true)

    await w.find('svg').trigger('pointerleave')

    expect(w.find('.cross').exists()).toBe(false)
  })

  it('dims the columns that are not under the pointer', async () => {
    expect.hasAssertions()

    const w = chart('column')

    expect(w.findAll('.dim')).toHaveLength(0)

    await w.find('svg').trigger('pointermove', { clientX: 5000 })

    expect(w.findAll('g').map((g) => g.classes('dim'))).toStrictEqual([true, true, false])
  })

  it('redraws to its width, with names on two lines when they are close', async () => {
    expect.hasAssertions()

    const w = chart('column')
    const names = (): (string | undefined)[] => w.findAll('g text:last-child').map((t) => t.attributes('y'))

    expect(names()).toStrictEqual(['180', '180', '180'])

    vi.spyOn(Element.prototype, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 240, 200))
    b.resize()
    await w.vm.$nextTick()

    expect(w.find('svg').attributes('viewBox')).toBe('0 0 240 200')
    expect(names()).toStrictEqual(['180', '194', '180'])

    w.unmount()
  })

  it('has its numbers as a table', async () => {
    expect.hasAssertions()

    const w = chart('area')

    expect(w.findAll('tr').map((r) => r.text())).toStrictEqual(['Mon10', 'Tue1,234', 'Wed600'])
    await expect(violations(w)).resolves.toStrictEqual([])
  })

  it('draws a sparkline alone', () => {
    const w = chart('spark')

    expect(w.find('figure').exists()).toBe(false)
    expect(w.attributes('aria-label')).toBe('Runs')
    expect(w.find('path').attributes('d')).toBe('M4.0 20.0L48.0 4.0L92.0 12.3')
  })
})
