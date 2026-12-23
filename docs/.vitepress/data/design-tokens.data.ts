// The site's design tokens (theme/tokens.css), read at build time for the design system pages.
import { readFileSync } from 'node:fs'
import { defineLoader } from 'vitepress'
import { designTokens } from './design-tokens.ts'
import type { DesignTokens } from './design-tokens.ts'

export declare const data: DesignTokens

export default defineLoader({
  watch: ['../theme/tokens.css'],
  load(): DesignTokens {
    return designTokens(readFileSync(new URL('../theme/tokens.css', import.meta.url), 'utf8'))
  },
})
