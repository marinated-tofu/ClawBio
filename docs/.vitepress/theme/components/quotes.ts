// Finds the quotations in a text: words of three or more in quotation marks, which the site marks up
// as <q> (in Markdown by .vitepress/md-quotes.ts, in the lists by DataCards.vue).
import { h } from 'vue'
import type { FunctionalComponent } from 'vue'

const QUOTED = /"[^"]+"|(?<![\p{L}\p{N}])'[^']+'(?![\p{L}\p{N}])/gu
const wordCount = (text: string): number => text.trim().split(/\s+/u).length

/** A text split at its quotations: every odd part is one. */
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

/** A text with its quotations marked up. */
export const QuotedText: FunctionalComponent<{ text: string }> = ({ text }) =>
  splitQuotes(text).map((part, n) => (n % 2 === 1 ? h('q', part) : part))
QuotedText.props = ['text']
