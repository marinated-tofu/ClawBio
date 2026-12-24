// A page's Markdown through the site's own renderer (.vitepress/markdown-config.ts): where links go and
// open, buttons, facts, images, tables and code blocks, on a docs page and on a root page.
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { siteMarkdown } from '../../.vitepress/markdown-config.ts'
import { base, docsPublic, facts } from '../../.vitepress/one-site.ts'

const SITE = join(import.meta.dirname, '../..')
const REPO = 'https://github.com/ClawBio/ClawBio'
const md = await siteMarkdown()

/** A page's HTML, by its source file under docs/. */
const render = (source: string, file = 'usage.md', frontmatter: object = {}): string =>
  md.render(source, {
    path: join(SITE, file),
    realPath: join(SITE, file),
    relativePath: file,
    cleanUrls: true,
    frontmatter,
  })
/** The href of the first link of a page's HTML. */
const href = (source: string, file?: string, frontmatter?: object): string | undefined =>
  /href="([^"]*)"/u.exec(render(source, file, frontmatter))?.[1]

describe('links to the repository and to the old sites', () => {
  it.each([
    ['a file with a page', `${REPO}/blob/main/docs/usage.md`, '/docs/usage'],
    ['a heading of it', `${REPO}/blob/main/docs/usage.md#demo`, '/docs/usage#demo'],
    ['a line of it', `${REPO}/blob/main/docs/usage.md#L10`, '/docs/usage'],
    ['a skill', `${REPO}/tree/main/skills/pharmgx-reporter`, '/docs/skills/pharmgx-reporter'],
    ['a file without one', `${REPO}/blob/main/Makefile`, `${REPO}/blob/main/Makefile`],
    ['a page of clawbio.ai', 'https://clawbio.ai/benchmarks/', '/benchmarks/'],
    ['the front page of clawbio.ai', 'https://clawbio.ai/', '/index.html'],
    ['a folder address of docs.clawbio.ai', 'https://docs.clawbio.ai/usage/', '/docs/usage'],
    ['another site', 'https://example.org/x', 'https://example.org/x'],
  ])('%s', (_, from, to) => {
    expect(href(`[x](${from})`)).toBe(to)
  })

  it('sends /join/slack/ to the invite itself', () => {
    expect(href('[x](https://clawbio.ai/join/slack/)')).toMatch(/^https:\/\/join\.slack\.com\//u)
  })

  it('reads a relative link from the file the page was built from', () => {
    const skill = { source: 'skills/pharmgx-reporter/SKILL.md' }

    expect(href('[x](pharmgx_reporter.py)', 'skills/pharmgx-reporter.md', skill)).toBe(
      `${REPO}/blob/main/skills/pharmgx-reporter/pharmgx_reporter.py`,
    )
    expect(render('[gone](no-such-file.py)', 'skills/pharmgx-reporter.md', skill)).not.toContain('href')
  })

  it('does the same for links written as HTML', () => {
    expect(href(`<a target="_blank" href="${REPO}/blob/main/docs/usage.md">x</a>`)).toBe('/docs/usage')
  })
})

describe('where a link opens', () => {
  it('opens other websites in a new tab, also from HTML', () => {
    expect(render('[x](https://example.org)')).toContain('target="_blank"')
    expect(render('<a href="https://example.org">x</a>')).toContain('target="_blank" rel="noopener"')
  })

  it('leaves mail links, anchors and a target of its own alone', () => {
    for (const link of ['<a href="mailto:a@example.org">x</a>', '<a href="#top">x</a>']) {
      expect(render(link)).not.toContain('target')
    }

    expect(render('<a target="_self" href="https://example.org">x</a>')).not.toContain('_blank')
  })

  it('opens a deck in a new tab, and keeps other pages in this one', () => {
    expect(render('[x](/presentations/agentic-genomics-apr-2026/index.html)')).toContain('target="_blank"')
    expect(render('[x](/workshop-slides/)', 'home/index.md')).toContain('target="_blank"')
    expect(render('[x](./usage.md)', 'data-handling.md')).not.toContain('target')
  })

  it('opens a file of public/ outside the router', () => {
    expect(render('[x](/assets/favicon.ico)')).toContain('target="_self"')
  })
})

describe('buttons', () => {
  it('makes one row of the button paragraphs that follow each other', () => {
    const html = render(
      '[One](/usage){.md-button .md-button--primary}\n\n[Two](https://example.org){.md-button}\n[Three](../usage.md){.md-button}\n\nText',
      'tutorials/index.md',
    )

    expect(html.match(/class="cb-actions"/gu)).toHaveLength(1)
    expect(html).toContain('medium brand" href="/docs/usage">One</a>')
    expect(html).toContain(
      'medium alt" href="https://example.org" target="_blank" rel="noopener">Two<span class="visually-hidden"> (opens in a new tab)</span></a>',
    )
    expect(html).toContain('href="/docs/usage">Three</a>')
  })

  it('leaves a button inside a sentence, and an ordinary link, as links', () => {
    expect(render('See [One](/usage){.md-button}')).not.toContain('VPButton')
    expect(render('[One](/usage)')).not.toContain('VPButton')
  })
})

describe('what the renderer adds to a page', () => {
  it('fills in the facts, and refuses one it does not know', () => {
    expect(render('Python {{ facts.pythonMin }} and `{{ facts.skillCount }}` skills')).toContain(facts.pythonMin)
    expect(() => render('{{ facts.nope }}')).toThrow('Unknown fact "nope"')
  })

  it('calls a code block without a language plain text', () => {
    expect(render('```\nx\n```')).toContain('language-text')
  })

  it('gives headings a permalink on docs pages only', () => {
    expect(render('## Title')).toContain('header-anchor')
    expect(render('## Title', 'home/index.md')).not.toContain('header-anchor')
  })

  it('keeps images of public/ at their address under docs/', () => {
    expect(render('<img src="/assets/x.png" alt="">')).toContain('src="/docs/assets/x.png"')
    expect(render('<img src="/assets/x.png" alt="">', 'home/index.md')).toContain('src="/assets/x.png"')
  })

  it('makes the first column of a table with an empty corner its row headers', () => {
    const html = render('| | A |\n| --- | --- |\n| Row | 1 |')

    expect(html).toContain('<th scope="row"')
    expect(html).toContain('<th scope="col"')
    expect(render('| Name | A |\n| --- | --- |\n| Row | 1 |')).not.toContain('scope=')
  })
})

describe("the docs' public folder in development", () => {
  const plugin = docsPublic() as unknown as {
    resolveId: (id: string) => string | null
    load: (id: string) => string | null
    configureServer: (server: object) => void
  }

  it('keeps the address of an image that a page names', () => {
    const id = plugin.resolveId('/docs/assets/favicon.ico')

    expect(plugin.load(String(id))).toBe(`export default "${base}docs/assets/favicon.ico"`)
    expect(plugin.resolveId('/docs/assets/no-such.png')).toBeNull()
    expect(plugin.resolveId('vue')).toBeNull()
    expect(plugin.load('vue')).toBeNull()
  })

  it('serves its files, and passes every other request on', () => {
    const sent: unknown[] = []
    const next = (): void => {
      sent.push('next')
    }
    let handle: (req: object, res: object, next: () => void) => void = next
    plugin.configureServer({
      middlewares: {
        use: (fn: typeof handle) => {
          handle = fn
        },
      },
    })
    for (const url of ['/docs/assets/favicon.ico', '/docs/usage', '/docs/../package.json', undefined]) {
      const end = (body: Buffer): void => {
        sent.push(body.length > 0)
      }
      handle({ url }, { end }, next)
    }

    expect(sent).toStrictEqual([true, 'next', 'next', 'next'])
  })
})
