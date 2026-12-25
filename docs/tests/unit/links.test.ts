// Where the site's links go and open (src/components/links.ts).
import { describe, expect, it } from 'vitest'
import { linkTo, newTab, withBase } from '../../src/components/links.ts'

describe('an address of the site', () => {
  it.each([
    ['/docs/usage', '/preview/docs/usage'],
    ['/', '/preview/'],
    ['//example.org', '//example.org'],
    ['https://example.org/', 'https://example.org/'],
    ['#part', '#part'],
  ])('%s is under the folder that the site is served from', (url, result) => {
    expect(withBase(url)).toBe(result)
  })

  it('opens another site and a slide deck in a new tab, and says so', () => {
    const tab = { target: '_blank', rel: 'noopener' }

    expect(linkTo('/docs/usage')).toStrictEqual({ href: '/preview/docs/usage' })
    expect(linkTo('/workshop-slides/')).toStrictEqual({ href: '/preview/workshop-slides/', ...tab })
    expect(linkTo('https://a.org')).toStrictEqual({ href: 'https://a.org', ...tab })
    expect([newTab('/docs/usage'), newTab('https://a.org')]).toStrictEqual(['', ' (opens in a new tab)'])
  })
})
