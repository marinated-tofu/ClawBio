/* Four cards in a row leave less room than these words need: after how many letters each may break. */
const BREAKS = new Map([
  ['Conversational', 8],
  ['dependencies', 8],
  ['implementation', 8],
  ['interpretation', 8],
  ['Interpretation', 8],
  ['pharmacogenomics', 8],
  ['comparison', 7],
  ['Deployment', 6],
  ['precomputed', 6],
  ['Intermediate', 5],
])
const SOFT_HYPHEN = '\u{AD}'

const hyphenate = (text: string): string =>
  text.replaceAll(/[a-z]{10,}/giu, (word) => {
    const at = BREAKS.get(word)
    return at === undefined ? word : `${word.slice(0, at)}${SOFT_HYPHEN}${word.slice(at)}`
  })

/** The cards with soft hyphens in their long words. */
export const hyphenated = <T extends { title: string; details: string }>(cards: T[]): T[] =>
  cards.map((card) => ({ ...card, title: hyphenate(card.title), details: hyphenate(card.details) }))
