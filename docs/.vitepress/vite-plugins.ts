// The docs' own Vite plugins: the default theme's markup fixed (a11y-theme.ts), lazily hydrated default-theme parts (lazy-theme.ts, runtime in
// theme/lazy-hydration.ts), unused default-theme components left out (theme-trim.ts) and unused
// design tokens dropped from the output (prune-tokens.ts).
import type { Plugin } from 'vite'
import { accessibleTheme } from './a11y-theme.ts'
import { lazyTheme } from './lazy-theme.ts'
import { pruneTokens } from './prune-tokens.ts'
import { trimTheme } from './theme-trim.ts'

/** The plugins, in the order config.ts lists them. */
export function docsPlugins(): Plugin[] {
  return [
    accessibleTheme(),
    lazyTheme(['VPDocAside', 'VPDocFooter', 'VPNav', 'VPSidebarGroup']),
    trimTheme(),
    pruneTokens(),
  ]
}
