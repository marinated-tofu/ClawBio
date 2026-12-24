// The last pass over a built page (.vitepress/html.ts).
import { describe, expect, it } from 'vitest'
import { tidyHtml } from '../../.vitepress/html.ts'

describe('a built page', () => {
  it('links its stylesheets and fonts in standard HTML', () => {
    const head =
      '<head>\n    \n    \n    <link rel="preload stylesheet" href="/style.a.css" as="style">\n    <link rel="preload" href="/a.woff2" as="font" crossorigin="">'

    expect(tidyHtml(head)).toBe(
      '<head>\n    <link rel="preload" href="/style.a.css" as="style"><link rel="stylesheet" href="/style.a.css">\n    <link rel="preload" href="/a.woff2" as="font" crossorigin>',
    )
  })

  it('leaves the address of the icons, which VitePress fills in once, in one link', () => {
    expect(tidyHtml('<link rel="preload stylesheet" href="/vp-icons.css" as="style">')).toBe(
      '<link rel="stylesheet" href="/vp-icons.css">',
    )
  })

  it('keeps the spaces inside code', () => {
    const code = '<pre>a\n  \n  b</pre>'

    expect(tidyHtml(code)).toBe(code)
  })

  it('writes attributes that say nothing more in their short form', () => {
    expect(tidyHtml('<svg style="" role="img"><input checked="checked" disabled="disabled">')).toBe(
      '<svg role="img"><input checked disabled>',
    )
  })

  it('says its own language', () => {
    expect(tidyHtml('<html lang="en-GB" dir="ltr">', 'es')).toBe('<html lang="es" dir="ltr">')
    expect(tidyHtml('<html lang="en-GB">')).toBe('<html lang="en-GB">')
  })
})
