// Component test for BenchHero: the benchmark run as a rex of one square per test.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BenchHero from '../../.vitepress/theme/components/BenchHero.vue'
import { rexCells } from '../../.vitepress/theme/components/benchmarks/rex-cells.ts'
import { violations } from './browser.ts'

const rows = [
  { name: 'small', pass: 0, total: 2 },
  { name: 'large', pass: 3, total: 4 },
]
const labels = { summary: '3 of 6 tests pass', passed: 'Passed', failed: 'Failed', list: 'Results per skill' }

describe('benchmark hero', () => {
  it('draws a square per test, the failed ones hollow, the largest skill first', () => {
    const w = mount(BenchHero, { props: { rows, labels } })

    expect(w.findAll('rect')).toHaveLength(6)
    expect(w.findAll('rect.failed')).toHaveLength(3)
    expect(w.findAll('strong').map((c) => c.text())).toStrictEqual(['3 / 4', '0 / 2'])
    expect(w.get('[role=img]').attributes('aria-label')).toBe('3 of 6 tests pass')
  })

  it('picks out the tests of the skill chosen or pointed at', async () => {
    expect.hasAssertions()

    const w = mount(BenchHero, { props: { rows, labels } })
    const [large, small] = w.findAll('button')

    await large?.trigger('click')

    expect(large?.attributes('aria-pressed')).toBe('true')
    expect(w.findAll('.faint')).toHaveLength(2)

    await small?.trigger('pointerenter')

    expect(w.findAll('.faint')).toHaveLength(4)

    await small?.trigger('pointerleave')
    await large?.trigger('click')

    expect(w.findAll('.faint')).toHaveLength(0)
  })

  it.each([1, 100, 182, 183, 260, 500])('has a square of its own for each of %i tests', (total) => {
    const { cells } = rexCells(total)

    expect(new Set(cells.map((c) => `${String(c.x)},${String(c.y)}`)).size).toBe(total)
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    await expect(
      violations(mount(BenchHero, { props: { rows, labels }, attachTo: document.body })),
    ).resolves.toStrictEqual([])
  })
})
