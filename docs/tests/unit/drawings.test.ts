// The Astro components of the design system and the decks: what each writes for what it is given.
import { describe, expect, it } from 'vitest'
import { attributes, render, texts } from './render.ts'
import Slide from '../../src/components/deck/Slide.astro'
import DesignToken from '../../src/components/DesignToken.astro'
import SparkLine from '../../src/components/SparkLine.astro'
import StatTile from '../../src/components/StatTile.astro'
import TypeSample from '../../src/components/TypeSample.astro'

describe('a design token', () => {
  it.each([
    ['space-8', 'width', '8'],
    ['radius-sm', 'rx', '2'],
    ['radius-full', 'rx', '16'],
  ])('%s is drawn at its size', async (name, attribute, size) => {
    expect.hasAssertions()

    expect(attributes(await render(DesignToken, { name }), 'rect', attribute)).toStrictEqual([size])
  })

  it('of a colour has its value to copy', async () => {
    expect.hasAssertions()

    const root = await render(DesignToken, { name: 'palette-white', label: true })

    expect(texts(root, 'button span')).toStrictEqual(['Copy', 'white', '#fff'])
    expect(attributes(root, 'button', 'value')).toStrictEqual(['#fff'])
  })

  it('that tokens.css does not have fails the build', async () => {
    expect.hasAssertions()

    await expect(render(DesignToken, { name: 'no-such' })).rejects.toThrow('tokens.css has no --cb-no-such')
  })
})

describe('a slide', () => {
  it('is the title, the start of a part, or what is written in it', async () => {
    expect.hasAssertions()

    const title = await render(Slide, { n: 0, kind: 'title', subtitle: 'Sub' }, { default: 'Title' })
    const part = await render(Slide, { n: 1, kind: 'part', part: 2 }, { default: 'Name', after: '<p>After</p>' })
    const plain = await render(Slide, { n: 2 }, { default: '<h2>Plain</h2>' })

    expect(title.querySelector('.active.title-slide h1')?.textContent).toMatch(/Title\s+Sub/u)
    expect(part.querySelector('.section-slide h2')?.textContent).toMatch(/Part 2\s+Name/u)
    expect(texts(part, 'h2 + p')).toStrictEqual(['After'])
    expect(texts(plain, '.slide-inner > *')).toStrictEqual(['Plain'])
    expect(attributes(plain, 'section', 'aria-label')).toStrictEqual(['Slide 3'])
  })
})

describe('small drawings', () => {
  it('are a trend, with a square on the last value', async () => {
    expect.hasAssertions()

    const root = await render(SparkLine, { title: 'Runs, rising', values: [10, 1234, 600] })

    expect(attributes(root, 'path', 'd')).toStrictEqual(['M4.0 20.0L48.0 4.0L92.0 12.3'])
    expect(attributes(root, 'rect', 'x')).toStrictEqual(['88'])
  })

  it('are a total whose meter is shared out between its parts', async () => {
    expect.hasAssertions()

    const parts = [
      { name: 'A', value: 900 },
      { name: 'B', value: 300 },
    ]
    const root = await render(StatTile, { title: 'Runs', parts })

    expect(texts(root, '.total')).toStrictEqual(['1,200'])
    expect(root.querySelectorAll('.meter .ink-1')).toHaveLength(45)
    expect(root.querySelectorAll('.meter .ink-2')).toHaveLength(15)
  })

  it('are a line of text in a style of the type scale', async () => {
    expect.hasAssertions()

    const type = { face: 'heading', size: 40, weight: 500, tracking: -0.05 }
    const root = await render(TypeSample, { text: 'Aa', type })

    expect(attributes(root, '.heading text', 'letter-spacing')).toStrictEqual(['-2'])
  })
})
