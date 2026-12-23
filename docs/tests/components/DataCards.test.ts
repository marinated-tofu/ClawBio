// Component test for DataCards: DataList's cards, on their own.
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import DataCards from '../../.vitepress/theme/components/DataCards.vue'

vi.mock('vitepress', () => ({ withBase: (path: string) => `/base${path}` }))

const Badge = { props: ['text', 'type'], template: '<span class="badge">{{ text }}</span>' }
const labels = {
  filter: '',
  search: '',
  placeholder: '',
  reset: '',
  count: '',
  list: 'Skills',
  tags: 'Tags:',
  read: 'Read {name}',
}
const items = [
  { id: 'a', title: 'A', link: '/docs/a', meta: ['v1', 'MIT'], description: 'Words.', tags: ['pgx'] },
  { id: 'b', title: 'B', badge: { text: 'MVP', type: 'tip' as const } },
  { id: 'c', title: 'C' },
]
const cards = (): ReturnType<typeof mount<typeof DataCards>> =>
  mount(DataCards, { props: { items, labels, reading: '' }, global: { components: { Badge } } })

describe('data cards', () => {
  it('shows what an item has, and nothing in place of what it has not', () => {
    const [a, b, c] = cards().findAll('.card')

    expect(a?.findAll('.meta').map((m) => m.text())).toStrictEqual(['v1', 'MIT'])
    expect(a?.get('.detail a').text()).toBe('Read A')
    expect(a?.get('.detail a').attributes('href')).toBe('/base/docs/a')
    expect(a?.get('.chips').text()).toBe('Tags:pgx')
    expect(b?.get('.meta').text()).toBe('MVP')
    expect(c?.findAll('span, p')).toHaveLength(0)
  })

  it('tells which card is being read', async () => {
    expect.hasAssertions()

    const w = cards()
    await w.get('#b').trigger('pointerenter')
    await w.get('#b').trigger('pointerleave')

    expect(w.emitted('update:reading')).toStrictEqual([['b'], ['']])
  })
})
