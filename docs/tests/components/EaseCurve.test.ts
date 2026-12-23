// Component test for EaseCurve: the square's journey, with and without reduced motion.
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import EaseCurve from '../../.vitepress/theme/components/EaseCurve.vue'
import { browser } from './browser.ts'

describe('ease curve', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it.each([
    [false, 600],
    [true, 0],
  ])('goes across and back (reduced motion: %s)', async (still, duration) => {
    expect.hasAssertions()

    browser({ still })
    const animate = vi.spyOn(Element.prototype, 'animate')
    const w = mount(EaseCurve, { props: { name: 'exit', curve: [0.42, 0, 1, 1] } })
    await w.trigger('click')
    await w.trigger('click')

    expect(animate.mock.calls.map(([frames]) => frames)).toStrictEqual([
      { insetInlineStart: ['0%', '70%'] },
      { insetInlineStart: ['70%', '0%'] },
    ])
    expect(animate.mock.calls[0]?.[1]).toMatchObject({ duration, easing: 'cubic-bezier(0.42, 0, 1, 1)' })
  })
})
