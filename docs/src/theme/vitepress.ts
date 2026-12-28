// VitePress' default theme outside VitePress, from its own package. Its files are used as they are, but for
// the changes below. Each is one exact piece of their source and what replaces it: when an update changes
// that source, the build stops and names the change, so none can be lost unnoticed.
import { fileURLToPath } from 'node:url'
import type { Plugin } from 'vite'
import { BASE } from '../site.ts'

const CHANGES: Readonly<Record<string, readonly (readonly [from: string, to: string])[]>> = {
  // The button names what it opens, and its name shows when it is pointed at.
  'components/VPNavBarHamburger.vue': [
    [':aria-expanded', 'aria-controls="VPNavScreen" :aria-expanded'],
    [':aria-label="theme', ':title="theme'],
    [
      '<span class="container" aria-hidden="true">',
      '<span class="visually-hidden">{{ theme.mobileMenuLabel || \'Menu\' }}</span>\n    <span class="container" aria-hidden="true">',
    ],
  ],
  // The skip link moves the focus too, so that Tab goes on from the text.
  'components/VPContent.vue': [['id="VPContent"', 'id="VPContent" tabindex="-1"']],
  // In the page from the start, hidden: src/scripts/menus.ts shows it. So are the parts below with `hidden`.
  'components/VPNavScreen.vue': [['v-if="open"', ':hidden="!open"']],
  // What closes the sidebar on a phone is a button, for the keyboard and for screen readers.
  'components/VPBackdrop.vue': [
    [
      '<div v-if="show" class="VPBackdrop" />',
      '<section :hidden="!show" class="VPBackdrop" aria-label="Menu"><button type="button" title="Close the menu"><span class="visually-hidden">Close the menu</span></button></section>',
    ],
  ],
  // The list ends above the window's lower edge, also while its bar is still below the top bar.
  'components/VPLocalNavOutlineDropdown.vue': [
    ['v-if="open" ref="items"', ':hidden="!open" ref="items"'],
    ["vh + 'px'", "'calc(100dvh - var(--vp-nav-height))'"],
  ],
  // Every landmark has a name of its own.
  'components/VPNavMenu.vue': [
    ["theme.navMenuLabel || 'Main Navigation'", "screen ? 'Main Navigation' : 'Top Navigation'"],
  ],
  'components/VPFooter.vue': [['class="VPFooter"', 'class="VPFooter" aria-label="Site"']],
  // On a page without a sidebar or headings, src/scripts/top-bar.ts shows this bar once the reader has scrolled.
  'components/VPLocalNav.vue': [
    ['class="VPLocalNav"', 'class="VPLocalNav" :hidden="!hasLocalNav && !hasSidebar"'],
    ['y.value >= navHeight.value', 'true'],
    ['<div\n    v-if="!isHome', '<nav\n    aria-label="Page menus"\n    v-if="!isHome'],
    ['    </div>\n  </div>\n</template>', '    </div>\n  </nav>\n</template>'],
  ],
  // "More options" holds everything; src/scripts/top-bar.ts shows what the bar has no room for.
  'components/VPNavBarExtra.vue': [
    ['overflow?.state.visibleItemCount ?? Infinity', '0'],
    ['overflow?.state.appearance ?? true', 'false'],
    ['v-if="hasContent"', 'v-if="hasContent" hidden'],
  ],
  // The bar has the site's own link to GitHub, with the number of stars, at every width that shows a link there.
  'components/VPNavSocialLinks.vue': [['v-if="theme.socialLinks"', 'v-if="screen && theme.socialLinks"']],
  // The search box is the site's own, over Pagefind (src/layouts/SearchDialog.astro).
  'components/VPNavBarSearch.vue': [
    ['defineAsyncComponent(() => import("./VPLocalSearchBox.vue"))', '() => null'],
    [
      "'local'\">\n      <VPNavBarSearchButton\n        :text=\"algoliaOptions.translations?.button?.buttonText || 'Search'\"\n        :aria-label=",
      "'local'\">\n      <VPNavBarSearchButton\n        :text=\"algoliaOptions.translations?.button?.buttonText || 'Search'\"\n        :title=",
    ],
    ['"\'/ control+k meta+k\'"\n        @click="showSearch', '"\'control+k meta+k\'"\n        @click="showSearch'],
  ],
  // The headings come from the page that is being built, not from the document.
  'composables/layout.js': [
    [
      'headers.value = getHeaders(frontmatter.value.outline ?? theme.value.outline);\n	});',
      '});\n	headers.value = frontmatter.value.outline === false ? [] : page.value.headers;',
    ],
  ],
  // The section of the open page is open in the HTML too.
  'composables/sidebar.js': [
    [
      'collapsible.value && item.value.collapsed)',
      'collapsible.value && item.value.collapsed && !hasActiveLink$1.value)',
    ],
  ],
  // Its <nav> is the landmark: an <aside> around it was a second one, without a name.
  'components/VPSidebar.vue': [
    ['<aside', '<div'],
    ['</aside>', '</div>'],
    ['ref="navEl"\n', 'ref="navEl"\n    :data-astro-transition-persist="sidebarGroups[0]?.text"\n'],
  ],
  // A page without headings had an empty list, hidden, and its title is no part of the page's own headings.
  'components/VPDocAsideOutline.vue': [
    ['<nav\n', '<nav\n    v-if="hasLocalNav"\n'],
    ['<div\n        aria-level="2"', '<p'],
    ['        role="heading"\n', ''],
    ['{{ resolveTitle(theme) }}\n      </div>', '{{ resolveTitle(theme) }}\n      </p>'],
  ],
  // The site's footer is the page's one contentinfo landmark: this is a named part of the page.
  'components/VPDocFooter.vue': [
    ['<footer v-if="showFooter"', '<section aria-label="Edit and browse" v-if="showFooter"'],
    ['</footer>', '</section>'],
  ],
  // IBM's rule against text that only looks like a heading takes a block of its own for one.
  'components/VPFeature.vue': [
    [
      '<div v-else-if="icon" class="icon" v-html="icon"></div>',
      '<span v-else-if="icon" class="icon" aria-hidden="true" v-html="icon"></span>',
    ],
  ],
  // A link that opens a new tab says so.
  'components/VPLink.vue': [
    [
      '<slot />',
      "<slot /><span v-if=\"tag === 'a' && (target ?? (isExternal ? '_blank' : '')) === '_blank'\" class=\"visually-hidden\"> (opens in a new tab)</span>",
    ],
  ],
  // Its second level is written out: Vue writes the attribute of a component's styles twice where the component is in itself.
  'components/VPDocOutlineItem.vue': [
    [
      '<template v-if="children?.length">\n        <VPDocOutlineItem :headers="children" />\n      </template>',
      '<ul v-if="children?.length" class="VPDocOutlineItem nested">\n        <li v-for="child in children">\n          <a class="outline-link" :href="child.link" :title="child.title"><bdi>{{ child.title }}</bdi></a>\n        </li>\n      </ul>',
    ],
  ],
  // Every arrow was called "toggle section": each now has the name of the section it opens.
  'components/VPSidebarItem.vue': [
    ['        class="link"\n', ''],
    ['import { computed } from "vue";', 'import { computed, useId } from "vue";'],
    ['const linkTag =', 'const textId = useId();\nconst linkTag ='],
    ['<component :is="textTag" class="text">', '<component :is="textTag" :id="textId" class="text">'],
    ['<component v-else :is="textTag" class="text">', '<component v-else :is="textTag" :id="textId" class="text">'],
    ['aria-label="toggle section"', ':aria-labelledby="textId"'],
    // The page's own title is its first heading: these came before it.
    ['hasChildren.value && props.depth < 5 ?', 'false ?'],
    ['computed(() => props.item.text && textTag.value !== "p" ? "section" : "div")', '"div"'],
  ],
  // The switch's name shows when it is pointed at, and no longer changes with its state.
  'components/VPSwitchAppearance.vue': [
    [':title="switchTitle"', ':title="theme.darkModeSwitchLabel || \'Appearance\'"'],
    ['    :aria-label="theme.darkModeSwitchLabel || \'Appearance\'"\n', ''],
    [
      '<span class="vpi-sun',
      '<span class="visually-hidden">{{ theme.darkModeSwitchLabel || \'Appearance\' }}</span>\n    <span class="vpi-sun',
    ],
  ],
  'components/VPFlyout.vue': [
    [':aria-label="label"', ':title="label"'],
    [
      '<span v-else class="vpi-ellipsis icon" aria-hidden="true" />',
      '<template v-else><span class="visually-hidden">{{ label }}</span><span class="vpi-ellipsis icon" aria-hidden="true" /></template>',
    ],
  ],
  // The code is part of the heading, and the text under it quotes nobody.
  'NotFound.vue': [
    ['<p class="code">{{ theme.notFound?.code ?? "404" }}</p>\n', ''],
    ['<h1 class="title">', '<h1 class="title">\n      <span class="code">{{ theme.notFound?.code ?? "404" }}</span>'],
    ['<blockquote class="quote">', '<p class="quote">'],
    ['</blockquote>', '</p>'],
    ['.code {', '.code {\n  display: block;\n  margin-bottom: 0.75rem;\n  letter-spacing: normal;'],
    ['  padding-top: 0.75rem;\n', ''],
  ],
  // Astro keeps the top bar, and above the sidebar, when the page changes.
  'components/VPNav.vue': [['class="VPNav"', 'class="VPNav" data-astro-transition-persist="top"']],
}

