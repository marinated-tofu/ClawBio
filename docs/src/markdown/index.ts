// The site's Markdown: what Astro does itself, the plugins of this folder, and the copy button of a code block.
import { satteri, satteriHeadingIdsPlugin } from '@astrojs/markdown-satteri'
import type { AstroUserConfig } from 'astro'
import { blocks } from './blocks.ts'
import { elementsOf } from './links.ts'
import { lists } from './lists.ts'
import { span } from './nodes.ts'
import { prose } from './prose.ts'
import { shownFiles } from './shown-files.ts'

export const markdown: NonNullable<AstroUserConfig['markdown']> = {
  processor: satteri({
    features: { attributes: true, directive: true, smartPunctuation: false },
    mdastPlugins: [shownFiles, lists, blocks, prose],
    // The ids come first, for the headings' own links.
    hastPlugins: [satteriHeadingIdsPlugin(), elementsOf],
  }),
  shikiConfig: {
    // GitHub's own high-contrast colours: 7:1 or more on the code block (WCAG 2.2 1.4.6), once its light
    // comments, at 5:1, take the site's quiet text colour.
    themes: { light: 'github-light-high-contrast', dark: 'github-dark-high-contrast' },
    // Both schemes' colours as variables: prose.css picks one.
    defaultColor: false,
    // The stylesheet prose.css scrolls a long line.
    wrap: null,
    transformers: [
      {
        name: 'code-block',
        preprocess(_code, options) {
          options.colorReplacements = { 'github-light-high-contrast': { '#66707b': '#484848' } }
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
