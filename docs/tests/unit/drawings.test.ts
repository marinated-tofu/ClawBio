// The Astro components of the branding page and the decks: what each writes for what it is given.
import { describe, expect, it } from 'vitest'
import { attributes, render, texts } from './render.ts'
import Slide from '../../src/components/deck/Slide.astro'
import DesignToken from '../../src/components/DesignToken.astro'

describe('a design token', () => {
  it('of a colour has its value to copy', async () => {
    expect.hasAssertions()

    const root = await render(DesignToken, { name: 'palette-white' })

    expect(texts(root, 'button span')).toStrictEqual(['Copy', '#fff'])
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
