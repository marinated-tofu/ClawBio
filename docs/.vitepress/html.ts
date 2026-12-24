// The last pass over each built page: what VitePress writes around the page's own content, in
// standard HTML (html-validate checks it, npm run test:html).

/** A page's HTML with its own language, plain stylesheet links and no stray spaces. */
export function tidyHtml(code: string, lang?: unknown): string {
  const html = code
    // VitePress' rel="preload stylesheet" is one word too many. As two links, the site's own is still
    // fetched first; the icons' stays one, as VitePress fills in its address only once.
    .replaceAll(
      /<link rel="preload stylesheet"(?<href> href="[^"]*\/style\.[^"]*") as="style"/gu,
      '<link rel="preload"$<href> as="style"><link rel="stylesheet"$<href>',
    )
    .replaceAll('<link rel="preload stylesheet"', '<link rel="stylesheet"')
    .replaceAll(/(?<link><link rel="stylesheet"[^>]*) as="style"/gu, '$<link>')
    .replaceAll(/(?<link><link [^>]*) crossorigin=""/gu, '$<link> crossorigin')
    // What Vue leaves of a style with nothing in it, and markdown-it's long form of a ticked box.
    .replaceAll(/(?<tag><[a-z][^<>]*) style=""/gu, '$<tag>')
    .replaceAll(/ (?<name>checked|disabled)="\k<name>"(?=[^<>]*>)/gu, ' $<name>')
    // The template's empty lines. Text that ends in spaces is inside a tag's line, so it stays.
    .replaceAll(/(?:\n[ \t]+)+(?=\n *(?:<(?:link|script|meta|style|body|div)|<\/))/gu, '')
  // A page in another language (`lang: es` front matter) says so on <html>; VitePress only takes the
  // site's or a locale's lang.
  return typeof lang === 'string' ? html.replace(/<html lang="[^"]*"/u, `<html lang="${lang}"`) : html
}
