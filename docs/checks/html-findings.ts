// What checks/html-validate.ts knows about a finding, and the start tag of its element.

export interface Finding {
  file: string
  line: number
  rule: string
  message: string
  selector: string
  element: string
}

/** Where the element that the end tag at `end` closes starts (the end tag itself when nothing opens it). */
function openingOf(html: string, end: number, name: string): number {
  const tags = [...html.slice(0, end).matchAll(new RegExp(`<(/?)${name}[\\s>]`, 'giu'))].toReversed()
  let depth = 1
  const open = tags.find((t) => {
    depth += t[1] === '/' ? 1 : -1
    return depth === 0
  })
  return open?.index ?? end
}

/**
 * The start tag of the element a finding is about. html-validate points inside the start tag (its
 * name or an attribute) or at the end tag; for an end tag, walk back to the start tag it closes.
 */
export function startTag(html: string, offset: number): string {
  const at = html.lastIndexOf('<', offset)
  const closes = /^<\/([a-z][a-z0-9-]*)/iu.exec(html.slice(at))?.[1]
  const text = html.slice(closes === undefined ? at : openingOf(html, at, closes))
  return text.slice(0, text.indexOf('>') + 1).slice(0, 300)
}
