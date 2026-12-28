import { describe, expect, it } from 'vitest'
import { hyphenated } from '../../src/components/hyphens.ts'

describe('the long words of a card', () => {
  it('are marked where they may break, and the rest is left', () => {
    const card = {
      title: 'Variant Interpretation Workshop',
      details: 'No installation. (Intermediate)',
      link: '/docs/',
    }

    expect(hyphenated([card])).toStrictEqual([
      {
        title: 'Variant Interpre\u{AD}tation Workshop',
        details: 'No installation. (Inter\u{AD}mediate)',
        link: '/docs/',
      },
    ])
  })
})
