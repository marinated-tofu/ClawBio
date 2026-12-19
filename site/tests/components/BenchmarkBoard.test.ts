// Component test for the benchmark leaderboard (benchmarks/index.md).
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { describe, expect, it, vi } from 'vitest'
import BenchmarkBoard from '../../.vitepress/theme/components/BenchmarkBoard.vue'

vi.mock('../../.vitepress/generated/leaderboard.json', () => ({
  default: {
    meta: [
      { label: 'Skills tested', value: '2', href: '' },
      { label: 'Source', value: 'bench', href: 'https://example.org/bench' },
    ],
    headline: '1 of 2 skills pass',
    summary: 'Run nightly.',
    rows: [
      { skill: 'pharmgx-reporter', pass: '10 / 10', rate: '100%', findings: [], status: 'Pass', tone: 'clear' },
      { skill: 'rnaseq-de', pass: '7 / 10', rate: '70%', findings: ['wrong units'], status: 'Fail', tone: 'p0' },
    ],
  },
}))

describe('benchmarkBoard', () => {
  it('renders the meta cards, summary and one row per skill', () => {
    const w = mount(BenchmarkBoard)

    expect(w.findAll('.meta-card')).toHaveLength(2)
    expect(w.get('.meta-card a').attributes('href')).toBe('https://example.org/bench')
    expect(w.get('.summary-headline').text()).toBe('1 of 2 skills pass')

    const rows = w.findAll('tbody tr')

    expect(rows.map((r) => r.get('th').text())).toStrictEqual(['pharmgx-reporter', 'rnaseq-de'])
    expect(rows[0]?.text()).toContain('none')
    expect(rows[1]?.get('.finding-tag').text()).toBe('wrong units')
    expect(rows[1]?.get('.pill-status').classes()).toContain('status-p0')
  })

  it('has a keyboard-scrollable table region and no axe-core violations', async () => {
    expect.hasAssertions()

    const w = mount(BenchmarkBoard, { attachTo: document.body })

    expect(w.get('.table-wrap').attributes()).toMatchObject({ tabindex: '0', role: 'region' })

    // Contrast needs real layout; the browser audit checks it on the built site.
    const result = await axe.run(w.element as Element, { rules: { 'color-contrast': { enabled: false } } })

    expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toStrictEqual([])

    w.unmount()
  })
})
