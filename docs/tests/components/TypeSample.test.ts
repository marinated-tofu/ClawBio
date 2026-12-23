// Component test for TypeSample: a line of text in one style of the type scale.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TypeSample from '../../.vitepress/theme/components/TypeSample.vue'

describe('type sample', () => {
  it('draws its text at the size, weight and tracking of the style', () => {
    const w = mount(TypeSample, {
      props: { text: 'Aa', type: { face: 'heading', size: 40, weight: 500, tracking: -0.05 } },
    })

    expect(w.classes()).toContain('heading')
    expect(w.find('text').attributes()).toMatchObject({
      'font-size': '40',
      'font-weight': '500',
      'letter-spacing': '-2',
    })
  })
})
