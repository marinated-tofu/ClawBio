// Fixes the default theme's and the tabs plugin's own markup where the accessibility checks find
// fault with it (checks/a11y-visual.ts), in the server-rendered page and in the browser alike. Each
// fix is one exact piece of their source and what replaces it. When an update changes that source,
// the build stops and names the fix, so none can be lost unnoticed.
/* oxlint-disable no-template-curly-in-string -- the sources and their replacements are JavaScript template literals */
import path from 'node:path'
import type { Plugin } from 'vite'

interface Fix {
  readonly from: string
  readonly to: string
}

/** What a link that opens a new tab says after its text, to a screen reader. */
export const NEW_TAB = '(opens in a new tab)'
const newTabWords = (when: string): string => `<span v-if="${when}" class="visually-hidden"> ${NEW_TAB}</span>`

/** The fixes, by the end of the file's path in node_modules. */
export const FIXES: Readonly<Record<string, readonly Fix[]>> = {
  // Its <nav> is the landmark: an <aside> around it was a second one, without a name.
  'theme-default/components/VPSidebar.vue': [
    { from: '<aside', to: '<div' },
    { from: '</aside>', to: '</div>' },
  ],
  // The phone bar's two buttons were in no landmark.
  'theme-default/components/VPLocalNav.vue': [
    { from: '<div\n    v-if="!isHome', to: '<nav\n    aria-label="Page menus"\n    v-if="!isHome' },
    { from: '    </div>\n  </div>\n</template>', to: '    </div>\n  </nav>\n</template>' },
  ],
  // The menu is on the page only while it is open, so only then can the button point at it.
  'theme-default/components/VPLocalNavOutlineDropdown.vue': [
    { from: ':aria-controls="itemsId"', to: ':aria-controls="open ? itemsId : undefined"' },
  ],
  // A page without headings had an empty list.
  'theme-default/components/VPDocAsideOutline.vue': [
    { from: '<VPDocOutlineItem :headers', to: '<VPDocOutlineItem v-if="headers.length > 0" :headers' },
    { from: '<div\n        aria-level="2"', to: '<h2' },
    { from: '        role="heading"\n', to: '' },
    { from: '{{ resolveTitle(theme) }}\n      </div>', to: '{{ resolveTitle(theme) }}\n      </h2>' },
  ],
  // That title is a heading, and not one of the page's: the outline does not list itself.
  'theme-default/composables/outline.js': [
    { from: '.filter((el) => el.id &&', to: '.filter((el) => el.id && !el.closest("nav") &&' },
  ],
  // The site's footer is the page's one contentinfo landmark: this is a named part of the page.
  'theme-default/components/VPDocFooter.vue': [
    { from: '<footer v-if="showFooter"', to: '<section aria-label="Edit and browse" v-if="showFooter"' },
    { from: '</footer>', to: '</section>' },
  ],
  // The rule against text that only looks like a heading takes a block of its own for one.
  'theme-default/components/VPFeature.vue': [
    {
      from: '<div v-else-if="icon" class="icon" v-html="icon"></div>',
      to: '<span v-else-if="icon" class="icon" aria-hidden="true" v-html="icon"></span>',
    },
  ],
  'theme-default/components/VPLink.vue': [
    {
      from: '<slot />',
      to: `<slot />${newTabWords("tag === 'a' && (target ?? (isExternal ? '_blank' : '')) === '_blank'")}`,
    },
  ],
  'theme-default/components/VPButton.vue': [
    {
      from: '<slot>{{ text }}</slot>',
      to: `<slot>{{ text }}</slot>${newTabWords("href && (props.target ?? (isExternal ? '_blank' : '')) === '_blank'")}`,
    },
  ],
  // Every arrow was called "toggle section": each now has the name of the section it opens.
  'theme-default/components/VPSidebarItem.vue': [
    { from: '        class="link"\n', to: '' },
    { from: 'import { computed } from "vue";', to: 'import { computed, useId } from "vue";' },
    { from: 'const linkTag =', to: 'const textId = useId();\nconst linkTag =' },
    { from: '<component :is="textTag" class="text">', to: '<component :is="textTag" :id="textId" class="text">' },
    {
      from: '<component v-else :is="textTag" class="text">',
      to: '<component v-else :is="textTag" :id="textId" class="text">',
    },
    { from: 'aria-label="toggle section"', to: ':aria-labelledby="textId"' },
  ],
  // The switch's name is shown when it is pointed at, and no longer changes with its state.
  'theme-default/components/VPSwitchAppearance.vue': [
    { from: ':title="switchTitle"', to: `:title="theme.darkModeSwitchLabel || 'Appearance'"` },
    { from: `    :aria-label="theme.darkModeSwitchLabel || 'Appearance'"\n`, to: '' },
    {
      from: '<span class="vpi-sun',
      to: `<span class="visually-hidden">{{ theme.darkModeSwitchLabel || 'Appearance' }}</span>\n    <span class="vpi-sun`,
    },
  ],
  // On a phone these two are only a picture, so their name shows when they are pointed at.
  'theme-default/components/VPNavBarSearch.vue': [
    {
      from: `'local'">\n      <VPNavBarSearchButton\n        :text="algoliaOptions.translations?.button?.buttonText || 'Search'"\n        :aria-label=`,
      to: `'local'">\n      <VPNavBarSearchButton\n        :text="algoliaOptions.translations?.button?.buttonText || 'Search'"\n        :title=`,
    },
  ],
  'theme-default/components/VPNavBarHamburger.vue': [
    { from: ':aria-label="theme', to: ':title="theme' },
    {
      from: '<span class="container" aria-hidden="true">',
      to: `<span class="visually-hidden">{{ theme.mobileMenuLabel || 'Menu' }}</span>\n    <span class="container" aria-hidden="true">`,
    },
  ],
  // The code is part of the heading, not a line that only looks like one, and the text under it
  // quotes nobody.
  'theme-default/NotFound.vue': [
    { from: '<p class="code">{{ theme.notFound?.code ?? "404" }}</p>\n', to: '' },
    {
      from: '<h1 class="title">',
      to: '<h1 class="title">\n      <span class="code">{{ theme.notFound?.code ?? "404" }}</span>',
    },
    { from: '<blockquote class="quote">', to: '<p class="quote">' },
    { from: '</blockquote>', to: '</p>' },
    { from: '.code {', to: '.code {\n  display: block;\n  margin-bottom: 0.75rem;\n  letter-spacing: normal;' },
    { from: '  padding-top: 0.75rem;\n', to: '' },
  ],
  // A tab's panel is on the page only while the tab is chosen.
  'vitepress-plugin-tabs/dist/client/browser/index.js': [
    { from: 'role: "tab",', to: 'role: "tab", type: "button",' },
    {
      from: '"aria-controls": `panel-${tabLabel}-${unref(uid)}`',
      to: '"aria-controls": tabLabel === unref(selected) ? `panel-${tabLabel}-${unref(uid)}` : undefined',
    },
  ],
  'vitepress-plugin-tabs/dist/client/ssr/index.js': [
    { from: 'role="tab" class', to: 'role="tab" type="button" class' },
    {
      from: 'ssrRenderAttr("aria-controls", `panel-${tabLabel}-${unref(uid)}`)',
      to: 'ssrRenderAttr("aria-controls", tabLabel === unref(selected) ? `panel-${tabLabel}-${unref(uid)}` : undefined)',
    },
  ],
}

