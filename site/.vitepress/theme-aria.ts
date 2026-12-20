// ARIA fixes to VitePress' own parts, applied to their source as the docs build reads it, so the
// parts keep VitePress' look and behaviour (no fork). Each one closes a gap that
// checks/e2e/apg.spec.ts tests against the WAI-ARIA Authoring Practices:
//   - VPNavBarHamburger: the open phone menu's button names its panel (aria-controls).
//   - VPLocalSearchBox: the search input is a combobox (role, aria-expanded) over its result list;
//     VitePress already sets aria-controls and aria-activedescendant.
//   - vitepress-plugin-tabs: Home and End move to the first and last tab.
//   - ::: code-group (codeGroupGroup, a Markdown renderer rule): the choices are a named radio group.
// A patch whose source text is no longer there fails the build, so an upgrade cannot drop it silently.
import type { Plugin } from 'vite'
import type { MarkdownRenderer } from 'vitepress'

interface Patch {
  /** The end of the module's path. */
  readonly file: string
  readonly from: string
  readonly to: string
}

/** Vite module ids use / on every platform. */
const THEME = 'vitepress/dist/client/theme-default/components/'

export const PATCHES: readonly Patch[] = [
  {
    file: `${THEME}VPNavBarHamburger.vue`,
    from: ':aria-expanded="active"',
    // VitePress renders the panel only while it is open, so the reference is there only then.
    to: ':aria-controls="active ? \'VPNavScreen\' : undefined"\n    :aria-expanded="active"',
  },
  {
    file: `${THEME}VPLocalSearchBox.vue`,
    from: '            aria-autocomplete="both"',
    to: '            role="combobox"\n            :aria-expanded="results?.length ? \'true\' : \'false\'"\n            aria-autocomplete="both"',
  },
  {
    file: 'vitepress-plugin-tabs/dist/client/browser/index.js',
    from: 'if (selectIndex !== void 0) {',
    to: 'else if (e.key === "Home") selectIndex = 0;\n\t\t\telse if (e.key === "End") selectIndex = tabLabels.value.length - 1;\n\t\t\tif (selectIndex !== void 0) {\n\t\t\t\te.preventDefault();',
  },
]

/** `code` with every patch for `id` applied; throws when a patch's source text is missing. */
export function applyPatches(id: string, code: string, patches: readonly Patch[] = PATCHES): string | null {
  // Only the module itself: Vue's sub-requests (?vue&type=style...) carry compiled parts.
  const mine = id.includes('?') ? [] : patches.filter((p) => id.endsWith(p.file))
  if (mine.length === 0) {
    return null
  }
  let text = code
  for (const p of mine) {
    if (!text.includes(p.from)) {
      throw new Error(`[clawbio:aria] ${p.file}: "${p.from}" not found; update theme-aria.ts`)
    }
    text = text.replace(p.from, p.to)
  }
  return text
}

/** The Vite plugin. */
export function ariaPatches(): Plugin {
  return {
    name: 'clawbio:aria',
    enforce: 'pre',
    transform(code, id) {
      return applyPatches(id, code)
    },
  }
}

/** ::: code-group: its choices become a radio group named "Code variants". */
export function codeGroupGroup(md: MarkdownRenderer): void {
  const open = md.renderer.rules['container_code-group_open']
  if (!open) {
    throw new Error('[clawbio:aria] VitePress no longer renders ::: code-group with container_code-group_open')
  }
  md.renderer.rules['container_code-group_open'] = (tokens, idx, opts, env, self) =>
    open(tokens, idx, opts, env, self).replace(
      '<div class="tabs">',
      '<div class="tabs" role="radiogroup" aria-label="Code variants">',
    )
}
