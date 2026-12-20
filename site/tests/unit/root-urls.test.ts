// The root pages' URL list (data/root-urls.json) and their redirect stubs (join/slack/).
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { checkRootUrls, problems } from '../../.vitepress/scripts/generate.mts'
import { redirectPage } from '../../.vitepress/scripts/redirects.mts'
import { rootRedirects } from '../../.vitepress/scripts/root-redirects.mts'
import type { LegacyUrl } from '../../.vitepress/types.ts'

const urls = JSON.parse(
  readFileSync(new URL('../../.vitepress/data/root-urls.json', import.meta.url), 'utf8'),
) as LegacyUrl[]

describe('root URLs', () => {
  it('keeps every old root URL of clawbio.ai', () => {
    expect(urls.map(([from]) => from)).toStrictEqual(
      expect.arrayContaining([
        '/',
        '/index.html',
        '/skills.html',
        '/benchmarks.html',
        '/marketplace.html',
        '/workshop-30x-wgs.html',
        '/workshop-variant-interpretation.html',
        '/workshop-slides.html',
        '/workshop-gwas-slides.html',
        '/definitions/',
        '/releases/v0.7.0/',
        '/join/slack/',
      ]),
    )
  })

  it('lands each URL on a page of home/ or a redirect, and lists every page', () => {
    const before = problems.length

    expect(checkRootUrls()).toBe(urls.length)
    expect(problems.slice(before)).toStrictEqual([])
  })

  it('reports a URL with no page, a redirect that is not https and an unlisted page', () => {
    const before = problems.length

    checkRootUrls(
      [
        ['/gone.html', '/gone.html', 'home/gone.md'],
        ['/chat/', 'http://example.org', 'redirect'],
      ],
      ['home/gone.md', 'home/new.md'],
    )
    const found = problems.splice(before)

    expect(found).toHaveLength(2)
    expect(found[0]).toContain('/gone.html -> /gone.html -> home/gone.md')
    expect(found[0]).toContain('/chat/ -> http://example.org')
    expect(found[1]).toContain('home/new.md')
  })

  it('writes a redirect stub only for the redirect entries', () => {
    expect(rootRedirects(urls).map(([from]) => from)).toStrictEqual([
      '/skills.html',
      '/workshop-30x-wgs.html',
      '/workshop-variant-interpretation.html',
      '/join/slack/',
    ])

    const page = redirectPage('https://example.org/x', 'Redirecting to', 'Join us')

    expect(page).toContain('<title>Join us</title>')
    expect(page).toContain('<p>Redirecting to <a href="https://example.org/x">')
    expect(redirectPage('https://example.org/y')).toContain('<title>Moved to https://example.org/y</title>')
  })
})
