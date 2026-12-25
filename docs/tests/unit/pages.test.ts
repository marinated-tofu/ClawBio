// What the build knows of the pages, and the small files that it writes itself.
import { describe, expect, it } from 'vitest'
import { parse } from './render.ts'
import { frontMatter } from '../../src/front-matter.ts'
import { onRequest } from '../../src/middleware.ts'
import { firstParagraph, infoOf, markdownOf, pageAt, plainMarkdown } from '../../src/data/pages.ts'
import { neighboursOf, skills, titleOf, towers } from '../../src/data/skills.ts'
import { moved, redirectPage } from '../../src/redirects.ts'
import { addressOf, pageOf, pathOf } from '../../src/site.ts'

/** What the middleware makes of an answer. */
const pass = async (body: string, type: string): Promise<string> => {
  const answer = await onRequest({} as never, () =>
    Promise.resolve(new Response(body, { headers: { 'content-type': type } })),
  )
  return answer instanceof Response ? answer.text() : ''
}

describe('the address of a file', () => {
  it.each([
    ['home/index.mdx', '/'],
    ['home/events/index.mdx', '/events/'],
    ['index.md', '/docs/'],
    ['Usage.md', '/docs/usage'],
    ['design-system/index.md', '/docs/design-system/'],
  ])('%s is %s', (file, address) => {
    expect(addressOf(pathOf(file))).toBe(address)
  })

  it.each([
    ['skills/pharmgx-reporter', '/docs/skills/pharmgx-reporter'],
    ['skills/no-such', undefined],
    ['docs/usage', '/docs/usage'],
    ['docs/README.md', undefined],
    ['docs/public/CNAME', undefined],
    ['CONTRIBUTING.md', '/docs/contributing/'],
    ['clawbio.py', undefined],
  ])('in the repository: %s is %s', (file, address) => {
    expect(pageOf(file)).toBe(address)
  })
})

describe('a page for an agent', () => {
  it('has its first paragraph as its description', () => {
    expect(firstParagraph('# Title\n\n```\ncode here\n```\n\nSome **words** with [a link](/a).\n\nMore.')).toBe(
      'Some words with a link.',
    )
    expect(firstParagraph('# Title')).toBe('')
    expect(firstParagraph('word '.repeat(60))).toMatch(/^(?:word ){39}word…$/u)
  })

  it('has no imports, components, blocks or attributes, but code as it is', () => {
    const body = [
      "import A from './A.astro'\n",
      '## Part {#part}\n',
      ':::tip[Mind]\nA :badge[Core]{.tip} skill.\n:::\n',
      '<A words="x" />\n',
      '```js\nimport b from "b"\n```',
    ].join('\n')

    expect(plainMarkdown(body, 'usage.mdx')).toBe('## Part\n\nA Core skill.\n\n```js\nimport b from "b"\n```')
  })

  it('has the text of a file that it shows', () => {
    const body = "import Text from '../CONTRIBUTING.md'\n\n<Text />\n\n<Other />"

    expect(plainMarkdown(body, 'usage.mdx')).toMatch(/^# .*Contributing/u)
  })

  it('has its address and description before its text', () => {
    const page = pageAt('/docs/usage')

    expect(markdownOf(page)).toContain(
      `---\nurl: https://clawbio.ai/docs/usage.md\ndescription: ${JSON.stringify(page.description)}\n---\n\n# `,
    )
    expect(() => pageAt('/no')).toThrow('There is no page at /no')
  })

  it('is named by its front matter, or its heading', () => {
    const entry = { id: 'docs/a', collection: 'pages', data: frontMatter.parse({}) } as const

    expect(infoOf({ ...entry, body: '# A `b`' }).title).toBe('A b')
    expect(infoOf({ ...entry, data: frontMatter.parse({ title: 'T' }) }).title).toBe('T')
    expect(infoOf(entry)).toMatchObject({ title: '', address: '/docs/a', markdown: '/docs/a.md', search: true })
  })
})

describe('front matter', () => {
  it('may not hold a key that nothing reads', () => {
    expect(frontMatter.safeParse({ titel: 'x' }).success).toBe(false)
    expect(frontMatter.safeParse({ title: 'x' }).success).toBe(true)
  })
})

describe('a skill', () => {
  it.each([
    ['---\nname: x\n---\n\n# 🧬 PharmGx `Reporter`\n', 'PharmGx Reporter'],
    ['# Overview\n', 'Ncbi datasets'],
    ['Words\n', 'Ncbi datasets'],
  ])('is named by its heading, or else its folder: %j', (file, title) => {
    expect(titleOf(file, 'ncbi-datasets')).toBe(title)
  })

  it('has at most ten neighbours, each once and none itself', () => {
    const near = skills.map((skill) => ({ name: skill.name, names: neighboursOf(skill).map(({ name }) => name) }))

    expect(Math.max(...near.map(({ names }) => names.length))).toBeLessThanOrEqual(10)
    expect(near.filter(({ names }) => new Set(names).size < names.length)).toStrictEqual([])
    expect(near.filter(({ name, names }) => names.includes(name))).toStrictEqual([])
  })

  it('stands in one tower', () => {
    const names = towers.flatMap((tower) => tower.names)

    expect(new Set(names).size).toBe(names.length)
    expect(towers.filter(({ demo, skills: all }) => demo > all)).toStrictEqual([])
  })
})

describe('an address that moved', () => {
  it('goes to one that did not', () => {
    expect(Object.values(moved).filter((to) => to in moved)).toStrictEqual([])
  })

  it('has a page that sends its reader on, whatever is in the address', () => {
    const page = parse(redirectPage('/a?b="<c>&d', 'It is at'))

    expect(page.querySelector('a')?.getAttribute('href')).toBe('/a?b="<c>&d')
    expect(page.querySelector('p')?.textContent).toBe('It is at /a?b="<c>&d.')
  })
})

describe('astro’s own markup', () => {
  const page = '<p>a</p><style>astro-island,astro-slot{display:contents}</style><img alt="a > b" src="c"/><hr/><path/>'

  it('becomes valid HTML', async () => {
    expect.hasAssertions()

    await expect(pass(page, 'text/html; charset=utf-8')).resolves.toBe('<p>a</p><img alt="a > b" src="c"><hr><path/>')
  })

  it('stays as it is in any other file', async () => {
    expect.hasAssertions()

    await expect(pass(page, 'text/plain')).resolves.toBe(page)
  })

  it('starts the stylesheets before the fonts', async () => {
    expect.hasAssertions()

    const fonts = '<link as="font" href="/f.woff2" rel="preload">'
    const sheet = '<link rel="stylesheet" href="/a.css">'

    await expect(pass(fonts + sheet, 'text/html')).resolves.toBe(
      `<link as="style" href="/a.css" rel="preload">${fonts}${sheet}`,
    )
  })
})
