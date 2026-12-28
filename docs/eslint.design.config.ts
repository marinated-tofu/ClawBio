import pluginVue from 'eslint-plugin-vue'
import { defineConfig } from 'eslint/config'
import tseslint from 'typescript-eslint'
import { ignores } from './eslint.config.ts'

const RAW_COLOUR = String.raw`/#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?|hwb|oklch|oklab|lab|lch)\(/`
const message = 'Use a design token (a theme class or var(--cb-*)) instead of a raw colour.'

export default defineConfig(
  { ignores },
  {
    files: ['src/{components,scripts}/**/*.{ts,vue}'],
    plugins: { vue: pluginVue },
    languageOptions: {
      parser: pluginVue.configs['flat/base'][1]?.languageOptions?.['parser'],
      parserOptions: { parser: tseslint.parser, extraFileExtensions: ['.vue'] },
    },
    rules: {
      'vue/no-static-inline-styles': ['error', { allowBinding: false }],
      'vue/no-restricted-v-bind': ['error', { argument: 'style', message: 'No inline styles; add a class.' }],
      'vue/no-restricted-class': ['error', String.raw`/\[.+\]/`],
      'vue/no-restricted-static-attribute': [
        'error',
        ...['fill', 'stroke', 'color', 'bgcolor', 'stop-color'].map((key) => ({ key, value: RAW_COLOUR, message })),
      ],
      'no-restricted-syntax': [
        'error',
        { selector: `Literal[value=${RAW_COLOUR}]`, message },
        { selector: `TemplateElement[value.raw=${RAW_COLOUR}]`, message },
      ],
      'vue/no-restricted-syntax': [
        'error',
        { selector: `Literal[value=${RAW_COLOUR}]`, message },
        { selector: `TemplateElement[value.raw=${RAW_COLOUR}]`, message },
      ],
    },
  },
)
