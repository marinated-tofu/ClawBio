// The accessibility fixes to the default theme and the tabs plugin (.vitepress/a11y-theme.ts).
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { FIXES, applyFixes } from '../../.vitepress/a11y-theme.ts'

const root = join(import.meta.dirname, '../../node_modules')
const source = (file: string): string =>
  readFileSync(join(root, file.startsWith('theme-default/') ? `vitepress/dist/client/${file}` : file), 'utf8')

describe('the theme fixes', () => {
  it.each(Object.entries(FIXES))('all apply to the installed %s', (file, fixes) => {
    const code = source(file)

    expect(applyFixes(code, fixes, file)).not.toBe(code)
  })

  it('stop the build when the source has changed', () => {
    expect(() => applyFixes('<nav>', [{ from: '<aside>', to: '<div>' }], 'VPSidebar.vue')).toThrow(
      'VPSidebar.vue has changed',
    )
  })

  it('stop the build when the source is there twice', () => {
    expect(() => applyFixes('<p><p>', [{ from: '<p>', to: '<div>' }], 'NotFound.vue')).toThrow('has changed')
  })
})
