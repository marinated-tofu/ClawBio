import { defineAsyncComponent } from 'vue'
import type { Theme } from 'vitepress'
// System fonts, as on clawbio.ai and docs.clawbio.ai: no Inter download.
import DefaultTheme from 'vitepress/theme-without-fonts'
import { enhanceAppWithTabs } from 'vitepress-plugin-tabs/client'
import 'virtual:group-icons.css'
import './styles.css'
import SkillStatus from './components/SkillStatus.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app)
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
  },
} satisfies Theme
