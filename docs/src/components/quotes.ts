import { h } from 'vue'
import type { FunctionalComponent, VNode } from 'vue'

const QUOTED = /"[^"]+"|(?<![\p{L}\p{N}])'[^']+'(?![\p{L}\p{N}])/gu
const wordCount = (text: string): number => text.trim().split(/\s+/u).length

export function splitQuotes(text: string): string[] {
  const parts = ['']
  let from = 0
  for (const m of text.matchAll(QUOTED)) {
    if (wordCount(m[0]) >= 3) {
      parts[parts.length - 1] = text.slice(from, m.index)
      from = m.index + m[0].length
      parts.push(m[0], '')
    }
  }
  parts[parts.length - 1] = text.slice(from)
  return parts
}

/* Words joined by slashes can be longer than a line: let them break after a slash, not inside a word. */
const breakable = (text: string): (string | VNode)[] =>
  text
    .split(/(\S{24,})/u)
    .flatMap((run, n) =>
      n % 2 === 0 ? [run] : run.split(/(?<=\/)/u).flatMap((word, at) => (at === 0 ? [word] : [h('wbr'), word])),
    )

export const QuotedText: FunctionalComponent<{ text: string }> = ({ text }) =>
  splitQuotes(text).flatMap((part, n) => (n % 2 === 1 ? h('q', part) : breakable(part)))
QuotedText.props = ['text']
