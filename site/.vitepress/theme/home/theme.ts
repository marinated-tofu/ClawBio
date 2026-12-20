// Theme of the root pages (home/.vitepress): no VitePress default theme, only the tokens, the
// pages' own stylesheets and a layout that renders the page named in each page's frontmatter.
import type { Theme } from 'vitepress'
import '../tokens.css'
import './styles/base.css'
import './styles/shared.css'
import HomeLayout from './HomeLayout.vue'

export default { Layout: HomeLayout } satisfies Theme
