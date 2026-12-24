// VitePress' theme outside VitePress: what it reads from it, and the parts that must be in the page from the start.
import { join } from 'node:path'
import type { Plugin } from 'vite'
import { FIXES, applyFixes } from '../../.vitepress/a11y-theme.ts'
import type { Fix } from '../../.vitepress/a11y-theme.ts'
import { siteData } from '../../.vitepress/site-data.ts'

const THEME = '/vitepress/dist/client/theme-default/'
const CLIENT = join(import.meta.dirname, '../../node_modules/vitepress/dist/client/index.js')

/**
 * The theme draws some parts only once the browser asks for them. As its code no longer runs there,
 * they are in the page from the start, hidden, and site/client/ shows them. And every landmark has a name.
 */
const CHANGES: Readonly<Record<string, readonly Fix[]>> = {
  'components/VPNavBarHamburger.vue': [{ from: ':aria-expanded', to: 'aria-controls="VPNavScreen" :aria-expanded' }],
  // The skip link moves the focus too, so that Tab goes on from the text.
  'components/VPContent.vue': [{ from: 'id="VPContent"', to: 'id="VPContent" tabindex="-1"' }],
  'components/VPNavScreen.vue': [{ from: 'v-if="open"', to: ':hidden="!open"' }],
  // What closes the sidebar on a phone: a button, for the keyboard and for screen readers.
  'components/VPBackdrop.vue': [
    {
      from: '<div v-if="show" class="VPBackdrop" />',
      to: '<section :hidden="!show" class="VPBackdrop" aria-label="Menu"><button type="button" title="Close the menu"><span class="visually-hidden">Close the menu</span></button></section>',
    },
  ],
  'components/VPLocalNavOutlineDropdown.vue': [
    { from: 'v-if="open" ref="items"', to: ':hidden="!open" ref="items"' },
    // The list ends above the window's lower edge, also while its bar is still below the top bar.
    { from: "vh + 'px'", to: "'calc(100dvh - var(--vp-nav-height))'" },
  ],
  'components/VPNavMenu.vue': [
    { from: "theme.navMenuLabel || 'Main Navigation'", to: "screen ? 'Main Navigation' : 'Top Navigation'" },
  ],
  'components/VPFooter.vue': [{ from: 'class="VPFooter"', to: 'class="VPFooter" aria-label="Site"' }],
  // On a page without a sidebar or headings the bar is there once the reader has scrolled (site/client/top-bar.ts).
  'components/VPLocalNav.vue': [
    { from: 'class="VPLocalNav"', to: 'class="VPLocalNav" :hidden="!hasLocalNav && !hasSidebar"' },
    { from: 'y.value >= navHeight.value', to: 'true' },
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
  ],
  // The headings come from the Markdown, not from the document.
  'composables/layout.js': [
    {
      from: 'headers.value = getHeaders(frontmatter.value.outline ?? theme.value.outline);\n\t});',
      to: '});\n\theaders.value = frontmatter.value.outline === false ? [] : page.value.headers;',
    },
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
export const builtTheme = (): Plugin => ({
  name: 'clawbio:built-theme',
  enforce: 'pre',
  transform(code, id) {
    const [, file = ''] = id.split(THEME)
    const fixes = [...(CHANGES[file] ?? []), ...(FIXES[file] ?? [])]
    return fixes.length > 0 ? applyFixes(code, fixes, file) : null
  },
})

/** What VitePress gives its theme: its functions for the browser, the site's settings and the switches of its own build. */
export const siteModule = (): Plugin => ({
  name: 'clawbio:site-data',
  enforce: 'pre',
  config: () => ({ define: { __VP_LOCAL_SEARCH__: 'true', __ALGOLIA__: 'false', __VP_HASH_MAP__: '{}' } }),
  resolveId: (id, importer = '') => {
    const vitepress = /\/\.vitepress\/theme\/|\/vitepress\/dist\/client\//u.test(importer) ? CLIENT : null
    return { '@siteData': id, vitepress }[id] ?? null
  },
  load: (id) => (id === '@siteData' ? `export default ${JSON.stringify(siteData)}` : null),
})
