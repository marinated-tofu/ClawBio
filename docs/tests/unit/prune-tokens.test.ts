// The build step that drops design tokens a site never reads (.vitepress/prune-tokens.ts).
import { describe, expect, it } from 'vitest'
import { prune } from '../../.vitepress/prune-tokens.ts'

describe('prune', () => {
  it('keeps tokens read by a stylesheet, another kept token or a script, and drops the rest', () => {
    const tokens = ':root{--cb-a:1px;--cb-b:var(--cb-c);--cb-c:2px;--cb-d:3px;--cb-e:var(--cb-d)}.dark{--cb-f:red}'
    const page = '.x{margin:var(--cb-a);padding:var(--cb-b)}'
    const script = 'el.style.getPropertyValue("--cb-f")'

    expect(prune([tokens, page], [script])).toStrictEqual([
      ':root{--cb-a:1px;--cb-b:var(--cb-c);--cb-c:2px;}.dark{--cb-f:red}',
      page,
    ])
  })

  it('reads unminified stylesheets too', () => {
    expect(prune([':root {\n  --cb-a: 1px;\n  --cb-b: 2px;\n}\n.x { gap: var(--cb-b) }'], [])).toStrictEqual([
      ':root {\n  \n  --cb-b: 2px;\n}\n.x { gap: var(--cb-b) }',
    ])
  })
})
