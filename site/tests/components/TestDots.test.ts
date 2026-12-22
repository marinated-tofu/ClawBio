// Component test for TestDots: the benchmark run as a dot per test.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TestDots from '../../.vitepress/theme/components/TestDots.vue'
import { violations } from './browser.ts'

const rows = [
  { name: 'small', pass: 0, total: 2 },
  { name: 'large', pass: 3, total: 4 },
]
const labels = { summary: '3 of 6 tests pass', passed: 'Passed', failed: 'Failed' }

describe('test dots', () => {
  it('draws a dot per test, the failed ones as rings, the largest skill first', () => {
    const w = mount(TestDots, { props: { rows, labels } })

    expect(w.findAll('.name').map((n) => n.text())).toStrictEqual(['large', 'small'])
    expect(w.findAll('.dots i')).toHaveLength(6)
    expect(w.findAll('.dots .failed')).toHaveLength(3)
    expect(w.findAll('.count').map((c) => c.text())).toStrictEqual(['3 / 4', '0 / 2'])
    expect(w.get('[role=img]').attributes('aria-label')).toBe('3 of 6 tests pass')
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    await expect(
      violations(mount(TestDots, { props: { rows, labels }, attachTo: document.body })),
    ).resolves.toStrictEqual([])
  })
})
