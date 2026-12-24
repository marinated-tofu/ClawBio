// Quotations and notes in Markdown, by what they are:
//   - words of three or more in "quotation marks" are a <q>, which a screen reader can announce. The
//     marks stay in the text (styles.css turns off the ones a browser would add);
//   - a `>` block whose last paragraph is "— its source" is a <blockquote>, with the source in a <cite>;
//     any other is a note.
import type { MarkdownRenderer } from 'vitepress'
import { splitQuotes } from './theme/components/quotes.ts'

type Token = ReturnType<MarkdownRenderer['parse']>[number]

interface Block {
  readonly open: Token
  readonly close: Token
  /** The paragraph that names the source, when the last one does. */
  readonly source: Token | undefined
}

/** Every `>` block. */
function blocks(tokens: readonly Token[]): Block[] {
  return tokens.flatMap((open, i) => {
    if (open.type !== 'blockquote_open') {
      return []
    }
    const end = tokens.findIndex((t, k) => k > i && t.type === 'blockquote_close' && t.level === open.level)
    const close = tokens[end]
    const last = tokens.slice(i, end).findLast((t) => t.type === 'inline')
    return close ? [{ open, close, source: last?.content.startsWith('— ') === true ? last : undefined }] : []
  })
}

/** The tokens with each run of text and line ends as one text: a quotation may go on to the next line. */
function joined(children: readonly Token[]): Token[] {
  const out: Token[] = []
  for (const child of children) {
    const text = child.type === 'softbreak' ? '\n' : child.content
    const last = out.at(-1)
    if (last?.type === 'text' && (child.type === 'text' || child.type === 'softbreak')) {
      last.content += text
    } else {
      out.push(child)
    }
  }
  return out
}

/** A markdown-it plugin. */
export function quotes(md: MarkdownRenderer): void {
  md.core.ruler.push('clawbio_quotes', (state) => {
    for (const { open, close, source } of blocks(state.tokens)) {
      if (source) {
        const cite = [new state.Token('cite_open', 'cite', 1), new state.Token('cite_close', 'cite', -1)] as const
        source.children = [cite[0], ...(source.children ?? []), cite[1]]
      } else {
        open.tag = 'section'
        open.attrSet('class', 'cb-note')
        open.attrSet('role', 'note')
        close.tag = 'section'
      }
    }
    for (const inline of state.tokens.filter((t) => t.type === 'inline')) {
      inline.children = joined(inline.children ?? []).flatMap((child) => {
        const parts = child.type === 'text' ? splitQuotes(child.content) : []
        if (parts.length < 2) {
          return [child]
        }
        return parts.flatMap((part, i) => {
          const text = new state.Token('text', '', 0)
          text.content = part
          return i % 2 === 1 ? [new state.Token('q_open', 'q', 1), text, new state.Token('q_close', 'q', -1)] : [text]
        })
      })
    }
  })
}
