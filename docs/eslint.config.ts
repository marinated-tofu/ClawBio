import js from '@eslint/js'
import { configs as astroConfigs, rules as astroRules } from 'eslint-plugin-astro'
import oxlint from 'eslint-plugin-oxlint'
import pluginVue from 'eslint-plugin-vue'
import vueA11y from 'eslint-plugin-vuejs-accessibility'
import { defineConfig } from 'eslint/config'
import globals from 'globals'
import tseslint from 'typescript-eslint'

const recommendedVue = new Set(pluginVue.configs['flat/recommended'].flatMap((c) => Object.keys(c.rules ?? {})))
const vueOff: Record<string, string> = {
  'no-bare-strings-in-template': 'on below, per folder',
  'sort-keys': 'data order',
  'quote-props': 'Prettier',
  'no-template-target-blank': 'configured below',
  'v-on-handler-style': 'style only',
  'no-multiple-template-root': 'Vue 3 fragments',
  'require-name-property': 'script setup',
  'require-default-export': 'script setup',
  'require-expose': 'script setup',
  'require-emit-validator': 'type-based emits',
  'prefer-define-options': 'no options',
  'match-component-file-name': 'script setup',
  'max-props': 'configured below',
  'max-template-depth': 'configured below',
  'max-lines-per-block': 'configured below',
  'no-unsupported-features': 'configured below',
  'component-name-in-template-casing': 'configured below',
  'enforce-style-attribute': 'configured below',
  'no-undef-components': 'configured below',
  'component-api-style': 'configured below',
  'block-lang': 'configured below',
  'define-props-declaration': 'configured below',
  'define-emits-declaration': 'configured below',
  'block-order': 'configured below',
}
const vueStrict = Object.fromEntries(
  Object.entries(pluginVue.rules)
    .filter(([name]) => !recommendedVue.has(`vue/${name}`) && !/^(no-)?restricted/u.test(name) && !(name in vueOff))
    .filter(([, rule]) => {
      const { type, deprecated } = (rule as { meta?: { type?: string; deprecated?: unknown } }).meta ?? {}
      return type !== 'layout' && deprecated === undefined
    })
    .map(([name]) => [`vue/${name}`, 'error' as const]),
)

export const ignores = [
  '.astro/**',
  'node_modules/**',
  'coverage/**',
  'test-results/**',
  '.cache/**',
  '.output/**',
  'redirects-dist/**',
  'public/**/*',
  '!public/docs/presentations/',
  '!public/docs/presentations/*/',
  '!public/docs/presentations/*/*.mjs',
]

export default defineConfig(
  { ignores },
  { linterOptions: { reportUnusedDisableDirectives: 'error', reportUnusedInlineConfigs: 'error' } },
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  tseslint.configs.stylisticTypeChecked,
  pluginVue.configs['flat/recommended'],
  vueA11y.configs['flat/recommended'],
  { rules: Object.fromEntries(Object.keys(vueA11y.rules).map((r) => [`vuejs-accessibility/${r}`, 'error'])) },
  astroConfigs['flat/all'],
  astroConfigs['flat/jsx-a11y-strict'],
  {
    files: ['**/*.astro'],
    rules: {
      ...Object.fromEntries(
        Object.entries(astroRules)
          .filter(([, rule]) => rule.meta?.deprecated === undefined)
          .map(([name]) => [`astro/${name}`, 'error']),
      ),
      'astro/semi': ['error', 'never'],
    },
  },
  { files: ['**/*.vue'], rules: vueStrict },
  {
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
      parserOptions: {
        parser: tseslint.parser,
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
        extraFileExtensions: ['.vue', '.astro'],
      },
    },
    rules: {
      'vue/no-template-target-blank': ['error', { allowReferrer: true }],
      'vue/max-attributes-per-line': 'off',
      'vue/singleline-html-element-content-newline': 'off',
      'vue/html-self-closing': 'off',
      'vue/html-indent': 'off',
      'vue/html-closing-bracket-newline': 'off',
      'vue/multiline-html-element-content-newline': 'off',
      'vue/no-unused-refs': 'error',
      'vue/no-useless-v-bind': 'error',
      'vue/no-unused-properties': 'error',
      'vue/require-typed-ref': 'error',
      'vue/no-ref-object-reactivity-loss': 'error',
      'vue/prefer-use-template-ref': 'error',
      'vue/require-explicit-emits': 'error',
      // VitePress' own names for the frame and the text in it; Slide is one slide of SlideDeck.
      'vue/multi-word-component-names': ['error', { ignores: ['Layout', 'Content', 'Slide'] }],
      'vue/no-undef-components': 'error',
      'vue/component-api-style': ['error', ['script-setup']],
      'vue/block-lang': ['error', { script: { lang: 'ts' } }],
      'vue/no-v-html': 'error',
      'vue/no-undef-properties': 'error',
      'vue/no-unused-emit-declarations': 'error',
      'vue/require-typed-object-prop': 'error',
      'vue/define-props-declaration': ['error', 'type-based'],
      'vue/define-emits-declaration': ['error', 'type-based'],
      'vue/no-root-v-if': 'error',
      'vue/no-useless-mustaches': 'error',
      'vue/no-useless-concat': 'error',
      'vue/prefer-true-attribute-shorthand': 'error',
      'vue/no-required-prop-with-default': 'error',
      'vue/require-macro-variable-name': 'error',
      'vue/no-multiple-objects-in-class': 'error',
      'vue/no-static-inline-styles': 'error',
      'vue/block-order': ['error', { order: ['script', 'template', 'style'] }],
      'vue/define-macros-order': 'error',
      'vue/component-name-in-template-casing': ['error', 'PascalCase', { registeredComponentsOnly: false }],
      'vue/enforce-style-attribute': ['error', { allow: ['scoped'] }],
      'vue/max-props': ['error', { maxProps: 4 }],
      'vue/no-unsupported-features': ['error', { version: '^3.5.0' }],
      'vue/padding-line-between-blocks': 'error',
      'vue/block-tag-newline': 'error',
      'vue/html-comment-content-spacing': 'error',
      'vue/v-for-delimiter-style': 'error',
      'vue/new-line-between-multi-line-property': 'error',
      'vue/padding-lines-in-component-definition': 'error',
      'vue/padding-line-between-tags': 'off',
      // Off: contradicts the enabled no-non-null-assertion (it asks for `x!` instead of `x as T`).
      '@typescript-eslint/non-nullable-type-assertion-style': 'off',
      'vuejs-accessibility/label-has-for': ['error', { required: { some: ['nesting', 'id'] } }],
    },
  },
  {
    files: ['src/components/**/*.vue'],
    rules: {
      'vue/max-template-depth': ['error', { maxDepth: 7 }],
      'vue/max-lines-per-block': ['error', { template: 120, script: 120, style: 170 }],
    },
  },
  {
    files: ['src/components/*.vue'],
    rules: { 'vue/no-bare-strings-in-template': 'error' },
  },
  {
    files: ['**/*.{js,mjs,cjs}'],
    extends: [tseslint.configs.disableTypeChecked],
  },
  // Without its ignore list, which is oxlint's own: `ignores` above is ESLint's.
  oxlint.buildFromOxlintConfigFile('./.oxlintrc.json').filter((config) => config.rules !== undefined),
  { files: ['public/**/*.mjs'], rules: js.configs.recommended.rules },
)
