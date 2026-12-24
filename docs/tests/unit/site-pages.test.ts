// The site's Markdown files as pages (scripts/site/pages.ts), read from the real files.
import { describe, expect, it } from 'vitest'
import { siteMarkdown } from '../../.vitepress/markdown-config.ts'
import { firstParagraph } from '../../.vitepress/one-site.ts'
import { ROOT, pageFiles, renderPage } from '../../scripts/site/pages.ts'
import type { Page } from '../../scripts/site/pages.ts'

const md = await siteMarkdown()
const files = pageFiles()
/** Every page, as the build knows them. */
const known = new Set(
  files.map((file) => (file.startsWith('home/') ? file.slice(5) : `docs/${file}`).replace(/\.md$/u, '')),
)
const read = async (file: string): Promise<Page> => {
  const page = await renderPage(md, file, known)
  return page
}

describe('the pages of the site', () => {
  it('are its Markdown files, without notes, build output and dependencies', () => {
    expect(files).toContain('usage.md')
    expect(files).toContain('home/index.md')
    expect(files.filter((file) => /node_modules|\.vitepress|README/u.test(file))).toStrictEqual([])
  })

  it('describe a docs page by its first paragraph', async () => {
    expect.hasAssertions()

    await expect(read('usage.md')).resolves.toMatchObject({
      path: 'docs/usage',
      source: 'docs/usage.md',
      description: firstParagraph(`${ROOT}/usage.md`),
      markdown: 'docs/usage.md',
      lang: 'en-GB',
      searched: true,
      italic: false,
    })
  })

  it('give a root page its class and its own complete title', async () => {
    expect.hasAssertions()

    const page = await read('home/benchmarks/index.md')

    expect(page.heading).toBe(page.title)
    expect(page.frontmatter).toMatchObject({ layout: 'doc', editLink: false })
    expect(page.frontmatter['pageClass']).toMatch(/^cb-root-page/u)
    expect(JSON.stringify(page.head)).toContain('dateModified')
  })

  it('give a page in bands no sidebar, and the landing page no Markdown copy', async () => {
    expect.hasAssertions()

    const page = await read('home/index.md')

    expect(page.frontmatter).toMatchObject({ sidebar: false, aside: false, outline: false })
    expect(page.frontmatter['pageClass']).toMatch(/^cb-root-page .*cb-home$/u)
    expect(page.markdown).toBeUndefined()
    expect(page.script).toContain('import HelixHero')
  })

  it("put a page's own tags in place of the site's", async () => {
    expect.hasAssertions()

    const { head } = await read('home/index.md')
    const names = JSON.stringify(head).match(/(?<="(?:name|property)":")[^"]+/gu)

    expect(names).toContain('og:type')
    expect([...new Set(names)]).toStrictEqual(names)
  })

  it('name the versions of a code group', async () => {
    expect.hasAssertions()

    const { html } = await read('reference/kitchen-sink.md')
    const groups = html.match(/<div class="tabs"[^>]*>/gu)

    expect(groups).not.toBeNull()
    expect(groups?.filter((tag) => !tag.includes('role="radiogroup" aria-label='))).toStrictEqual([])
  })

  it('fail on a link to a page that does not exist', async () => {
    expect.hasAssertions()

    await expect(renderPage(md, 'index.md', new Set())).rejects.toThrow('Dead links:\n  index.md: ')
  })
})
