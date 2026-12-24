// Component test for DataCell: what a cell of the table holds, by its column.
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import DataCell from '../../.vitepress/theme/components/DataCell.vue'

vi.mock('../../.vitepress/theme/components/with-base.ts', () => ({ withBase: (path: string) => `/base${path}` }))

describe('data cell', () => {
  it('is the row’s heading for the title, with or without a link', () => {
    const column = { key: 'title', label: 'Skill' }
    const linked = mount(DataCell, { props: { item: { id: 'a', title: 'A', link: 'https://a.org' }, column } })
    const plain = mount(DataCell, { props: { item: { id: 'b', title: 'B' }, column } })

    expect(linked.get('th a').attributes('href')).toBe('https://a.org')
    expect(plain.get('th').text()).toBe('B')
    expect(plain.find('a').exists()).toBe(false)
  })

  it('is the item’s own text for any other column', () => {
    const item = { id: 'a', title: 'A', cells: { rate: '97.7%' } }
    const cell = mount(DataCell, { props: { item, column: { key: 'rate', label: 'Rate', numeric: true } } })

    expect(cell.get('td.num').text()).toBe('97.7%')
  })
})