const THEME = '/vitepress/dist/client/theme-default/'

export function change(code: string, file: string): string {
  let out = code
  for (const [from, to] of CHANGES[file] ?? []) {
    const parts = out.split(from)
    if (parts.length !== 2) {
      throw new Error(`VitePress' ${file} has changed: update src/theme/vitepress.ts (${from})`)
    }
    out = parts.join(to)
  }
  return out
}

/** In a browser and in the build VitePress is this file; its name alone means its command line. */
const CLIENT = fileURLToPath(import.meta.resolve('vitepress/dist/client/index.js'))

/** The theme's styles with a note on its licence, which goes with every copy of them. */
export const credited = (css: string): string =>
  css.includes('.VPNavBar')
    ? `/*! With VitePress' default theme, MIT License: ${BASE}vitepress-license.txt */${css}`
    : css

/** The theme with the changes, and what VitePress gives it: the site's base and the switches of its own build. */
export const vitepressTheme = (): Plugin => ({
  name: 'vitepress-theme',
  enforce: 'pre',
  config: () => ({
    define: { __VP_LOCAL_SEARCH__: 'true', __ALGOLIA__: 'false', __CARBON__: 'false', __VP_HASH_MAP__: '{}' },
  }),
  resolveId: (id, importer = '') =>
    ({ '@siteData': id, vitepress: importer.includes('/vitepress/dist/client/') ? CLIENT : null })[id] ?? null,
  load: (id) => (id === '@siteData' ? `export default ${JSON.stringify({ base: BASE })}` : null),
  transform(code, id) {
    const [, file = ''] = id.split(THEME)
    return file in CHANGES ? change(code, file) : null
  },
  // Last, because the styles are made smaller without their comments.
  generateBundle: {
    order: 'post',
    handler: (_, bundle) => {
      for (const file of Object.values(bundle)) {
        if (file.type === 'asset' && file.fileName.endsWith('.css')) {
          file.source = credited(String(file.source))
        }
      }
    },
  },
})
