// The one navigation (src/nav.ts): every page of the site is in exactly one section.
import { describe, expect, it } from 'vitest'
import { pages } from '../../src/data/pages.ts'
import { around, sectionOf, sections } from '../../src/nav.ts'

const listed = sections.flatMap(({ groups, also = [] }) => [...groups.flatMap((group) => group.pages), ...also])

describe('the navigation', () => {
  it('has the four sections, each at a page of its own', () => {
    expect(sections.map(({ text }) => text)).toStrictEqual(['Docs', 'Skills', 'Events', 'Community'])
    expect(sections.map(({ link }) => sectionOf(link))).toStrictEqual(sections)
  })

  it('lists each page once, and only pages that there are', () => {
    const addresses = new Set(pages.map(({ address }) => address))

    expect(new Set(listed).size).toBe(listed.length)
    expect(listed.filter((address) => !addresses.has(address))).toStrictEqual([])
  })

  it('has every page but the landing page, which is the logo’s, and the benchmarks, which are the footer’s', () => {
    const left = pages.filter(({ address }) => sectionOf(address) === undefined)

    expect(left.map(({ address }) => address).toSorted()).toStrictEqual(['/', '/benchmarks/'])
  })

  it('knows the pages before and after one', () => {
    expect(around('/docs/usage')).toStrictEqual({ before: '/docs/', after: '/docs/demo-genome' })
    expect(around('/docs/')).toStrictEqual({ before: undefined, after: '/docs/usage' })
    expect(around('/')).toStrictEqual({ before: undefined, after: undefined })
  })
})
