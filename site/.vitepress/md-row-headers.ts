import type { MarkdownRenderer } from 'vitepress'

// A Markdown table whose top-left header cell is empty is a matrix: its first column labels the rows.
// Render those cells as <th scope="row"> so screen readers announce them with each value
// (axe td-has-header; WCAG 1.3.1). Tables with a first header label are left as they are.
export function rowHeaders(md: MarkdownRenderer): void {
  md.core.ruler.push('clawbio-row-headers', (state) => {
    const t = state.tokens
    for (let i = 0; i < t.length; i++) {
      if (t[i]!.type !== 'table_open') continue
      const firstTh = t.findIndex((tok, j) => j > i && tok.type === 'th_open')
      if (firstTh < 0 || t[firstTh + 1]?.content.trim() !== '') continue
      for (let j = firstTh; j < t.length && t[j]!.type !== 'table_close'; j++) {
        if (t[j]!.type !== 'tr_open' || t[j + 1]?.type !== 'td_open') continue
        const open = t[j + 1]!
        open.type = 'th_open'
        open.tag = 'th'
        open.attrSet('scope', 'row')
        const close = t.findIndex((tok, k) => k > j + 1 && tok.type === 'td_close')
        t[close]!.type = 'th_close'
        t[close]!.tag = 'th'
      }
    }
  })
}
