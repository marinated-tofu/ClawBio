// ESLint covers what oxlint cannot: Vue templates, Vue accessibility, and the
// typescript-eslint type-aware rules oxlint has no port of. Every rule oxlint already
// runs (from .oxlintrc.json) is switched off at the end via eslint-plugin-oxlint.
// `npm run lint:design` runs the design-token rules in eslint.design.config.ts.
import js from '@eslint/js'
import oxlint from 'eslint-plugin-oxlint'
import pluginVue from 'eslint-plugin-vue'
import vueA11y from 'eslint-plugin-vuejs-accessibility'
import { defineConfig } from 'eslint/config'
import globals from 'globals'
import tseslint from 'typescript-eslint'

export const ignores = [
  '.vitepress/dist/**',
  '.vitepress/cache/**',
  'home/.vitepress/dist/**',
  'home/.vitepress/cache/**',
  '.vitepress/generated/**',
  'node_modules/**',
  'coverage/**',
  'test-results/**',
  // Browser-audit reports (checks/*.ts write to .cache/test-results).
  '.cache/**',
  // The staged site and redirect bundle (npm run build).
  '.output/**',
  'redirects-dist/**',
  'public/**',
]

export default defineConfig(
  { ignores },
  js.configs.recommended,
  tseslint.configs.strictTypeChecked,
  tseslint.configs.stylisticTypeChecked,
  // recommended includes the perf/correctness template rules: vue/no-use-v-if-with-v-for,
  // vue/require-v-for-key, vue/valid-v-for, vue/no-mutating-props, vue/no-side-effects-in-computed-properties.
  pluginVue.configs['flat/recommended'],
  vueA11y.configs['flat/recommended'],
  // Every vuejs-accessibility rule as an error, not only the recommended set.
  { rules: Object.fromEntries(Object.keys(vueA11y.rules).map((r) => [`vuejs-accessibility/${r}`, 'error'])) },
  {
    languageOptions: {
      globals: { ...globals.browser, ...globals.node },
      parserOptions: {
        parser: tseslint.parser,
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
        extraFileExtensions: ['.vue'],
      },
    },
    rules: {
      // Exception: VitePress components are single-word by convention (Layout, etc.).
      'vue/multi-word-component-names': 'off',
      // Exception: layout and whitespace are Prettier's job (`npm run format:check`).
      'vue/max-attributes-per-line': 'off',
      'vue/singleline-html-element-content-newline': 'off',
      'vue/html-self-closing': 'off',
      'vue/html-indent': 'off',
      'vue/html-closing-bracket-newline': 'off',
      'vue/multiline-html-element-content-newline': 'off',
      // Extra Vue performance and correctness rules beyond `recommended`.
      'vue/no-unused-refs': 'error',
      'vue/no-useless-v-bind': 'error',
      'vue/no-unused-properties': 'error',
      'vue/require-typed-ref': 'error',
      'vue/no-ref-object-reactivity-loss': 'error',
      'vue/prefer-use-template-ref': 'error',
      'vue/require-explicit-emits': 'error',
      // Content, ClientOnly and Badge come from VitePress; SkillStatus is registered globally in theme/index.ts.
      'vue/no-undef-components': ['error', { ignorePatterns: ['^(Content|ClientOnly|Badge|SkillStatus)$'] }],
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
      // Off: contradicts the enabled no-non-null-assertion (it asks for `x!` instead of `x as T`).
      '@typescript-eslint/non-nullable-type-assertion-style': 'off',
      // Every accessibility finding fails the build. The catalog labels its inputs with
      // <label for> wrapping the control, so either nesting or an id satisfies the rule.
      'vuejs-accessibility/label-has-for': ['error', { required: { some: ['nesting', 'id'] } }],
    },
  },
  {
    // Plain JS files are not in tsconfig.json, so no type information there.
    files: ['**/*.{js,mjs,cjs}'],
    extends: [tseslint.configs.disableTypeChecked],
  },
  oxlint.buildFromOxlintConfigFile('./.oxlintrc.json'),
)
