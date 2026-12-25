// What Markdown writes, marked up for a screen reader: quotations, notes, tasks and tables; and code from a file.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { defineMdastPlugin } from 'satteri'
import { splitQuotes } from '../components/quotes.ts'
import { REPO } from '../site.ts'
import { element, text } from './nodes.ts'

export const prose = defineMdastPlugin({
  name: 'prose',
  // Words of three or more in quotation marks are a <q>, which a screen reader can announce.
  text(node, ctx) {
    const parts = splitQuotes(node.value)
    if (parts.length > 1) {
      ctx.replaceNode(
        node,
        parts.map((part, i) => (i % 2 === 1 ? element('q', {}, [text(part)]) : text(part))),
      )
    }
  },
  // GitHub's Markdown turns a bare www.example.com into a link; here it is the name of a host (data-handling.md).
  link(node, ctx) {
    const [name] = node.children
    if (name?.type === 'text' && node.url === `http://${name.value}`) {
      ctx.replaceNode(node, name)
    }
  },
  // A `>` block whose last paragraph is "— its source" is a quotation; any other is a note.
  blockquote(node, ctx) {
    const last = node.children.at(-1)
    const source = last?.type === 'paragraph' ? last.children[0] : undefined
    if (last?.type === 'paragraph' && source?.type === 'text' && source.value.startsWith('— ')) {
      ctx.setField(last, 'children', [element('cite', {}, last.children)] as never)
    } else {
      ctx.setField(node, 'data', { hName: 'section', hProperties: { class: 'remark', role: 'note' } })
    }
  },
  list(node, ctx) {
    if (node.children.some(({ checked }) => typeof checked === 'boolean')) {
      ctx.wrapNode(node, element('div', { role: 'group', 'aria-label': 'Tasks' }, []) as never)
    }
  },
  // An empty first heading cell: the first column has the names of the rows.
  table({ children: [head, ...rows] }, ctx) {
    if (head?.children[0]?.children.length !== 0) {
      return
    }
    for (const [i, cell] of head.children.entries()) {
      ctx.setField(cell, 'data', i === 0 ? { hName: 'td' } : { hProperties: { scope: 'col' } })
    }
    for (const row of rows) {
      const [first] = row.children
      if (first) {
        ctx.setField(first, 'data', { hName: 'th', hProperties: { scope: 'row' } })
      }
    }
  },
  // As in ```py file=skills/x/y.py lines=16: the first lines of a file of the repository
  code(node, ctx) {
    const [, file, lines] = /\bfile=(\S+) lines=(\d+)/u.exec(node.meta ?? '') ?? []
    if (file !== undefined) {
      ctx.setField(node, 'value', readFileSync(join(REPO, file), 'utf8').split('\n').slice(0, Number(lines)).join('\n'))
    }
  },
})
