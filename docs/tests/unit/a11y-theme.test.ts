// The accessibility fixes to the default theme (.vitepress/a11y-theme.ts).
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { FIXES, applyFixes } from '../../.vitepress/a11y-theme.ts'

const THEME = join(import.meta.dirname, '../../node_modules/vitepress/dist/client/theme-default')
const source = (file: string): string => readFileSync(join(THEME, file), 'utf8')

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
