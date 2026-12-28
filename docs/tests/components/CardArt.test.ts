import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import CardArt from '../../src/components/CardArt.vue'

describe('card art', () => {
  it('is a drawing, or a rex', () => {
    const pictures = [{ art: 'dna' as const }, { crown: true }].map((art) =>
      mount(CardArt, { props: { card: { title: 'A', text: '', ...art } } }),
    )

    expect(pictures.map((w) => w.find('.crown').exists())).toStrictEqual([false, true])
    expect(pictures[0]?.get('path').attributes('d')).toMatch(/^M/u)
  })
})
