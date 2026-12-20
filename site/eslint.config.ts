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

// ---- Vue component structure (strict). Begin block. -------------------------------------------
// `flat/recommended` is eslint-plugin-vue's strongest preset. On top of it, every rule the plugin
// leaves uncategorised is switched on as an error, except layout rules (Prettier formats), the
// no-restricted-* family (they do nothing without a project-specific list) and the rules below,
// each turned off with its reason. Rules that need a limit are configured in the block further down.
const recommendedVue = new Set(pluginVue.configs['flat/recommended'].flatMap((c) => Object.keys(c.rules ?? {})))
const vueOff: Record<string, string> = {
  // The site is English-only with no i18n layer; every template string would be flagged.
  'no-bare-strings-in-template': 'no i18n',
  // Object keys follow the data they mirror (catalog JSON, frontmatter), not the alphabet (same as oxlint's sort-keys).
  'sort-keys': 'data order',
  // Class order in templates follows the BEM-ish block, element, modifier reading order, not the alphabet.
  'static-class-names-order': 'reading order',
  // Quoting of keys is Prettier's job (quoteProps: as-needed).
  'quote-props': 'Prettier',
  // Every target=_blank link on the root pages is to a trusted first-party or partner site, and
  // browsers have implied rel=noopener for target=_blank since 2021; noreferrer would drop the
  // referrer the event partners use for attribution.
  'no-template-target-blank': 'implied noopener',
  // The ported decks and marketplace call small inline handlers ("step(1)", "open = false"); the rule's
  // two styles (method vs inline function) disagree across files with no readability gain.
  'v-on-handler-style': 'style only',
  // The decks and workshop pages pass small static objects ({ slide: 2, part: 1 }) and arrays to
  // their slide components; the rule's alternative, a named constant per call site, scatters slide
  // content away from the slide.
  'no-literals-in-template': 'static slide data',
  // Vue 3 supports multi-root (fragment) templates; RepoRows renders a table row and its detail
  // row, which must be siblings inside <tbody>. Attribute fallthrough is checked by
  // vue/no-duplicate-attr-inheritance.
  'no-multiple-template-root': 'Vue 3 fragments',
  // One-prop presentational components (SkillStatus, ContributorGrid) whose prop name is its doc.
  'require-prop-comment': 'self-describing props',
  // `:class="['a', b]"` keeps a component's whole class list in one place; splitting static from
  // dynamic classes is a style preference with no runtime effect.
  'prefer-separate-static-class': 'style only',
  // The site has no <script> options API components; `name` is not needed with <script setup>.
  'require-name-property': 'script setup',
  'require-default-export': 'script setup',
  // script setup components expose nothing by design; the rule would demand an empty defineExpose().
  'require-expose': 'script setup',
  // Option-API only rules: superseded by define-props-declaration: type-based.
  'require-emit-validator': 'type-based emits',
  'prefer-define-options': 'no options',
  // match-component-file-name needs a `name` option, which script setup components do not have;
  // the file-name convention is checked by tests/unit/vue-structure.test.ts instead.
  'match-component-file-name': 'see vue-structure.test.ts',
  // These are configured with a limit or an option in the rules block below.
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
    .filter(([name, rule]) => {
      const { meta } = rule as { meta?: { type?: string; deprecated?: unknown } }
      return (
        !recommendedVue.has(`vue/${name}`) &&
        meta?.type !== 'layout' &&
        meta?.deprecated === undefined &&
        !/^(no-)?restricted/u.test(name) &&
        !(name in vueOff)
      )
    })
    .map(([name]) => [`vue/${name}`, 'error' as const]),
)
// ---- Vue component structure. End block. ------------------------------------------------------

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
  // Every uncategorised eslint-plugin-vue rule (see vueStrict above).
  { files: ['**/*.vue'], rules: vueStrict },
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
      // ---- Vue component structure (strict), with limits. Each limit is today's ceiling: a
      // component may not grow past it. Layout rules that are not Prettier's job are on too.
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
      // Off: a blank line between every sibling element would double the ported pages' length
      // for no structural gain; padding-line-between-blocks separates the SFC blocks.
      'vue/padding-line-between-tags': 'off',
      // Off: contradicts the enabled no-non-null-assertion (it asks for `x!` instead of `x as T`).
      '@typescript-eslint/non-nullable-type-assertion-style': 'off',
      // Every accessibility finding fails the build. The catalog labels its inputs with
      // <label for> wrapping the control, so either nesting or an id satisfies the rule.
      'vuejs-accessibility/label-has-for': ['error', { required: { some: ['nesting', 'id'] } }],
    },
  },
  {
    // Reusable components (used from Markdown): shallow templates and short blocks.
    files: ['.vitepress/theme/components/**/*.vue'],
    rules: {
      'vue/max-template-depth': ['error', { maxDepth: 7 }],
      'vue/max-lines-per-block': ['error', { template: 120, script: 120, style: 170 }],
    },
  },
  {
    // The root pages are ports of whole hand-written HTML pages (decks, workshops, the landing page),
    // so their templates are long and deep. The depth ceiling is today's deepest (MarketplacePage, 12);
    // block length is not limited for them: a page's template is its content.
    files: ['.vitepress/theme/home/**/*.vue'],
    rules: { 'vue/max-template-depth': ['error', { maxDepth: 12 }] },
  },
  {
    // Exception: a deck's slide count is fixed for its page, so SlideDeck reads its `total` prop once.
    files: ['.vitepress/theme/home/components/deck/SlideDeck.vue'],
    rules: { 'vue/no-setup-props-reactivity-loss': 'off' },
  },
  {
    // Plain JS files are not in tsconfig.json, so no type information there.
    files: ['**/*.{js,mjs,cjs}'],
    extends: [tseslint.configs.disableTypeChecked],
  },
  oxlint.buildFromOxlintConfigFile('./.oxlintrc.json'),
)
