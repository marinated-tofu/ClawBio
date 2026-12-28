import { satteri } from '@astrojs/markdown-satteri'
import type { AstroUserConfig } from 'astro'
import { blocks } from './blocks.ts'
import { elementsOf } from './links.ts'
import { lists } from './lists.ts'
import { span } from './nodes.ts'
import { prose } from './prose.ts'
import { shownFiles } from './shown-files.ts'

const COMMENT_GREY = '#66707b'
const READABLE_GREY = '#484848'

export const markdown: NonNullable<AstroUserConfig['markdown']> = {
  processor: satteri({
    features: { attributes: true, directive: true, smartPunctuation: false },
    mdastPlugins: [shownFiles, lists, blocks, prose],
    hastPlugins: [elementsOf],
  }),
  shikiConfig: {
    themes: { light: 'github-light-high-contrast', dark: 'github-dark-high-contrast' },
    defaultColor: false,
    wrap: null,
    transformers: [
      {
        name: 'code-block',
        preprocess(_code, options) {
          options.colorReplacements = { 'github-light-high-contrast': { [COMMENT_GREY]: READABLE_GREY } }
        },
        root(root) {
          const { lang, meta } = this.options
          const { __raw: raw = '' } = meta ?? {}
          const language = lang === 'plaintext' ? 'text' : lang
          const copy = { type: 'button', title: 'Copy code', 'data-copied': 'Copied', class: 'copy' }
          const words = /\blanding\b/u.test(raw) ? span('word', 'Copy') : span('visually-hidden', 'Copy code')
          const [pre] = root.children
          if (pre?.type === 'element') {
            // Astro has its own name for Shiki's class; the theme's styles have Shiki's.
            const names = String(pre.properties['class']).replaceAll('astro-code', 'shiki')
            Object.assign(pre.properties, { class: names, tabindex: '0' })
          }
          const active = /\bactive\b/u.test(raw) ? ' active' : ''
          root.children = [
            {
              type: 'element',
              tagName: 'div',
              properties: { class: `language-${language}${active}`, dir: 'ltr' },
              children: [
                { type: 'element', tagName: 'button', properties: copy, children: [words] },
                span('lang', language),
                ...root.children,
              ],
            },
          ] as typeof root.children
        },
      },
    ],
  },
}
