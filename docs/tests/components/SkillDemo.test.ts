// Component test for SkillDemo: a skill's example run, played step by step, with the site's own data.
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { mount } from '@vue/test-utils'
import type { VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { skillSite } from '../../.vitepress/data/skill-site.ts'
import words from '../../.vitepress/data/demo-words.json' with { type: 'json' }
import SkillDemo from '../../.vitepress/theme/components/SkillDemo.vue'
import { drawVisual } from '../../.vitepress/theme/components/skills/visuals/index.ts'
import { browser, violations } from './browser.ts'

const name = 'pharmgx-reporter'
const SKILLS = join(import.meta.dirname, '../../../skills')
const demos = readdirSync(SKILLS).flatMap((skill) => {
  const own = skillSite(SKILLS, skill).demo
  return own ? [{ skill, ...own }] : []
})
const example = demos.find((d) => d.skill === name)
if (!example) {
  throw new Error(`skills/${name}/site.json has no demo`)
}
const demo = { ...example, note: 'Example data' }
const play = (): VueWrapper => mount(SkillDemo, { props: { demo, name, words }, attachTo: document.body })

describe('skill demo', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    document.body.innerHTML = ''
  })

  it('types the command, runs the steps, draws the result and answers, then starts over', async () => {
    expect.hasAssertions()

    const page = browser()
    const w = play()
    page.show(true)
    page.run(1500)
    await nextTick()

    expect(w.get('.field').text()).toContain(`/${name}`)
    expect(w.find('.user.on').exists()).toBe(false)

    page.run(3500)
    await nextTick()

    expect(w.find('.user.on').exists()).toBe(true)
    expect(w.findAll('li.ok').length).toBeGreaterThan(0)
    expect(w.findAll('li.going')).toHaveLength(1)

    page.run(8500)
    await nextTick()

    expect(w.find('.answer.on').exists()).toBe(true)
    expect(w.get('.answer').text()).toBe(demo.result)
    expect(w.findAll('svg text').length).toBeGreaterThan(0)

    page.run(4000)
    await nextTick()

    expect(w.find('.answer.on').exists()).toBe(false)

    w.unmount()
  })

  it('pauses, moves to any point and replays', async () => {
    expect.hasAssertions()

    const page = browser()
    const w = play()
    page.show(true)
    await nextTick()
    const [toggle, replay] = w.findAll('.controls button')

    expect(toggle?.text()).toBe(words.pause)

    await toggle?.trigger('click')
    await w.get('input').setValue('13')

    expect(toggle?.text()).toBe(words.play)
    expect(w.find('.answer.on').exists()).toBe(true)

    page.run(500)
    await replay?.trigger('click')

    expect(w.find('.user.on').exists()).toBe(false)
  })

  it('shows the finished run under reduced motion', async () => {
    expect.hasAssertions()

    const page = browser({ still: true })
    const w = play()
    page.show(true)
    page.run(3000)
    await nextTick()

    expect(w.find('.answer.on').exists()).toBe(true)
  })

  it('has no accessibility violations', async () => {
    expect.hasAssertions()

    browser({ still: true })

    await expect(violations(play())).resolves.toStrictEqual([])
  })
})

describe('demo pictures', () => {
  it.each(demos)('$skill draws at every stage', ({ skill, visual, settings }) => {
    for (const at of [0, 0.3, 0.6, 0.85, 1]) {
      const html = mount(() => drawVisual(visual, at, settings, skill)).html()

      expect(html).toContain('<')
      expect(html).not.toMatch(/NaN|undefined|Infinity/u)
    }
  })

  it('draws nothing for a name it does not know', () => {
    expect(drawVisual('none', 1, {}, 'x')).toStrictEqual([])
  })
})
