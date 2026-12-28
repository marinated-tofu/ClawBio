import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { describe, expect, it } from 'vitest'
import { QuotedText } from '../../src/components/quotes.ts'

const html = async (text: string): Promise<string> => {
  const page = await renderToString(createSSRApp({ render: () => h(QuotedText, { text }) }))
  return page.replaceAll(/<!--.*?-->/gu, '')
}

describe('the text of a skill description', () => {
  it.each([
    [
      'breaks after each slash of a long run',
      '(HIGH/MODERATE/LOW/MODIFIER)',
      '(HIGH/<wbr>MODERATE/<wbr>LOW/<wbr>MODIFIER)',
    ],
    ['keeps a short pair whole', 'nf-core/rnaseq on tumor/normal pairs', 'nf-core/rnaseq on tumor/normal pairs'],
  ])('%s', async (_, text, expected) => {
    expect.hasAssertions()

    await expect(html(text)).resolves.toBe(expected)
  })
})
