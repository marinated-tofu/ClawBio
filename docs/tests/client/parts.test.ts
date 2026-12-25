// The scripts that come with one component: the slide decks, a colour to copy and an easing curve.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { forget, get, load, press } from './page.ts'

/** The slide that is shown, as the counter and the slides have it. */
const at = (): string => {
  const shown = [...document.querySelectorAll('.slide')].findIndex((slide) => slide.classList.contains('active'))
  return `${String(shown + 1)}, ${get('.counter').textContent}`
}
const swipe = (from: number, to: number): void => {
  document.dispatchEvent(Object.assign(new Event('touchstart'), { touches: [{ clientX: from }] }))
  document.dispatchEvent(Object.assign(new Event('touchend'), { changedTouches: [{ clientX: to }] }))
}

describe('a slide deck', () => {
  afterEach(forget)

  const DECK = `<div class="cb-deck"><svg class="progress"><rect></rect></svg><div class="counter"></div>
    ${'<section class="slide"></section>'.repeat(5)}
    <div class="controls"><button disabled></button><button></button></div></div>`

  it('moves with its buttons, the keys and a swipe, and stays within the deck', async () => {
    expect.hasAssertions()

    await load(DECK, 'slide-deck')
    const [previous, next] = document.querySelectorAll('button')
    next?.click()
    press(' ')
    press('ArrowRight')

    expect(at()).toBe('4, 4 / 5')

    press('End')
    press('ArrowRight')

    expect(at()).toBe('5, 5 / 5')
    expect([previous?.disabled, next?.disabled]).toStrictEqual([false, true])
    expect(document.querySelector('rect')?.getAttribute('width')).toBe('100%')

    previous?.click()
    press('ArrowLeft')
    press('x')

    expect(at()).toBe('3, 3 / 5')

    press('Home')
    swipe(300, 100)
    swipe(300, 100)
    swipe(100, 300)
    swipe(100, 120)

    expect(at()).toBe('2, 2 / 5')
  })

  it("leaves the browser's shortcuts and a focused button's Space alone", async () => {
    expect.hasAssertions()

    await load(DECK, 'slide-deck')

    expect(press('ArrowLeft', { altKey: true })).toBe(true)
    expect(press('Home', { ctrlKey: true })).toBe(true)
    expect(press('ArrowLeft', { metaKey: true })).toBe(true)
    expect(press(' ', {}, get('button'))).toBe(true)
    expect(press('ArrowRight', {}, get('button'))).toBe(false)
  })

  it('leaves the keys pressed in the search to it', async () => {
    expect.hasAssertions()

    await load(`${DECK}<dialog><input></dialog>`, 'slide-deck')

    expect(press(' ', {}, get('input'))).toBe(true)
    expect(press('Home', {}, get('input'))).toBe(true)
  })
})

describe('a colour of the design system', () => {
  afterEach(forget)

  const COLOUR = '<button data-copies value="#000"></button><output></output>'

  it('is copied, and says so for a moment', async () => {
    expect.hasAssertions()

    vi.useFakeTimers()
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue()
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    await load(COLOUR, 'design-token')
    get('button').click()
    await vi.advanceTimersByTimeAsync(10)

    expect(writeText).toHaveBeenCalledExactlyOnceWith('#000')
    expect(get('output').textContent).toBe('Copied')

    await vi.advanceTimersByTimeAsync(1400)

    expect(get('output').textContent).toBe('')
  })

  it('says nothing when the browser refuses', async () => {
    expect.hasAssertions()

    const writeText = vi.fn<() => Promise<void>>().mockRejectedValue(new Error('no'))
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    await load(COLOUR, 'design-token')
    get('button').click()
    await vi.waitFor(() => {
      expect(writeText).toHaveBeenCalledExactlyOnceWith('#000')
    })

    expect(get('output').textContent).toBe('')
  })
})

describe('an easing curve', () => {
  afterEach(forget)

  it.each([
    [false, 600],
    [true, 0],
  ])('sends its square across and back (reduced motion: %s)', async (matches, duration) => {
    expect.hasAssertions()

    vi.stubGlobal('matchMedia', () => ({ matches }))
    const animate = vi.fn<Element['animate']>()
    Element.prototype.animate = animate
    await load('<button data-ease value="ease-in"><i></i></button>', 'ease-curve')
    get('button').click()
    get('button').click()

    expect(animate.mock.calls.map(([frames]) => frames)).toStrictEqual([
      { insetInlineStart: ['0%', '70%'] },
      { insetInlineStart: ['70%', '0%'] },
    ])
    expect(animate.mock.calls[0]?.[1]).toMatchObject({ duration, easing: 'ease-in' })
  })
})
