// What the build adds to the finished pages (scripts/site/finish.ts).
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { contents, finish, plainMarkdown, pruneStylesheets, sitemap, tidy } from '../../scripts/site/finish.ts'
import type { PageData } from '../../scripts/site/pages.ts'

const page = (path: string, more: Partial<PageData> = {}): PageData => ({
  path,
  file: `${path}.md`,
  source: '',
  title: path,
  heading: path,
  description: '',
  lang: 'en-GB',
  frontmatter: {},
  searched: true,
  italic: false,
  markdown: `${path}.md`,
  ...more,
})

describe('sitemap.xml', () => {
  it('lists the pages by their addresses, without those that ask not to be indexed', () => {
    const xml = sitemap([
      page('index'),
      page('docs/index'),
      page('docs/a'),
      page('b', { searched: false }),
      page('404'),
    ])

    expect(xml.match(/<loc>[^<]*/gu)).toStrictEqual([
      '<loc>https://clawbio.ai/',
      '<loc>https://clawbio.ai/docs/',
      '<loc>https://clawbio.ai/docs/a',
    ])
  })
})

describe('a page as Markdown', () => {
  it('leaves out what only the site understands', () => {
    const source =
      '---\ntitle: A\n---\n\n<script setup>\nimport X from "x"\n</script>\n\n# A {#a .b}\n\n<Card :a="b > c">\n\nWords <b>stay</b>.\n\n</Card>\n\n\n[Go](/x){.md-button}\n'

    expect(plainMarkdown(source)).toBe('# A\n\nWords <b>stay</b>.\n\n[Go](/x)')
  })

  it('keeps code blocks as they are', () => {
    const code = '```vue\n<Card />\n<script>\nx\n</script>\n```'

    expect(plainMarkdown(`Text\n\n${code}\n\n<Card />\n\nEnd`)).toBe(`Text\n\n${code}\n\nEnd`)
  })
})

describe('the table of contents', () => {
  it('lists each page once: under the headings of the sidebar, then the rest', () => {
    const bar = {
      '/docs/': [
        { text: 'Guides', items: [{ text: 'A', link: '/a' }, { text: 'Gone', link: '/gone' }, { text: 'No link' }] },
        { text: 'Empty', items: [] },
      ],
      '/b/': { base: '/b/', items: [{ text: 'Again', items: [{ link: '/a' }, { link: '/b' }] }] },
    }

    expect(contents(bar, [page('a', { description: 'Two\nlines' }), page('b'), page('c')])).toBe(
      `### Guides

- [a](https://clawbio.ai/a.md): Two lines

### Again

- [b](https://clawbio.ai/b.md)

### Other

- [c](https://clawbio.ai/c.md)`,
    )
  })
})

describe('the HTML', () => {
  it('has each scope once, and no stylesheet in the text', () => {
    expect(
      tidy(
        '<ul data-v-8e2b9559 data-v-11111111 data-v-8e2b9559><li data-v-8e2b9559><style>astro-island,astro-slot{display:contents}</style>',
      ),
    ).toBe('<ul data-v-11111111 data-v-8e2b9559><li data-v-8e2b9559>')
  })
})

describe('the HTML of the libraries', () => {
  it('has no empty styles, and ticked boxes in their short form', () => {
    expect(tidy('<svg style="" role="img"><input checked="checked" disabled="disabled">')).toBe(
      '<svg role="img"><input checked disabled>',
    )
  })

  it('preloads the stylesheet', () => {
    expect(tidy('<link rel="stylesheet" href="/a.css">')).toBe(
      '<link rel="preload" as="style" href="/a.css"><link rel="stylesheet" href="/a.css">',
    )
  })
})

describe('the finished folder', () => {
  let root = ''
  const write = (file: string, text: string): void => {
    mkdirSync(dirname(join(root, file)), { recursive: true })
    writeFileSync(join(root, file), text)
  }
  const read = (file: string): string => readFileSync(join(root, file), 'utf8')

  beforeEach(() => {
    root = mkdtempSync(join(tmpdir(), 'site-'))
  })

  afterEach(() => {
    rmSync(root, { recursive: true })
  })

  it('has the search index, the sitemap and the Markdown copies', async () => {
    expect.hasAssertions()

    write('a.md', '# A\n\nWords')
    write('dist/a.html', '<html lang="en"><body data-pagefind-body><h1>A</h1><p>Words</p></body></html>')
    write('dist/index.html', '')
    write('dist/404.html', '')
    const pages = [
      page('a', { description: 'About "A"' }),
      page('index', { file: 'a.md', markdown: undefined }),
      page('404', { file: '' }),
    ]

    await expect(finish(join(root, 'dist'), root, pages)).resolves.toBe(3)
    expect(read('dist/a.md')).toBe(
      '---\nurl: https://clawbio.ai/a.md\ndescription: "About \\"A\\""\n---\n# A\n\nWords\n',
    )
    expect(read('dist/llms.txt')).toMatch(/^# ClawBio\n\n> .+\n\n## Table of Contents\n\n### Other\n\n- \[a\]/u)
    expect(read('dist/llms-full.txt')).toBe(read('dist/a.md'))
    expect(read('dist/sitemap.xml')).toContain('<loc>https://clawbio.ai/a</loc>')
    expect(existsSync(join(root, 'dist/pagefind/pagefind.js'))).toBe(true)
  })

  it('drops the design tokens that no page, script or stylesheet reads', () => {
    write('assets/a.css', ':root{--cb-a:1px;--cb-b:2px;--cb-c:3px;--cb-d:4px}.x{margin:var(--cb-a)}')
    write('assets/a.js', 'x("var(--cb-b)")')
    write('docs/a.html', '<p style="gap:var(--cb-c)">')
    pruneStylesheets(root)

    expect(read('assets/a.css')).toBe(':root{--cb-a:1px;--cb-b:2px;--cb-c:3px;}.x{margin:var(--cb-a)}')
  })
})
