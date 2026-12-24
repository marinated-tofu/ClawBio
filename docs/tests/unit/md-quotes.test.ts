// Quotations and notes in Markdown (.vitepress/md-quotes.ts).
import { describe, expect, it } from 'vitest'
import { createMarkdownRenderer } from 'vitepress'
import { quotes } from '../../.vitepress/md-quotes.ts'
import { splitQuotes } from '../../.vitepress/theme/components/quotes.ts'

const md = await createMarkdownRenderer('.')
md.use(quotes)

describe('splitQuotes', () => {
  it('puts every quotation of three words or more at an odd place', () => {
    expect(splitQuotes(`Ask "what is my type?" or 'read this file now'.`)).toStrictEqual([
      'Ask ',
      '"what is my type?"',
      ' or ',
      "'read this file now'",
      '.',
    ])
  })

  it.each([`The word "warfarin"`, `the patient's own doctor's notes`, ''])('leaves %j whole', (text) => {
    expect(splitQuotes(text)).toStrictEqual([text])
  })
})

describe('quotes', () => {
  it('marks up a quotation, also one that goes on to the next line', () => {
    expect(md.render('Say "map my\nvariants now" to it.')).toContain('<q>&quot;map my\nvariants now&quot;</q>')
  })

  it('turns a block without a source into a note', () => {
    expect(md.render('> Not medical advice.')).toMatch(/<section class="cb-note" role="note">[^]*<\/section>/u)
  })

  it('keeps a block with a source as a quotation and cites it', () => {
    const html = md.render('> Biology is hard.\n>\n> — A reviewer')

    expect(html).toContain('<blockquote>')
    expect(html).toContain('<cite>— A reviewer</cite>')
  })
})
