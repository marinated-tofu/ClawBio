// Fixes the default theme's own markup where the accessibility checks find fault with it
// (checks/a11y-visual.ts), as the pages are built (scripts/site/theme.ts). Each fix is one exact piece
// of their source and what replaces it. When an update changes that source, the build stops and names
// the fix, so none can be lost unnoticed.
export interface Fix {
  readonly from: string
  readonly to: string
}

/** What a link that opens a new tab says after its text, to a screen reader. */
export const NEW_TAB = '(opens in a new tab)'
const newTabWords = (when: string): string => `<span v-if="${when}" class="visually-hidden"> ${NEW_TAB}</span>`

/** The fixes, by the file's path in the theme. */
export const FIXES: Readonly<Record<string, readonly Fix[]>> = {
  // Its <nav> is the landmark: an <aside> around it was a second one, without a name.
  'components/VPSidebar.vue': [
    { from: '<aside', to: '<div' },
    { from: '</aside>', to: '</div>' },
  ],
  // The phone bar's two buttons were in no landmark.
  'components/VPLocalNav.vue': [
    { from: '<div\n    v-if="!isHome', to: '<nav\n    aria-label="Page menus"\n    v-if="!isHome' },
    { from: '    </div>\n  </div>\n</template>', to: '    </div>\n  </nav>\n</template>' },
  ],
  // A page without headings had an empty list.
  'components/VPDocAsideOutline.vue': [
    { from: '<VPDocOutlineItem :headers', to: '<VPDocOutlineItem v-if="headers.length > 0" :headers' },
    { from: '<div\n        aria-level="2"', to: '<h2' },
    { from: '        role="heading"\n', to: '' },
    { from: '{{ resolveTitle(theme) }}\n      </div>', to: '{{ resolveTitle(theme) }}\n      </h2>' },
  ],
  // The site's footer is the page's one contentinfo landmark: this is a named part of the page.
  'components/VPDocFooter.vue': [
    { from: '<footer v-if="showFooter"', to: '<section aria-label="Edit and browse" v-if="showFooter"' },
    { from: '</footer>', to: '</section>' },
  ],
  // The rule against text that only looks like a heading takes a block of its own for one.
  'components/VPFeature.vue': [
    {
      from: '<div v-else-if="icon" class="icon" v-html="icon"></div>',
      to: '<span v-else-if="icon" class="icon" aria-hidden="true" v-html="icon"></span>',
    },
  ],
  'components/VPLink.vue': [
    {
      from: '<slot />',
      to: `<slot />${newTabWords("tag === 'a' && (target ?? (isExternal ? '_blank' : '')) === '_blank'")}`,
    },
  ],
  'components/VPButton.vue': [
    {
      from: '<slot>{{ text }}</slot>',
      to: `<slot>{{ text }}</slot>${newTabWords("href && (props.target ?? (isExternal ? '_blank' : '')) === '_blank'")}`,
    },
  ],
  // Every arrow was called "toggle section": each now has the name of the section it opens.
  'components/VPSidebarItem.vue': [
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
  'components/VPSwitchAppearance.vue': [
    { from: ':title="switchTitle"', to: `:title="theme.darkModeSwitchLabel || 'Appearance'"` },
    { from: `    :aria-label="theme.darkModeSwitchLabel || 'Appearance'"\n`, to: '' },
    {
      from: '<span class="vpi-sun',
      to: `<span class="visually-hidden">{{ theme.darkModeSwitchLabel || 'Appearance' }}</span>\n    <span class="vpi-sun`,
    },
  ],
  // On a phone these two are only a picture, so their name shows when they are pointed at.
  'components/VPNavBarSearch.vue': [
    {
      from: `'local'">\n      <VPNavBarSearchButton\n        :text="algoliaOptions.translations?.button?.buttonText || 'Search'"\n        :aria-label=`,
      to: `'local'">\n      <VPNavBarSearchButton\n        :text="algoliaOptions.translations?.button?.buttonText || 'Search'"\n        :title=`,
    },
  ],
  'components/VPFlyout.vue': [
    { from: ':aria-label="label"', to: ':title="label"' },
    {
      from: '<span v-else class="vpi-ellipsis icon" aria-hidden="true" />',
      to: '<template v-else><span class="visually-hidden">{{ label }}</span><span class="vpi-ellipsis icon" aria-hidden="true" /></template>',
    },
  ],
  'components/VPNavBarHamburger.vue': [
    { from: ':aria-label="theme', to: ':title="theme' },
    {
      from: '<span class="container" aria-hidden="true">',
      to: `<span class="visually-hidden">{{ theme.mobileMenuLabel || 'Menu' }}</span>\n    <span class="container" aria-hidden="true">`,
    },
  ],
  // The code is part of the heading, not a line that only looks like one, and the text under it
  // quotes nobody.
  'NotFound.vue': [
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
}

/** `code` with every fix made; a fix whose source is not there exactly once stops the build. */
export function applyFixes(code: string, fixes: readonly Fix[], file: string): string {
  let out = code
  for (const { from, to } of fixes) {
    const parts = out.split(from)
    if (parts.length !== 2) {
      throw new Error(
        `VitePress' ${file} has changed: update its fix in .vitepress/a11y-theme.ts or scripts/site/theme.ts (${from})`,
      )
    }
    out = parts.join(to)
  }
  return out
}
