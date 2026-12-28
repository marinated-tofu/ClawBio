import { createSSRApp, h, resolveComponent } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { describe, expect, it } from 'vitest'
import { pageAt } from '../../src/data/pages.ts'
import { sectionOf } from '../../src/nav.ts'
import setup from '../../src/theme/app.ts'
import { Frame } from '../../src/theme/frame.ts'
import { change, credited, vitepressTheme } from '../../src/theme/vitepress.ts'
import { attributes, parse, texts } from './render.ts'

const TEXT = '<h1 id="u">Usage</h1><h2 id="one">One</h2>'
async function draw(address: string, more: object = {}): Promise<Element> {
  const page = pageAt(address)
  const headers = [{ level: 2, title: 'One', link: '#one', children: [] }]
  const props = {
    page,
    frame: 'doc' as const,
    section: sectionOf(address),
    headers,
    text: TEXT,
    ...more,
  }
  const app = createSSRApp({ render: () => h(Frame, props as never) })
  await setup(app)
  const html = await renderToString(app)
  return parse(html)
}

describe('the theme around a page’s text', () => {
  it('has the text, its headings and the sidebar with this page marked', async () => {
    expect.hasAssertions()

    const root = await draw('/docs/usage')

    expect(root.querySelector('[data-pagefind-body] > div')?.innerHTML).toBe(TEXT)
    expect(attributes(root, '.VPDocAsideOutline .outline-link', 'href')).toStrictEqual(['#one'])
    expect(attributes(root, '.VPSidebar [aria-current=page]', 'href')).toStrictEqual(['/preview/docs/usage'])
    expect(texts(root, '.edit-link-button')).toStrictEqual(['Edit this page on GitHub (opens in a new tab)'])
  })

  it('has no sidebar, list of headings or footer on a slide deck', async () => {
    expect.hasAssertions()

    const root = await draw('/', { frame: 'bare', headers: [] })

    expect(root.querySelectorAll('.VPSidebar, .outline-link, .VPFooter')).toHaveLength(0)
    expect(root.querySelectorAll('.VPNavBar')).toHaveLength(1)
  })

  it('has no text of its own in a component of the page', async () => {
    expect.hasAssertions()

    const app = createSSRApp({ render: () => h(resolveComponent('Content')) })
    await setup(app)

    await expect(renderToString(app)).resolves.toBe('<div></div>')
  })
})

describe('the changes to the theme', () => {
  it('are made where its source has them, and nowhere else', () => {
    const [before, after] = ['<div id="VPContent">', '<div id="VPContent" tabindex="-1">']

    expect(change(before, 'components/VPContent.vue')).toBe(after)
    expect(change(before, 'components/VPHero.vue')).toBe(before)
  })

  it('stop the build when an update has changed that source', () => {
    expect(() => change('<main>', 'components/VPContent.vue')).toThrow(
      "VitePress' components/VPContent.vue has changed",
    )
  })
})

describe('the licence of the theme', () => {
  const THEME = '.VPNavBar{top:0}'
  const NOTE = "/*! With VitePress' default theme, MIT License: /preview/vitepress-license.txt */"

  it('is named in the styles that have the theme in them', () => {
    expect(credited(THEME)).toBe(`${NOTE}${THEME}`)
    expect(credited('.hit{top:0}')).toBe('.hit{top:0}')
  })

  it('is named in what the build writes', () => {
    const files = {
      css: { type: 'asset', fileName: 'frame.css', source: THEME },
      text: { type: 'asset', fileName: 'frame.txt', source: THEME },
      script: { type: 'chunk', fileName: 'frame.js', code: THEME },
    }
    const { handler } = vitepressTheme().generateBundle as { handler: (options: object, bundle: object) => void }
    handler({}, files)

    expect(files.css.source).toBe(`${NOTE}${THEME}`)
    expect(files.text.source).toBe(THEME)
  })
})