/** `code` with every fix made; a fix whose source is not there exactly once stops the build. */
export function applyFixes(code: string, fixes: readonly Fix[], file: string): string {
  let out = code
  for (const { from, to } of fixes) {
    const parts = out.split(from)
    if (parts.length !== 2) {
      throw new Error(`${file} has changed: update its accessibility fix in .vitepress/a11y-theme.ts (${from})`)
    }
    out = parts.join(to)
  }
  return out
}

/**
 * The tabs plugin builds element ids from tab labels: "Claude Code" would give aria-controls two ids
 * ("panel-Claude" and "Code-…").
 */
const tabIds = (code: string): string =>
  code.replaceAll(/`(tab|panel)-\$\{(tabLabel|__props\.label)\}-/gu, "`$1-${$2.replace(/\\s+/g, '-')}-")

/** The Vite plugin. */
export function accessibleTheme(): Plugin {
  return {
    name: 'clawbio:accessible-theme',
    enforce: 'pre',
    transform(code, id) {
      const file = id.split(path.sep).join('/')
      // The lazily hydrated wrappers (lazy-theme.ts) are named after the component they wrap.
      if (file.startsWith('\0')) {
        return null
      }
      const fixes = Object.entries(FIXES).find(([end]) => file.endsWith(`/${end}`))?.[1]
      return fixes ? { code: tabIds(applyFixes(code, fixes, file)), map: null } : null
    },
  }
}
