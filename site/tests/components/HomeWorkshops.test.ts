// Component tests for the workshop pages of clawbio.ai (.vitepress/theme/home): the slide decks'
// keys, buttons and swipes, and the workshop guides' shared layout.
import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import DeckGwas from '../../.vitepress/theme/home/pages/DeckGwas.vue'
import Workshop30xWgs from '../../.vitepress/theme/home/pages/Workshop30xWgs.vue'

vi.mock('vitepress', () => ({
  withBase: (path: string) => `/preview${path}`,
}))

/** A touch event at x, as the deck reads it. */
const touch = (type: string, x: number): void => {
  const event = new Event(type) as Event & { touches: { clientX: number }[]; changedTouches: { clientX: number }[] }
  event.touches = [{ clientX: x }]
  event.changedTouches = [{ clientX: x }]
  document.dispatchEvent(event)
}

describe('workshop pages', () => {
  afterEach(() => {
    document.body.innerHTML = ''
  })

  describe('slide decks', () => {
    it('moves with the buttons, the keys and a swipe, and keeps within the deck', async () => {
      expect.hasAssertions()

      const w = mount(DeckGwas, { attachTo: document.body })
      const slides = w.findAll('.slide')

      expect(w.get('.counter').text()).toBe(`1 / ${String(slides.length)}`)
      expect(w.findAll('.controls button')[0]?.attributes()).toHaveProperty('disabled')

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }))
      document.dispatchEvent(new KeyboardEvent('keydown', { key: ' ' }))
      await nextTick()

      expect(w.get('.counter').text()).toBe(`3 / ${String(slides.length)}`)
      expect(slides[2]?.classes()).toContain('active')

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'End' }))
      await nextTick()

      expect(w.findAll('.controls button')[1]?.attributes()).toHaveProperty('disabled')
      expect(w.get('.progress rect').attributes('width')).toBe('100%')

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft' }))
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'x' }))
      await w.findAll('.controls button')[0]?.trigger('click')

      expect(w.get('.counter').text()).toBe(`${String(slides.length - 2)} / ${String(slides.length)}`)

      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Home' }))
      touch('touchstart', 300)
      touch('touchend', 100)
      await nextTick()

      expect(w.get('.counter').text()).toBe(`2 / ${String(slides.length)}`)

      touch('touchstart', 100)
      touch('touchend', 120)
      await w.findAll('.controls button')[1]?.trigger('click')

      expect(w.get('.counter').text()).toBe(`3 / ${String(slides.length)}`)

      w.unmount()
    })
  })

  describe('workshop guides', () => {
    it('render their nav, links, setup step and numbered take-home messages', () => {
      const w = mount(Workshop30xWgs)

      expect(w.findAll('.nav-links a').map((a) => a.attributes('href'))).toContain('#materials')
      expect(w.get('.nav-logo').attributes('href')).toBe('/preview/')
      expect(w.findAll('#materials .data-table tbody tr')).toHaveLength(7)
      expect(w.get('.data-table a[href^="/preview/"]').text()).toBe('Previous workshop')
      expect(w.findAll('#walkthrough .code-block')[0]?.findAll('.out')).toHaveLength(3)
      expect(w.findAll('#walkthrough .code-block')[0]?.findAll('br')).toHaveLength(2)
      expect(w.findAll('#takeaways .card > span').map((n) => n.text())).toStrictEqual(['1', '2', '3', '4', '5', '6'])
      expect(w.findAll('.stats-row')[1]?.text()).toContain('Het/Hom')

      w.unmount()
    })
  })

  it('workshop-30x-wgs has no axe-core violations', async () => {
    expect.hasAssertions()

    const w = mount(Workshop30xWgs, { attachTo: document.body })
    // Contrast needs real layout; the browser audit checks it on the built site.
    const result = await axe.run(w.element as Element, { rules: { 'color-contrast': { enabled: false } } })

    expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toStrictEqual([])

    w.unmount()
  })
})
