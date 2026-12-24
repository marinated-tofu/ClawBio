// Component test for HatchRex: an egg, its form, and what the browser remembers.
import { mount } from '@vue/test-utils'
import type { VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import HatchRex from '../../.vitepress/theme/components/HatchRex.vue'
import { DINOS } from '../../.vitepress/theme/components/community/dinos.ts'
import { visitor } from '../../.vitepress/theme/components/community/guest.ts'
import { browser, violations } from './browser.ts'

const labels = {
  name: 'Your name',
  placeholder: 'Ada',
  species: 'Species',
  colour: 'Colour',
  colours: { green: 'Green', amber: 'Amber', rose: 'Rose', blue: 'Blue', violet: 'Violet', orange: 'Orange' },
  hatch: 'Hatch it',
  waiting: 'Waiting',
  cracking: 'Crack',
  born: '{name} the {kind} is here.',
  see: 'See',
  herd: '#herd',
  someone: 'Someone',
  egg: 'An egg',
  shell: 'A {kind}',
  hello: 'Hi, I am {name}',
  hatched: 'I hatched a {kind}',
}
const hatchery = (): VueWrapper =>
  mount(HatchRex, { props: { labels }, slots: { default: 'What next' }, attachTo: document.body })
const says = (w: VueWrapper): string => w.get('.nest p').text()

describe('hatch a rex', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    localStorage.clear()
    visitor.value = undefined
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('cracks, then hands over the rex that was asked for, and shows what comes next', async () => {
    expect.hasAssertions()

    browser()
    document.body.innerHTML = '<div class="cb-call"><pre><i class="line">Hi</i><i class="line">I</i></pre></div>'
    const w = hatchery()

    expect(says(w)).toBe('Waiting')
    expect(w.text()).not.toContain('What next')

    await w.get('input').setValue(' Ada ')
    await w.findAll('.species')[2]?.trigger('click')
    await w.findAll('.colour')[3]?.trigger('click')
    await w.get('form').trigger('submit')
    await w.get('form').trigger('submit')
    await w.findAll('.species')[0]?.trigger('click')

    expect(says(w)).toBe('Crack')

    await vi.advanceTimersByTimeAsync(1300)

    expect(says(w)).toBe('Ada the Brachiosaurus is here. See')
    expect(w.text()).toContain('What next')
    expect(visitor.value).toStrictEqual({ name: 'Ada', dino: DINOS[2], ink: 'blue' })
    expect([...document.querySelectorAll('.line')].map((line) => line.textContent)).toStrictEqual([
      'Hi, I am Ada',
      'I hatched a Brachiosaurus',
    ])
    expect(w.get('.nest svg').attributes('aria-label')).toBe('A Brachiosaurus')
  })

  it('is remembered by the browser; another colour is another egg', async () => {
    expect.hasAssertions()

    browser({ still: true })
    const first = hatchery()
    await first.get('form').trigger('submit')
    await vi.advanceTimersByTimeAsync(0)
    first.unmount()
    const w = hatchery()
    await w.vm.$nextTick()

    expect(says(w)).toBe('Someone the Triceratops is here. See')
    expect(visitor.value?.name).toBe('Someone')

    await w.findAll('.colour')[1]?.trigger('click')

    expect(says(w)).toBe('Waiting')
  })

  it('works with nothing readable in storage, or no storage at all', async () => {
    expect.hasAssertions()

    browser({ still: true })
    localStorage.setItem('cb-rex', '{')
    const w = hatchery()

    expect(says(w)).toBe('Waiting')

    vi.stubGlobal('localStorage', {
      setItem: () => {
        throw new Error('off')
      },
    })
    await w.get('form').trigger('submit')
    await vi.advanceTimersByTimeAsync(0)

    expect(says(w)).toContain('is here')
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    vi.useRealTimers()
    browser()

    await expect(violations(hatchery())).resolves.toStrictEqual([])
  })
})
