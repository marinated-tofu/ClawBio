// The ARIA fixes to VitePress' own parts (.vitepress/theme-aria.ts): each patch applies to the
// installed version of its file, and a patch whose source text has gone fails loudly.
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { createMarkdownRenderer } from 'vitepress'
import { PATCHES, applyPatches, ariaPatches, codeGroupGroup } from '../../.vitepress/theme-aria.ts'

const MODULES = path.join(import.meta.dirname, '..', '..', 'node_modules')

describe('applyPatches', () => {
  it.each(PATCHES.map((p) => [p.file, p] as const))('patches the installed %s', (_file, patch) => {
    const id = path.join(MODULES, patch.file)
    const patched = applyPatches(id, readFileSync(id, 'utf8'))

    expect(patched).toContain(patch.to)
  })

  it('leaves other modules and Vue sub-requests alone', () => {
    expect(applyPatches('/x/node_modules/vue/index.js', 'code')).toBeNull()
    expect(
      applyPatches('/x/vitepress/dist/client/theme-default/components/VPNavBarHamburger.vue?vue&type=style', 'css'),
    ).toBeNull()
  })

  it('fails when a patch no longer finds its source text', () => {
    expect(() => applyPatches('/x/a.vue', 'nothing here', [{ file: 'a.vue', from: 'gone', to: 'x' }])).toThrow(
      /not found/u,
    )
  })

  it('runs as a pre-transform Vite plugin', () => {
    const plugin = ariaPatches()
    const transform = plugin.transform as (code: string, id: string) => string | null

    expect(plugin.enforce).toBe('pre')
    expect(transform('x', '/x/other.js')).toBeNull()
  })
})

describe('codeGroupGroup', () => {
  it('makes the code group choices a named radio group', async () => {
    expect.hasAssertions()

    const md = await createMarkdownRenderer(MODULES, {})
    codeGroupGroup(md)
    const html = md.render('::: code-group\n\n```sh [npm]\nnpm i\n```\n\n```sh [pnpm]\npnpm i\n```\n\n:::\n')

    expect(html).toContain('<div class="tabs" role="radiogroup" aria-label="Code variants">')
  })

  it('fails when VitePress no longer has the code group rule', () => {
    expect(() => {
      codeGroupGroup({ renderer: { rules: {} } } as unknown as Parameters<typeof codeGroupGroup>[0])
    }).toThrow(/code-group/u)
  })
})
