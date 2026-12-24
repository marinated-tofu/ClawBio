// The page around the text: VitePress' theme (top bar, sidebar, outline, footer), drawn to HTML while
// the site is built. None of its code goes to the browser; site/client/ works its controls.
import { computed, defineComponent, h, inject, provide, ref, ssrContextKey } from 'vue'
import type { App, InjectionKey } from 'vue'
import type { SiteData } from 'vitepress'
import { dataSymbol, siteDataRef } from 'vitepress/dist/client/app/data.js'
import { RouterSymbol } from 'vitepress/dist/client/app/router.js'
import type { PageData } from '../../scripts/site/pages.ts'
import Layout from '../../.vitepress/theme/Layout.vue'
import { HEADERS } from './keys.ts'
import { outlineOf } from './outline.ts'

/** What VitePress' useData() and useRouter() read. */
const DATA = dataSymbol as InjectionKey<object>
const ROUTER = RouterSymbol as InjectionKey<object>
/** The page's text. */
const TEXT: InjectionKey<{ readonly html: string; readonly searched: boolean }> = Symbol('text')

const settingOf = (settings: unknown, name: string): unknown =>
  new Map<string, unknown>(Object.entries(settings ?? {})).get(name)

/** The site's settings (scripts/site/theme.ts gives them to VitePress). */
const siteData: SiteData<unknown> = siteDataRef.value
/** The headings that the outline lists show, unless a page says otherwise. */
const OUTLINE = settingOf(siteData.themeConfig, 'outline')
const site = { site: ref(siteData), theme: ref(siteData.themeConfig), frontmatter: ref({}) }

/** The text, where the theme puts it. Only this part of a page is searched (Pagefind). */
const PageText = defineComponent(() => {
  const text = inject(TEXT)
  return () =>
    h('div', { style: { position: 'relative' }, ...(text?.searched === true ? { 'data-pagefind-body': '' } : {}) }, [
      h('div', { innerHTML: text?.html ?? '' }),
    ])
})

/** The components that VitePress registers. */
const COMPONENTS = { Content: PageText }

/** Gives an app what VitePress' components read, and lets an error in one of them fail the build. */
export function provideSite(app: App): void {
  app.provide(DATA, site)
  for (const [name, component] of Object.entries(COMPONENTS)) {
    app.component(name, component)
  }
  app.config.throwUnhandledErrorInProduction = true
}

/** The site's layout around a page's text. */
export const SiteFrame = defineComponent(
  (props: { readonly page: PageData; readonly text?: string | undefined }) => {
    // A page without text (the 404 page) has none to give.
    const { page, text = '' } = props
    const { frontmatter } = page
    const data = {
      relativePath: `${page.path}.md`,
      filePath: page.source,
      title: page.title,
      description: page.description,
      frontmatter,
      headers: [],
      isNotFound: page.path === '404',
    }
    provide(DATA, {
      ...site,
      page: ref(data),
      frontmatter: ref(frontmatter),
      params: ref<undefined>(),
      lang: ref(page.lang),
      dir: ref('ltr'),
      localeIndex: ref('root'),
      title: ref(page.heading),
      description: ref(page.description),
      isDark: computed(() => true),
    })
    const url = siteData.base + page.path.replace(/(?:^|(?<=\/))index$/u, '')
    provide(ROUTER, { route: { path: url, hash: '', query: '', data } })
    provide(HEADERS, outlineOf(text, frontmatter['outline'] ?? OUTLINE))
    provide(TEXT, { html: text, searched: page.searched })
    // The theme notes the icons it uses here; the only one is in styles.css.
    provide(ssrContextKey, { vpIcons: new Set() })
    return () => h(Layout)
  },
  { props: ['page', 'text'] },
)
