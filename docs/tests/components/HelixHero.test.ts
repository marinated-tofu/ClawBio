// Component test for HelixHero: the landing page's first screen and its helix.
import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import HelixHero from '../../.vitepress/theme/components/HelixHero.vue'
import { browser, violations } from './browser.ts'

const slots = { default: '<h1>Title</h1>' }

describe('helix hero', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('draws the helix while it is on the screen and stops with the page', () => {
    const page = browser()
    const fillText = vi.fn<() => void>()
    const pen = { fillText, clearRect: vi.fn<() => void>(), setTransform: vi.fn<() => void>() }
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(pen as never)
    // The stage fills the window; the words take a corner of it, which the helix leaves calm.
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 60, 20))
    vi.spyOn(HTMLDivElement.prototype, 'getBoundingClientRect')
      .mockReturnValueOnce(new DOMRect(0, 0, 900, 700))
      .mockReturnValue(new DOMRect(0, 0, 60, 20))
    const w = mount(HelixHero, { slots, attachTo: document.body })
    page.show(true)
    w.get('.hero').element.dispatchEvent(
      new PointerEvent('pointermove', { clientX: 450, clientY: 350, pointerType: 'mouse' }),
    )
    page.run(400)
    w.get('.hero').element.dispatchEvent(new PointerEvent('pointerleave'))
    page.run(400)

    expect(fillText.mock.calls.length).toBeGreaterThan(100)

    page.show(false)
    fillText.mockClear()
    page.run(400)

    expect(fillText).not.toHaveBeenCalled()

    w.unmount()
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    browser()
    const w = mount(HelixHero, { slots, attachTo: document.body })
    vi.useRealTimers()

    await expect(violations(w)).resolves.toStrictEqual([])
  })
})
