// The headings of a page, read from its HTML, for the "On this page" lists that VitePress' theme
// otherwise fills in the browser.
export interface Header {
  readonly level: number
  readonly title: string
  readonly link: string
  readonly children: Header[]
}

const HEADING = /<h([1-6])\b[^>]*?\sid="([^"]+)"[^>]*>([\s\S]*?)<\/h\1>/gu
/** Parts of a heading that are not its text: the permalink and badges. */
const EXTRA =
  /<(a|span)\b[^>]*\bclass="[^"]*\b(?:VPBadge|header-anchor|footnote-ref|ignore-header)\b[^"]*"[^>]*>[\s\S]*?<\/\1>/gu
const ENTITIES: Readonly<Record<string, string>> = { amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'", nbsp: ' ' }

const textOf = (html: string): string =>
  html
    .replaceAll(EXTRA, '')
    .replaceAll(/<[^>]+>/gu, '')
    .replaceAll(/&([a-z]+|#39);/gu, (all, name: string) => ENTITIES[name] ?? all)
    .trim()

/** The first and last heading levels of an `outline` setting: a level, two levels or 'deep', or an object with one. */
function levels(outline: unknown): readonly [number, number] {
  if (typeof outline === 'object' && outline !== null && 'level' in outline) {
    return levels(outline.level)
  }
  if (outline === 'deep') {
    return [2, 6]
  }
  const [first = 2, last = first] = (Array.isArray(outline) ? outline : [outline]).filter((n) => typeof n === 'number')
  return [first, last]
}

/** The page's headings as a tree, or none when its front matter says `outline: false`. */
export function outlineOf(html: string, outline: unknown): Header[] {
  if (outline === false) {
    return []
  }
  const [first, last] = levels(outline)
  const root: Header[] = []
  const open: Header[] = []
  for (const [, level = '', id = '', inner = ''] of html.matchAll(HEADING)) {
    const header: Header = { level: Number(level), title: textOf(inner), link: `#${id}`, children: [] }
    if (header.level >= first && header.level <= last) {
      while ((open.at(-1)?.level ?? 0) >= header.level) {
        open.pop()
      }
      ;(open.at(-1)?.children ?? root).push(header)
      open.push(header)
    }
  }
  return root
}
