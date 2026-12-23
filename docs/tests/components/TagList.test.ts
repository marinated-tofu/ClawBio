// Component test for TagList: tags as chips.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TagList from '../../.vitepress/theme/components/TagList.vue'

describe('tag list', () => {
  it('draws a chip for each tag, and none without tags', () => {
    const chips = mount(TagList, { props: { tags: ['a', 'b'] } }).findAll('.chip')

    expect(chips.map((c) => c.text())).toStrictEqual(['a', 'b'])
    expect(mount(TagList).find('.chip').exists()).toBe(false)
  })
})
