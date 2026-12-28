import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { describe, expect, it } from 'vitest'
import { attributes, parse, texts } from './render.ts'
import { markdown } from '../../src/markdown/index.ts'
import { resolve } from '../../src/markdown/links.ts'
import { REPO } from '../../src/site.ts'

const { processor, shikiConfig } = markdown
const renderer = await processor?.createRenderer({ syntaxHighlight: 'shiki', ...(shikiConfig && { shikiConfig }) })

async function html(text: string, file = 'docs/usage.md'): Promise<Element> {
  const answer = await renderer?.render(text, { fileURL: pathToFileURL(join(REPO, file)) })
  return parse(answer?.code ?? '')
}

describe('blocks', () => {
  it('are a note with a title, or a box to open', async () => {
    expect.hasAssertions()

    const root = await html(':::tip[Mind this]{#mind .wide}\nWords.\n:::\n\n:::details\nMore.\n:::')

    expect(texts(root, '#mind.tip.custom-block.wide > p')).toStrictEqual(['Mind this', 'Words.'])
    expect(texts(root, 'details.custom-block > *')).toStrictEqual(['Details', 'More.'])
  })

  it('of pictures side by side leave their list its label', async () => {
    expect.hasAssertions()

    const root = await html(':::reel{aria-label="Photos"}\n- One\n:::')

    expect(texts(root, 'ul[aria-label=Photos] > li')).toStrictEqual(['One'])
  })

  it('with another name are an element of that class', async () => {
    expect.hasAssertions()

    const root = await html('::::section{.quiet}\n:::cards\nA\n:::\n::::')

    expect(texts(root, 'section.cb-section.quiet > .cb-cards')).toStrictEqual(['A'])
  })

  it('of links are a row of buttons, the first set apart when asked', async () => {
    expect.hasAssertions()

    const root = await html(
      ':::actions{.primary}\n[A](/docs/usage) and [B](/docs/)\n:::\n\n:::actions\n[C](/docs/)\n:::',
    )

    expect(attributes(root, '.cb-actions .VPButton', 'class')).toStrictEqual([
      'VPButton no-icon medium brand',
      'VPButton no-icon medium alt',
      'VPButton no-icon medium alt',
    ])
    expect(texts(root, '.cb-actions')).toStrictEqual(['A B', 'C'])
  })

  it('of tabs follow the WAI-ARIA pattern, with one panel open', async () => {
    expect.hasAssertions()

    const root = await html(':::::tabs\n::::tab[One]\nOne\n::::\n::::tab[Two]\nTwo\n::::\n:::::')

    expect(attributes(root, '[role=tab]', 'aria-selected')).toStrictEqual(['true', 'false'])
    expect(attributes(root, '[role=tab]', 'aria-controls')).toStrictEqual(attributes(root, '[role=tabpanel]', 'id'))
    expect(attributes(root, '[role=tab]', 'id')).toStrictEqual(attributes(root, '[role=tabpanel]', 'aria-labelledby'))
    expect(texts(root, '.plugin-tabs > [role=tabpanel]:not([hidden])')).toStrictEqual(['One'])
  })

  it('of tabs with code are a choice between its versions', async () => {
    expect.hasAssertions()

    const root = await html(':::::tabs{.code}\n::::tab[config.json]\nOne\n::::\n::::tab[Two]\nTwo\n::::\n:::::')

    expect(attributes(root, '.vp-code-group [role=radiogroup] > input', 'checked')).toStrictEqual(['', null])
    expect(attributes(root, 'label', 'for')).toStrictEqual(attributes(root, 'input', 'id'))
    expect(texts(root, '.blocks > *')).toStrictEqual(['One', 'Two'])
  })

  it('has a badge on a line of its own without a paragraph', async () => {
    expect.hasAssertions()

    const root = await html(':badge[Core]\n\n## A part')

    expect(attributes(root, 'span.VPBadge.tip', 'dir')).toStrictEqual(['auto'])
    expect(root.querySelectorAll('p')).toHaveLength(0)
  })

  it('has a badge for a word in a line', async () => {
    expect.hasAssertions()

    expect(texts(await html('A :badge[Core]{.tip} skill, and :badge[one]'), '.VPBadge')).toStrictEqual(['Core', 'one'])
  })
})

