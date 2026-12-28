import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import StatTile from '../../src/components/StatTile.vue'

describe('stat tile', () => {
  it('adds up the parts and shares out the ticks', () => {
    const parts = [
      { name: 'A', value: 900 },
      { name: 'B', value: 300 },
    ]
    const w = mount(StatTile, { props: { title: 'Runs', parts } })

    expect(w.find('.total').text()).toBe('1,200')
    expect(w.findAll('.meter .ink-1')).toHaveLength(45)
    expect(w.findAll('.meter .ink-2')).toHaveLength(15)
  })
})
