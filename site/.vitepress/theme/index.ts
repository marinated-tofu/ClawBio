import { defineAsyncComponent } from 'vue'
import { useData } from 'vitepress'
import type { Theme } from 'vitepress'
// System fonts, as on clawbio.ai and docs.clawbio.ai: no Inter download.
import DefaultTheme from 'vitepress/theme-without-fonts'
import { enhanceAppWithTabs } from 'vitepress-plugin-tabs/client'
import 'virtual:group-icons.css'
import './styles.css'
import SkillStatus from './components/SkillStatus.vue'
import Layout from './home/ThemeLayout.vue'
import { searchDialog } from './a11y/search-dialog.ts'
import { instantToggle } from './appearance.ts'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app)
    app.provide('toggle-appearance', instantToggle(app.runWithContext(useData).isDark))
    // Loaded only on the pages that use them: SkillCatalog carries skills.json (88 KB), which every
    // other page would otherwise download and parse inside the theme chunk (Lighthouse TBT).
    app.component(
      'BenchmarkBoard',
      defineAsyncComponent(() => import('./components/BenchmarkBoard.vue')),
    )
    app.component(
      'SkillCatalog',
      defineAsyncComponent(() => import('./components/SkillCatalog.vue')),
    )
    app.component('SkillStatus', SkillStatus)
    // Custom layouts (frontmatter `layout: home` and `layout: root-page`; Vue resolves the names), as
    // vite.dev's: the docs home and the root pages.
    app.component(
      'Home',
      defineAsyncComponent(() => import('./home/DocsHomeLayout.vue')),
    )
    app.component(
      'RootPage',
      defineAsyncComponent(() => import('./home/RootPageLayout.vue')),
    )
    // The search box as a WAI-ARIA modal dialog, with focus returned on close (browser only).
    if (typeof document !== 'undefined') {
      searchDialog()
    }
  },
} satisfies Theme