describe('text', () => {
  it('marks up a quotation of three words or more', async () => {
    expect.hasAssertions()

    expect(texts(await html('Say "what is it" to "it".'), 'q')).toStrictEqual(['"what is it"'])
  })

  it('tells a quotation with its source from a remark', async () => {
    expect.hasAssertions()

    const root = await html('> Words.\n>\n> — Ada\n\n---\n\n> A remark.')

    expect(texts(root, 'blockquote cite')).toStrictEqual(['— Ada'])
    expect(texts(root, 'section.cb-note[role=note]')).toStrictEqual(['A remark.'])
  })

  it('names a list of tasks and each of its boxes', async () => {
    expect.hasAssertions()

    const root = await html('- [x] Read it\n- [ ] Run it')

    expect(attributes(root, 'div', 'aria-label')).toStrictEqual(['Tasks'])
    expect(attributes(root, 'input', 'aria-label')).toStrictEqual(['Read it', 'Run it'])
  })

  it('has the names of the rows in a first column without a heading', async () => {
    expect.hasAssertions()

    const root = await html('|  | A |\n| --- | --- |\n| x | 1 |\n\n| B |\n| --- |\n| y |')

    expect(texts(root, 'tbody th[scope=row]')).toStrictEqual(['x'])
    expect(texts(root, 'thead th[scope=col]')).toStrictEqual(['A'])
  })

  it('does not take the name of a host for a link', async () => {
    expect.hasAssertions()

    expect(texts(await html('It asks www.example.com for it.'), 'a')).toStrictEqual([])
  })

  it('links each heading to itself, but on the landing-style pages', async () => {
    expect.hasAssertions()

    expect(attributes(await html('## A part'), 'h2 > .header-anchor', 'href')).toStrictEqual(['#a-part'])
    expect(attributes(await html('## A part', 'docs/home/index.mdx'), 'a', 'href')).toStrictEqual([])
  })

  it('gives a heading the id that links to it have always used', async () => {
    expect.hasAssertions()

    const root = await html(
      "## 6. Test it\n\n## Step 2 — What you'll `run()`\n\n## Café\n\n## Café\n\n##### Café {#own}",
    )

    expect(attributes(root, 'h2, h5', 'id')).toStrictEqual([
      '_6-test-it',
      'step-2-—-what-you-ll-run',
      'cafe',
      'cafe-1',
      'own',
    ])
  })

  it('takes a link to a heading as GitHub writes it', async () => {
    expect.hasAssertions()

    const root = await html(
      '[1](#6-test-it) [2](#_6-test-it) [3](usage.md#a--b) [4](https://a.org/#6-c) [5](/a.pdf#page=2)',
    )

    expect(attributes(root, 'a', 'href')).toStrictEqual([
      '#_6-test-it',
      '#_6-test-it',
      '/preview/docs/usage#a-b',
      'https://a.org/#6-c',
      '/preview/a.pdf#page=2',
    ])
  })

  it('of a file outside docs/ leaves the page its own heading', async () => {
    expect.hasAssertions()

    const root = await html('# Name\n\nA <sample> here\n\n# Next\n\n<sample>\n\n<b>bold</b>', 'skills/x/SKILL.md')

    expect(root.querySelectorAll('h1')).toHaveLength(0)
    expect(attributes(root, 'h2', 'id')).toStrictEqual(['next'])
    expect(texts(root, 'p')).toStrictEqual(['A <sample> here', '<sample>', 'bold'])
  })
})

