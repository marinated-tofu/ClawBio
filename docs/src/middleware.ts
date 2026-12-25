// Valid HTML from Astro's own markup: it writes the style of its islands in the middle of the text (base.css has the
// rule instead), and ends an MDX page's <hr>, <img>, <source> and <track> as XML does. It also links the stylesheets
// last in the <head>, after the fonts' preloads: with a preload before those, a slow phone paints 0.1 to 0.3 s sooner.
import { defineMiddleware } from 'astro:middleware'

const ISLAND_STYLE = /<style>astro-island,[^<]*<\/style>/u
const XML_END = /(<(?:hr|img|source|track)\b(?:[^>"]|"[^"]*")*)\/>/gu

const STYLESHEET = /<link rel="stylesheet" (href="[^"]+")>/gu
const FONT = '<link as="font"'

/** The page with a preload of each stylesheet before those of its fonts. */
const stylesFirst = (html: string): string =>
  html.replace(
    FONT,
    [...html.matchAll(STYLESHEET)].map(([, href]) => `<link as="style" ${href} rel="preload">`).join('') + FONT,
  )

export const onRequest = defineMiddleware(async (_context, render) => {
  const response = await render()
  if (response.headers.get('content-type')?.startsWith('text/html') !== true) {
    return response
  }
  const html = await response.text()
  return new Response(stylesFirst(html.replace(ISLAND_STYLE, '').replaceAll(XML_END, '$1>')), response)
})
