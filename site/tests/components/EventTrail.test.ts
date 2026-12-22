// Component test for EventTrail: a year of events, walked by a rex on a map.
import { mount } from '@vue/test-utils'
import type { VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import EventTrail from '../../.vitepress/theme/components/EventTrail.vue'
import type { Stop } from '../../.vitepress/theme/components/EventTrail.vue'
import { CITIES, along, roads } from '../../.vitepress/theme/components/community/map.ts'
import { browser, violations } from './browser.ts'

vi.mock('vitepress', () => ({ withBase: (path: string) => `/base${path}` }))

const stops: [Stop, ...Stop[]] = [
  {
    date: '1 Mar 2026',
    short: 'First',
    title: 'The first',
    venue: 'A hall',
    text: 'It began.',
    place: 'London',
    figure: '70 people',
    image: '/docs/a.webp',
    links: [
      { text: 'Slides', href: '/docs/presentations/a/index.html' },
      { text: 'Recap', href: '/docs/recap' },
    ],
  },
  { date: '2 Apr 2026', short: 'Call', title: 'The call', venue: 'Online', text: 'We spoke.', links: [] },
  {
    date: '3 May 2026',
    short: 'Third',
    title: 'The third',
    venue: 'A lab',
    text: 'It went on.',
    place: 'Cambridge',
    links: [{ text: 'Luma', href: 'https://luma.com/x' }],
  },
]
const labels = { play: 'Play', pause: 'Pause', online: 'Online', map: 'A map', list: 'Events' }
const trail = (): VueWrapper => mount(EventTrail, { props: { stops, labels }, attachTo: document.body })
const at = (city: keyof typeof CITIES): string => `translate(${String(CITIES[city].x)} ${String(CITIES[city].y)})`

describe('event trail', () => {
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('starts at the first event, with its links opening where they would in Markdown', () => {
    expect.hasAssertions()

    browser()
    const w = trail()
    const [slides, recap] = w.findAll('.links a')

    expect(w.get('.stop h3').text()).toBe('The first')
    expect(w.get('.stop img').attributes('src')).toBe('/base/docs/a.webp')
    expect(w.get('.figure').text()).toBe('70 people')
    expect(w.get('.city.on').text()).toBe('London')
    expect(w.get('.trek').attributes('transform')).toBe(at('London'))
    expect(slides?.attributes()).toMatchObject({ target: '_blank', rel: 'noopener' })
    expect(recap?.attributes()).toStrictEqual(expect.objectContaining({ href: '/base/docs/recap' }))
    expect(recap?.attributes('target')).toBeUndefined()
  })

  it('stays put for an online event, then walks to the next city', async () => {
    expect.hasAssertions()

    const page = browser()
    const w = trail()
    const buttons = w.findAll('.stops button')
    await buttons[1]?.trigger('click')

    expect(w.get('.online').text()).toBe('Online')
    expect(w.find('.city.on').exists()).toBe(false)
    expect(w.get('.trek').attributes('transform')).toBe(at('London'))

    await buttons[2]?.trigger('click')
    page.run(500)
    await nextTick()

    expect(w.get('.trek').attributes('transform')).toContain('scale(-1 1)')

    page.run(1000)
    await nextTick()

    expect(w.get('.trek').attributes('transform')).toContain(at('Cambridge'))
    expect(buttons.map((b) => b.attributes('aria-pressed'))).toStrictEqual(['false', 'false', 'true'])
  })

  it('plays the year to its end, and stops when asked', async () => {
    expect.hasAssertions()

    vi.useFakeTimers()
    browser({ still: true })
    const w = trail()
    const play = w.get('.play')
    await play.trigger('click')

    expect(play.text()).toBe('Pause')

    await vi.advanceTimersByTimeAsync(2800 * 2)

    expect(w.get('.stop h3').text()).toBe('The third')
    expect(w.get('.trek').attributes('transform')).toBe(at('Cambridge'))

    await vi.advanceTimersByTimeAsync(2800)

    expect(play.text()).toBe('Play')

    await play.trigger('click')
    await play.trigger('click')
    await vi.advanceTimersByTimeAsync(10_000)

    expect(play.text()).toBe('Play')
    expect(w.get('.stop h3').text()).toBe('The first')

    w.unmount()
  })

  it('draws one road between two cities, and walks it from end to end', () => {
    expect.hasAssertions()

    expect(roads(['London', 'London', 'Madrid', 'London', 'Doha'])).toHaveLength(2)
    expect(along('London', 'Doha', 0)).toStrictEqual({ x: CITIES.London.x, y: CITIES.London.y })
    expect(along('London', 'Doha', 1)).toStrictEqual({ x: CITIES.Doha.x, y: CITIES.Doha.y })
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    browser()

    await expect(violations(trail())).resolves.toStrictEqual([])
  })
})