describe('code', () => {
  it('has a button to copy it, and its language', async () => {
    expect.hasAssertions()

    const root = await html('```bash\nls\n```\n\n```\nplain\n```')

    expect(attributes(root, 'pre[tabindex]', 'class').map((name) => name?.startsWith('shiki '))).toStrictEqual([
      true,
      true,
    ])
    expect(texts(root, '.language-bash, .language-text')).toHaveLength(2)
    expect(texts(root, '.lang')).toStrictEqual(['bash', 'text'])
    expect(texts(root, '.copy')).toStrictEqual(['Copy code', 'Copy code'])
  })

  it('has the word on its button on the start page, and can be the open one of a group', async () => {
    expect.hasAssertions()

    const root = await html('```bash active\nls\n```', 'docs/home/index.mdx')

    expect(texts(root, '.copy > .word')).toStrictEqual(['Copy'])
    expect(attributes(root, '.language-bash', 'class')).toStrictEqual(['language-bash active'])
  })

  it('can be the first lines of a file', async () => {
    expect.hasAssertions()

    const [code] = texts(await html('```md file=docs/README.md lines=1\n```'), 'pre')

    expect(code).toMatch(/^# .+$/u)
  })
})

describe('pictures', () => {
  it('have their size, and wait for their reader but the first', async () => {
    expect.hasAssertions()

    const root = await html(
      '![A](/img/clawbio-logo.jpeg)\n\n![B](/img/clawbio-logo.jpeg){width=22}\n\n![C](https://a.org/c.png)',
    )

    expect(attributes(root, 'img', 'src')[0]).toBe('/preview/img/clawbio-logo.jpeg')
    expect(attributes(root, 'img', 'loading')).toStrictEqual([null, 'lazy', 'lazy'])
    expect(attributes(root, 'img', 'height').map((size) => size !== null)).toStrictEqual([true, false, false])
  })

  it('wait for their reader also when the first one is further down', async () => {
    expect.hasAssertions()

    const root = await html('# Page\n\nWords.\n\n## Part\n\n![A](/img/clawbio-logo.jpeg)')

    expect(attributes(root, 'img', 'loading')).toStrictEqual(['lazy'])
  })

  it('that move are a silent clip with its poster', async () => {
    expect.hasAssertions()

    const root = await html('![What it shows](/docs/assets/design-system/chromatin.mp4)')

    expect(attributes(root, 'video', 'aria-label')).toStrictEqual(['What it shows'])
    expect(attributes(root, 'video', 'poster')).toStrictEqual(['/preview/docs/assets/design-system/chromatin.webp'])
    expect(root.querySelectorAll('video[controls][muted] > track[kind=captions]')).toHaveLength(1)
  })
})

describe('links', () => {
  it('open another site in a new tab, and say so', async () => {
    expect.hasAssertions()

    const root = await html('[Here](usage.md#a) and [there](https://a.org)')

    expect(attributes(root, 'a', 'href')).toStrictEqual(['/preview/docs/usage#a', 'https://a.org'])
    expect(attributes(root, 'a', 'target')).toStrictEqual([null, '_blank'])
    expect(texts(root, 'a')[1]).toBe('there (opens in a new tab)')
  })

  it('that lead nowhere are text in a file outside docs/', async () => {
    expect.hasAssertions()

    expect(attributes(await html('[Gone](gone.md)', 'skills/x/SKILL.md'), 'a', 'href')).toStrictEqual([null])
  })

  it.each([
    ['usage.md#install', 'docs/architecture.md', '/docs/usage#install'],
    ['../skills/pharmgx-reporter/SKILL.md', 'docs/usage.md', '/docs/skills/pharmgx-reporter'],
    ['reference/', 'docs/usage.md', 'https://github.com/ClawBio/ClawBio/blob/main/docs/reference'],
    ['../clawbio.py?x', 'docs/usage.md', 'https://github.com/ClawBio/ClawBio/blob/main/clawbio.py?x'],
    ['https://github.com/ClawBio/ClawBio/blob/main/docs/usage.md#a', 'README.md', '/docs/usage#a'],
    [
      'https://github.com/ClawBio/ClawBio/blob/main/no.py',
      'README.md',
      'https://github.com/ClawBio/ClawBio/blob/main/no.py',
    ],
    ['https://clawbio.ai/skills.html', 'README.md', '/docs/skills/'],
    ['https://docs.clawbio.ai/usage?a#b', 'README.md', '/docs/usage?a#b'],
    ['https://clawbio.ai', 'README.md', '/'],
    ['mailto:a@example.org', 'docs/usage.md', 'mailto:a@example.org'],
    ['#part', 'docs/usage.md', '#part'],
  ])('%s in %s goes to %s', (href, file, to) => {
    expect(resolve(href, file)).toBe(to)
  })

  it('to a file that is not there stop the build', () => {
    expect(() => resolve('gone.md', 'docs/usage.md')).toThrow('docs/usage.md links to gone.md, which does not exist')
  })
})

const lists = async (words: string): Promise<string[]> => {
  const root = await html(words)
  return [...root.querySelectorAll('ol')].map((list) =>
    [...list.children].map(({ children }) => children.length).join(' '),
  )
}

describe('a numbered list', () => {
  it('is one, with what is between two steps in the first of them', async () => {
    expect.hasAssertions()

    await expect(lists('1. Open it:\n\n```sh\nls\n```\n\n2. Read it\n- twice\n3. Close it')).resolves.toStrictEqual([
      '1 1 0',
    ])
  })

  it.each([
    ['a heading', '1. One\n\n### Next\n\n2. Two'],
    ['a list that does not go on from it', '1. One\n\nText.\n\n5. Five'],
    ['the end of the item it is in', '- a\n\n  1. One\n\n- b\n\n  2. Two'],
  ])('ends at %s', async (_, words) => {
    expect.hasAssertions()

    await expect(lists(words)).resolves.toHaveLength(2)
  })
})

describe('a skill’s text', () => {
  it('has a quotation with a placeholder in it in one piece', async () => {
    expect.hasAssertions()

    const root = await html('- "how specific is <gene>?"\n', 'skills/a/SKILL.md')

    expect(texts(root, 'q')).toStrictEqual(['"how specific is <gene>?"'])
  })
})
