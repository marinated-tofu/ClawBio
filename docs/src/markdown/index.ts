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
          const { lang } = this.options
          const copy = { type: 'button', class: 'copy' }
          root.children = [
            {
              type: 'element',
              tagName: 'div',
              properties: { class: 'code-block', 'data-lang': lang },
              children: [
                { type: 'element', tagName: 'button', properties: copy, children: [span('sr-only', 'Copy code')] },
                span('lang', lang === 'plaintext' ? 'text' : lang),
                ...root.children,
              ],
            },
          ] as typeof root.children
        },
      },
    ],
  },
}
