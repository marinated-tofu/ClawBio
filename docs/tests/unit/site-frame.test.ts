// The theme around a page's text, drawn to HTML as the build does it (site/theme/frame.ts, app.ts).
import { createSSRApp, h, resolveComponent } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { describe, expect, it, vi } from 'vitest'
import type { PageData } from '../../scripts/site/pages.ts'
import setup from '../../site/theme/app.ts'
import { SiteFrame } from '../../site/theme/frame.ts'

vi.mock('../../.vitepress/data/site-facts.data.ts', () => ({ data: { stars: 1234 } }))

const draw = async (more: Partial<PageData>, text?: string): Promise<string> => {
  const page: PageData = {
    path: 'docs/usage',
    address: 'docs/usage',
    source: 'docs/usage.md',
    title: 'Usage',
    heading: 'Usage | ClawBio',
    description: '',
    lang: 'en-GB',
    frontmatter: {},
    searched: true,
    headers: [{ level: 2, title: 'One', slug: 'one', link: '#one', children: [] }],
    ...more,
  }
  const app = createSSRApp({ render: () => h(SiteFrame, { page, text }) })
  await setup(app)
  const html = await renderToString(app)
  return html
}

describe('the page around the text', () => {
  it('has the text, its headings and the sidebar with this page marked', async () => {
    expect.hasAssertions()

    const html = await draw({}, '<h1 id="u">Usage</h1><h2 id="one">One</h2>')

    expect(html).toMatch(/data-pagefind-body[^>]*><div><h1 id="u">Usage<\/h1><h2 id="one">One<\/h2><\/div>/u)
    expect(html).toMatch(/class="[^"]*outline-link[^"]*" href="#one"/u)
    expect(html).toMatch(/href="\/docs\/usage"[^>]*aria-current="page"|aria-current="page"[^>]*href="\/docs\/usage"/u)
    expect(html).toContain('id="VPNavScreen"')
    expect(html).toContain('1,234')
  })

  it('leaves a page that asks for it out of the search', async () => {
    expect.hasAssertions()

    await expect(draw({ searched: false }, '<p>x</p>')).resolves.not.toContain('data-pagefind-body')
  })

  it('has no text without a page', async () => {
    expect.hasAssertions()

    const app = createSSRApp({ render: () => h(resolveComponent('Content')) })
    await setup(app)

    await expect(renderToString(app)).resolves.toBe('<div></div>')
  })

  it('draws the 404 page, which has no text', async () => {
    expect.hasAssertions()

    await expect(draw({ path: '404', title: '404' })).resolves.toContain('NotFound')
  })
})
