// Numbered lists that something interrupts (.vitepress/md-lists.ts).
import { describe, expect, it } from 'vitest'
import { createMarkdownRenderer } from 'vitepress'
import { lists } from '../../.vitepress/md-lists.ts'

const md = await createMarkdownRenderer('.')
md.use(lists)
const tags = (html: string): string => (html.match(/<\/?(?:ol|ul|li|h3)\b[^>]*>/gu) ?? []).join('')

describe('lists', () => {
  it('puts what is between two steps into the first one', () => {
    expect(tags(md.render('1. Open it:\n\n```sh\nls\n```\n\n2. Read it\n- twice\n3. Close it'))).toBe(
      '<ol><li></li><li><ul><li></li></ul></li><li></li></ol>',
    )
  })

  it.each([
    ['a heading', '1. One\n\n### Next\n\n2. Two'],
    ['a list that does not go on from it', '1. One\n\nText.\n\n5. Five'],
  ])('keeps lists apart when %s is between them', (_, text) => {
    expect(md.render(text).match(/<ol/gu)).toHaveLength(2)
  })

  it('does not join a list to one in another item', () => {
    expect(md.render('- a\n\n  1. One\n\n- b\n\n  2. Two').match(/<ol/gu)).toHaveLength(2)
  })

  it('puts a list of tasks in a named group, and only that', () => {
    expect(md.render('- [ ] Write it\n- [x] Read it')).toMatch(
      /<div role="group" aria-label="Tasks"><ul class="task-list-container">[^]*<\/ul>\n?<\/div>/u,
    )
    expect(md.render('- Write it')).not.toContain('role="group"')
  })
})
