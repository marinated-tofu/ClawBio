// Component test for DataTable: DataList's table, on its own.
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import DataTable from '../../.vitepress/theme/components/DataTable.vue'

vi.mock('vitepress', () => ({ withBase: (path: string) => `/base${path}` }))

const Badge = { props: ['text', 'type'], template: '<span class="badge">{{ text }}</span>' }
const columns = [
  { key: 'title', label: 'Skill' },
  { key: 'pass', label: 'Pass', numeric: true },
  { key: 'tags', label: 'Findings' },
  { key: 'badge', label: 'Status' },
]
const items = [
  { id: 'a', title: 'A', link: '/docs/a', cells: { pass: '9 / 13' }, tags: ['slow', 'odd'] },
  { id: 'b', title: 'B', badge: { text: 'Clear', type: 'tip' as const } },
]
const table = (sort: { key: string; ascending: boolean }): ReturnType<typeof mount<typeof DataTable>> =>
  mount(DataTable, { props: { items, columns, caption: 'Results', sort }, global: { components: { Badge } } })

describe('data table', () => {
  it('draws each column of an item, and leaves out what the item does not have', () => {
    const [a, b] = table({ key: '', ascending: true }).findAll('tbody tr')

    expect(a?.get('th a').attributes('href')).toBe('/base/docs/a')
    expect(a?.get('.num').text()).toBe('9 / 13')
    expect(a?.findAll('.chip').map((chip) => chip.text())).toStrictEqual(['slow', 'odd'])
    expect(b?.find('a').exists()).toBe(false)
    expect(b?.get('.badge').text()).toBe('Clear')
  })

  it('marks the sorted column, and asks for another', async () => {
    expect.hasAssertions()

    const up = table({ key: 'pass', ascending: true })
    const down = table({ key: 'pass', ascending: false })

    expect(up.findAll('thead th').map((th) => th.attributes('aria-sort'))).toStrictEqual([
      undefined,
      'ascending',
      undefined,
      undefined,
    ])
    expect(down.get('[aria-sort]').attributes('aria-sort')).toBe('descending')

    await up.get('.sort').trigger('click')

    expect(up.emitted('sort')).toStrictEqual([[columns[0]]])
  })
})
