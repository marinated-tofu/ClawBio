// The design tokens as values (.vitepress/data/design-tokens.ts).
import { describe, expect, it } from 'vitest'
import { designTokens } from '../../.vitepress/data/design-tokens.ts'

const css = `
:root { --cb-palette-ink: #0a0a0a; --cb-palette-paper: #fff; --cb-space-8: 0.5rem; }
:root:not(.dark) { --cb-bg: var(--cb-palette-paper); --cb-raised: var(--cb-bg); --cb-lost: var(--cb-none); }
.dark { --cb-bg: var(--cb-palette-ink); --cb-raised: var(--cb-bg); }`

describe('design tokens', () => {
  const { light, dark } = designTokens(css)

  it('follows a role to its colour in each scheme', () => {
    expect([light['raised'], dark['raised']]).toStrictEqual(['#fff', '#0a0a0a'])
  })

  it('keeps the scales as they are written', () => {
    expect([light['space-8'], dark['space-8']]).toStrictEqual(['0.5rem', '0.5rem'])
  })

  it('has no value for a role that leads nowhere', () => {
    expect(light['lost']).toBe('')
  })
})
