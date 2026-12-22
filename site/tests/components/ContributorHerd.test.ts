// Component test for ContributorHerd: the pen of pixel rexes, one per contributor.
import { mount } from '@vue/test-utils'
import type { VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import ContributorHerd from '../../.vitepress/theme/components/ContributorHerd.vue'
import type { Guest } from '../../.vitepress/theme/components/community/guest.ts'
import { DINOS } from '../../.vitepress/theme/components/community/dinos.ts'
import { browser, violations } from './browser.ts'

const people = [
  { login: 'ada', url: 'https://github.com/ada', commits: 1200, role: 'Lead maintainer' },
  { login: 'grace', url: 'https://github.com/grace', commits: 25 },
  { login: 'tu', url: 'https://github.com/tu', commits: 1 },
]
const labels = {
  hint: 'Choose a rex',
  rex: '{name}, commits: {count}',
  profile: 'GitHub profile',
  eaten: 'Eaten by',
  feed: 'Drop a DNA snack',
  meet: 'Meet a rex',
}
const guest = (name: string): { guest: Guest } => ({ guest: { name, dino: DINOS[0], ink: 'rose' } })
const herd = (): VueWrapper => mount(ContributorHerd, { props: { people, labels }, attachTo: document.body })
const size = (): void => {
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(800)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(400)
}

describe('contributor herd', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('has one rex per contributor, bigger with more commits, that says who it is', async () => {
    expect.hasAssertions()

    browser()
    const w = herd()
    const rexes = w.findAll('.walker')

    expect(rexes.map((r) => r.attributes('data-name'))).toStrictEqual(['ada', 'grace', 'tu'])
    expect(rexes.map((r) => r.classes().find((c) => c.startsWith('size-')))).toStrictEqual([
      'size-5',
      'size-3',
      'size-0',
    ])
    expect(w.get('.bar p').text()).toBe('Choose a rex')

    await rexes[0]?.trigger('click')

    expect(w.get('.bar p').text()).toContain('Lead maintainer')
    expect(w.get('.bar p').text()).toContain('ada, commits: 1,200')
    expect(w.get('.bar a').attributes('href')).toBe('https://github.com/ada')

    await w.get('.buttons button').trigger('click')

    expect(w.get('.bar p').text()).toContain('grace, commits: 25')
    expect(w.findAll('.walker.met')).toHaveLength(1)
  })

  it('walks, and the first to reach a snack eats it', async () => {
    expect.hasAssertions()

    size()
    const page = browser()
    const w = herd()
    page.show(true)
    page.run(12_000)
    page.resize()
    const [first] = w.findAll('.walker')
    await first?.trigger('pointerover')
    await w.get('.ground').trigger('pointerover')
    await first?.trigger('pointerover')
    await w.get('.pen').trigger('pointerleave')
    await w.findAll('.buttons button')[1]?.trigger('click')

    expect(w.get('.snack').attributes('hidden')).toBeUndefined()

    page.run(12_000)
    await nextTick()

    expect(w.get('.bar p').text()).toContain('Eaten by')
    expect(w.get('.snack').attributes('hidden')).toBeDefined()

    w.unmount()
  })

  it('takes a snack where the ground is clicked, eaten at once under reduced motion', async () => {
    expect.hasAssertions()

    size()
    const page = browser({ still: true })
    const w = herd()
    page.show(true)
    await w.get('.ground').trigger('click', { clientX: 300, clientY: 300 })

    expect(w.get('.bar p').text()).toContain('Eaten by')
    expect(page.animated()).toBe(0)
  })

  it('keeps clear of the words over it, and takes in a rex the visitor hatched', async () => {
    expect.hasAssertions()

    size()
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(120)
    vi.spyOn(HTMLElement.prototype, 'offsetWidth', 'get').mockReturnValue(100)
    const page = browser({ still: true })
    const w = mount(ContributorHerd, {
      props: { people, labels: { ...labels, guest: '{name} the {kind}, yours' } },
      slots: { default: 'Every rex is a person' },
      attachTo: document.body,
    })
    page.show(true)
    page.resize()

    expect(w.classes()).toContain('tall')
    expect(w.get('.words').text()).toBe('Every rex is a person')

    await w.setProps(guest('Mo'))
    await nextTick()
    await w.setProps(guest('Bo'))
    await nextTick()
    await w.get('.ink-rose').trigger('click')

    expect(w.findAll('.walker')).toHaveLength(4)
    expect(w.get('.bar p').text()).toBe('Bo the T. rex, yours')

    await w.get('.buttons button').trigger('click')

    expect(w.get('.bar p').text()).toContain('ada')

    await w.get('.ground').trigger('click', { clientX: 300, clientY: 10 })

    expect(w.get('.bar p').text()).toContain('Eaten by')
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    browser()

    await expect(violations(herd())).resolves.toStrictEqual([])
  })
})
