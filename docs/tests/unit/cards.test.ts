// The Astro components that show cards and comparisons: what each writes for what it is given.
import { describe, expect, it } from 'vitest'
import { attributes, render, texts } from './render.ts'
import CardArt from '../../src/components/CardArt.astro'
import PixelCards from '../../src/components/PixelCards.astro'
import RexCrowd from '../../src/components/RexCrowd.astro'
import SameAnswer from '../../src/components/SameAnswer.astro'
import SkillNeighbours from '../../src/components/SkillNeighbours.astro'
import { DINOS } from '../../src/components/community/dinos.ts'

describe('cards', () => {
  it.each([
    [{ word: 'MIT' }, 'p'],
    [{ code: ['one'] }, 'pre'],
    [{ tests: { pass: 1, total: 2 } }, 'div'],
    [{ art: 'dna' }, 'svg'],
    [{}, 'svg'],
  ])('draw %o as one picture', async (art, tag) => {
    expect.hasAssertions()

    const root = await render(CardArt, { card: { title: 'A', text: '', ...art } })

    expect([...root.children].map((el) => el.localName)).toStrictEqual([tag])
  })

  it('draw a species or a crowned rex, and link the title or a row of links', async () => {
    expect.hasAssertions()

    const cards = [
      { title: 'A workshop', art: 'dna', note: '2026', text: 'Words.', links: [{ text: 'Go', href: '/docs/a' }] },
      { title: 'A skill', dino: DINOS[2], text: 'Words.', link: '/docs/skills/a' },
      { title: 'A person', crown: true, text: 'Words.', links: [{ text: 'In', href: 'https://a.org', main: true }] },
      { title: 'You', open: true, text: 'Words.' },
    ]
    const root = await render(PixelCards, { cards, layout: 'portrait' })
    const you = root.querySelector('.card:last-child')

    expect(texts(root, '.note')).toStrictEqual(['2026'])
    expect(attributes(root, 'h3 a, .links a', 'href')).toStrictEqual([
      '/preview/docs/a',
      '/preview/docs/skills/a',
      'https://a.org',
    ])
    expect(root.querySelectorAll('.crown')).toHaveLength(1)
    expect(root.querySelector('.main')?.getAttribute('target')).toBe('_blank')
    expect(you?.classList.contains('open')).toBe(true)
  })

  it('show the lines of a command, or a row of tests with the failed ones last', async () => {
    expect.hasAssertions()

    const cards = [
      { title: 'A plugin', text: 'Words.', code: ['one', 'two'], size: 'wide' },
      { title: 'A benchmark', text: 'Words.', tests: { pass: 2, total: 3 } },
    ]
    const root = await render(PixelCards, { cards, layout: 'mosaic' })

    expect(texts(root, '.wide code')).toStrictEqual(['one', 'two'])
    expect([...root.querySelectorAll('.tests i')].map((i) => i.classList.contains('failed'))).toStrictEqual([
      false,
      false,
      true,
    ])
  })
})

describe('the crowd of rexes', () => {
  it('has a rex for each person of a group', async () => {
    expect.hasAssertions()

    const root = await render(RexCrowd, {
      groups: [
        { label: 'Researchers', count: 5, ink: 'green' },
        { label: 'Others', count: 3 },
      ],
    })

    expect([...root.querySelectorAll('.rexes')].map((g) => g.querySelectorAll('svg').length)).toStrictEqual([5, 3])
    expect(root.querySelectorAll('#crowd-rex')).toHaveLength(1)
  })
})

describe('the same answer twice', () => {
  it('says which medicines got it', async () => {
    expect.hasAssertions()

    const root = await render(SameAnswer, {
      medicines: [
        { name: 'A', use: 'x', first: 'avoid', second: 'avoid' },
        { name: 'B', use: 'y', first: 'avoid', second: 'standard' },
      ],
      labels: { medicine: 'M', first: '1', second: '2', match: 'Match', same: 'Same', differs: 'Different' },
      answers: { avoid: 'Avoid', caution: 'Take care', standard: 'Usual dose', indeterminate: 'Not enough data' },
      total: '1 of 2',
    })

    expect(texts(root, 'td.match')).toStrictEqual(['Same', 'Different'])
    expect(texts(root, '.answer')).toStrictEqual(['Avoid', 'Avoid', 'Avoid', 'Usual dose'])
  })
})

describe('the skills beside a skill', () => {
  it('are links, whose long names are cut on the screen only', async () => {
    expect.hasAssertions()

    const root = await render(SkillNeighbours, {
      title: 'Works with',
      skill: { name: 'a', title: 'Skill A', theme: 'medicines' },
      neighbours: [
        { name: 'b', title: 'Skill B', theme: 'risk' },
        { name: 'c', title: 'A skill with a very long name indeed', theme: 'lab' },
      ],
    })

    expect(attributes(root, 'a', 'href')).toStrictEqual(['/preview/docs/skills/b', '/preview/docs/skills/c'])
    expect(attributes(root, 'a', 'aria-label')[1]).toBe('A skill with a very long name indeed')
    expect(texts(root, 'a')[1]).toContain('A skill with a very…')
    expect(root.querySelectorAll('line')).toHaveLength(2)
  })
})
