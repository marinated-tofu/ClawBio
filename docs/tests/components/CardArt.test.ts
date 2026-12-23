// Component test for CardArt: the one picture of a card, whichever kind it has.
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import CardArt from '../../.vitepress/theme/components/CardArt.vue'

const picture = (art: object): string =>
  mount(CardArt, { props: { card: { title: 'A', text: '', ...art } } })
    .get('*')
    .element.tagName.toLowerCase()

describe('card art', () => {
  it('is a word, a command, a row of tests, a drawing or a rex', () => {
    expect(
      [{ word: 'MIT' }, { code: ['one'] }, { tests: { pass: 1, total: 2 } }, { art: 'dna' }, {}].map((art) =>
        picture(art),
      ),
    ).toStrictEqual(['p', 'pre', 'div', 'svg', 'svg'])
  })
})
