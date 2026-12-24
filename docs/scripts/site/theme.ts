// VitePress' theme outside VitePress: what it reads from it, and the parts that must be in the page from
// the start.
import { join } from 'node:path'
import type { Plugin } from 'vite'
import { FIXES, applyFixes } from '../../.vitepress/a11y-theme.ts'
import type { Fix } from '../../.vitepress/a11y-theme.ts'
import { siteData } from '../../.vitepress/site-data.ts'

const THEME = '/vitepress/dist/client/theme-default/'
const CLIENT = join(import.meta.dirname, '../../node_modules/vitepress/dist/client/index.js')
const KEYS = join(import.meta.dirname, '../../site/theme/keys.ts')

/**
 * Every landmark of a page has its own name, which screen readers list; the theme leaves some without.
 *
 * The theme draws some parts only once the browser asks for them. As its code no longer runs there,
 * they are in the page from the start, hidden, and site/client/ shows them.
 */
const CHANGES: Readonly<Record<string, readonly Fix[]>> = {
  'components/VPNavScreen.vue': [{ from: 'v-if="open"', to: ':hidden="!open"' }],
  // What closes the sidebar on a phone: a button, for the keyboard and for screen readers.
  'components/VPBackdrop.vue': [
    {
      from: '<div v-if="show" class="VPBackdrop" />',
      to: '<section :hidden="!show" class="VPBackdrop" aria-label="Menu"><button type="button" title="Close the menu"><span class="visually-hidden">Close the menu</span></button></section>',
    },
  ],
  'components/VPLocalNavOutlineDropdown.vue': [{ from: 'v-if="open" ref="items"', to: ':hidden="!open" ref="items"' }],
  'components/VPNavMenu.vue': [
    { from: "theme.navMenuLabel || 'Main Navigation'", to: "screen ? 'Main Navigation' : 'Top Navigation'" },
  ],
  'components/VPFooter.vue': [{ from: 'class="VPFooter"', to: 'class="VPFooter" aria-label="Site"' }],
  // On a page without a sidebar or headings the bar is there once the reader has scrolled
  // (site/client/top-bar.ts). The landing-style pages show no bar under the top bar (styles.css).
  'components/VPLocalNav.vue': [
    { from: 'class="VPLocalNav"', to: 'class="VPLocalNav" :hidden="!hasLocalNav && !hasSidebar"' },
    { from: 'const { theme } = useData()', to: 'const { theme, frontmatter } = useData()' },
    {
      from: 'y.value >= navHeight.value',
      to: '!String(frontmatter.value.pageClass).split(" ").includes("cb-home")',
    },
  ],
  // The "More options" menu holds everything; site/client/top-bar.ts shows what the bar has no room for.
  'components/VPNavBarExtra.vue': [
    { from: 'overflow?.state.visibleItemCount ?? Infinity', to: '0' },
    { from: 'overflow?.state.appearance ?? true', to: 'false' },
    { from: 'overflow?.state.socialLinks ?? true', to: 'false' },
    { from: 'v-if="hasContent"', to: 'v-if="hasContent" hidden' },
  ],
  // The search box is the site's own (site/client/search.ts).
  'components/VPNavBarSearch.vue': [
    { from: 'defineAsyncComponent(() => import("./VPLocalSearchBox.vue"))', to: '() => null' },
    { from: 'defineAsyncComponent(() => import("./VPAlgoliaSearchBox.vue"))', to: '() => null' },
  ],
  // The headings come from the built page, not from the document.
  'composables/layout.js': [
    {
      from: 'headers.value = getHeaders(frontmatter.value.outline ?? theme.value.outline);\n\t});',
      to: '});\n\theaders.value = inject(HEADERS, []);',
    },
    { from: 'import { computed,', to: `import { HEADERS } from ${JSON.stringify(KEYS)};\nimport { inject, computed,` },
  ],
  // The section of the page that is open is open in the HTML too.
  'composables/sidebar.js': [
    {
      from: 'collapsible.value && item.value.collapsed)',
      to: 'collapsible.value && item.value.collapsed && !hasActiveLink$1.value)',
    },
  ],
}

/** Applies the changes, and those for the accessibility checks. */
export function builtTheme(): Plugin {
  return {
    name: 'clawbio:built-theme',
    enforce: 'pre',
    transform(code, id) {
      const [, file = ''] = id.replace(/\?.*$/u, '').split(THEME)
      const fixes = id.includes('?') ? [] : [...(CHANGES[file] ?? []), ...(FIXES[file] ?? [])]
      return fixes.length > 0 ? applyFixes(code, fixes, file) : null
    },
  }
}

/** What VitePress gives its theme: its functions for the browser, the site's settings and the switches of its own build. */
export function siteModule(): Plugin {
  return {
    name: 'clawbio:site-data',
    enforce: 'pre',
    config: () => ({ define: { __VP_LOCAL_SEARCH__: 'true', __ALGOLIA__: 'false', __VP_HASH_MAP__: '{}' } }),
    resolveId: (id, importer = '') => {
      if (id === '@siteData') {
        return '\0site-data'
      }
      return id === 'vitepress' && /\/\.vitepress\/theme\/|\/vitepress\/dist\/client\//u.test(importer) ? CLIENT : null
    },
    load: (id) => (id === '\0site-data' ? `export default ${JSON.stringify(siteData)}` : null),
  }
}
