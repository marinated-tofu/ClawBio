// Component test for SparkLine: its line, its last point and its name.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import SparkLine from '../../.vitepress/theme/components/SparkLine.vue'

describe('spark line', () => {
  it('draws the trend, with a square on the last value', () => {
    const w = mount(SparkLine, { props: { title: 'Runs, rising', values: [10, 1234, 600] } })

    expect(w.attributes('aria-label')).toBe('Runs, rising')
    expect(w.get('path').attributes('d')).toBe('M4.0 20.0L48.0 4.0L92.0 12.3')
    expect(w.get('rect').attributes('x')).toBe('88')
  })
})
