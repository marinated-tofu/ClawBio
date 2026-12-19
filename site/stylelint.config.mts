/** Stylelint for theme CSS and Vue SFC <style> blocks (`npm run lint:style`). */
import type { Config } from 'stylelint'

/**
 * Properties that must read a design token (var(--cb-*) or VitePress' var(--vp-*)). Raw values
 * live only in tokens.css (override below). Shorthands are expanded, so `margin: 1rem 0` and
 * `border-color` inside `border` are checked too; color-no-hex, color-named and
 * function-disallowed-list also catch raw colours anywhere else in a value.
 */
const tokenProps = [
  '/color$/',
  'fill',
  'stroke',
  '/^(margin|padding|inset|scroll-margin)(-|$)/',
  '/^(row-|column-)?gap$/',
  'font-size',
  'line-height',
  'font-weight',
  'letter-spacing',
  '/^border(-[a-z]+)*-radius$/',
  'box-shadow',
  'z-index',
  'transition-duration',
  'transition-timing-function',
]

/** Values that are not design decisions: resets, keywords and whole-box percentages. */
const neutralValues = [
  '0',
  'auto',
  'none',
  'normal',
  'inherit',
  'initial',
  'unset',
  'transparent',
  'currentcolor',
  'currentColor',
  '100%',
  '50%',
]

const config: Config = {
  // Every stylelint-disable comment needs a `-- reason`, a valid rule and a finding to suppress.
  reportDescriptionlessDisables: true,
  reportInvalidScopeDisables: true,
  reportNeedlessDisables: true,
  extends: ['stylelint-config-standard', 'stylelint-config-recommended-vue'],
  plugins: ['stylelint-declaration-strict-value', 'stylelint-no-unsupported-browser-features'],
  rules: {
    'import-notation': 'string',
    // Brand palette uses VitePress' --vp-* naming next to our --cb-* tokens.
    'custom-property-pattern': null,
    // Exception: VitePress' own components are PascalCase (.VPNavBar, .VPFooter) and the
    // ported clawbio.ai cards use BEM (.hero__title, .difficulty-badge--advanced).
    'selector-class-pattern': [
      '^(VP[A-Za-z]+|[a-z][a-z0-9]*(-[a-z0-9]+)*(__[a-z0-9]+(-[a-z0-9]+)*)?(--[a-z0-9]+(-[a-z0-9]+)*)?)$',
      { message: 'Use kebab-case or BEM (block__element--modifier); VP* is reserved for VitePress.' },
    ],
    // `line-clamp` fallback needs the -webkit- box model.
    'property-no-vendor-prefix': [true, { ignoreProperties: ['box-orient', 'line-clamp'] }],
    'value-no-vendor-prefix': [true, { ignoreValues: ['box'] }],
    // Design tokens: raw colours live in tokens.css only (override below).
    'color-no-hex': true,
    'color-named': 'never',
    'function-disallowed-list': ['rgb', 'rgba', 'hsl', 'hsla', 'hwb', 'lab', 'lch', 'oklab', 'oklch'],
    'scale-unlimited/declaration-strict-value': [
      tokenProps,
      { ignoreValues: neutralValues, expandShorthand: true, recurseLonghand: true, disableFix: true },
    ],
    // Durations in the `transition` shorthand come from --cb-duration-*.
    'declaration-property-value-disallowed-list': { '/^(transition|animation)$/': [String.raw`/\b\d*\.?\d+m?s\b/`] },
    // Lengths in tokens.css: type in rem/em (scales with the reader's font size), tracking in em.
    'declaration-property-unit-allowed-list': {
      'font-size': ['rem', 'em', '%'],
      'letter-spacing': ['em'],
      'line-height': ['px'],
    },
    // Browser support: every feature must work in the browsers of `browserslist` (package.json).
    'plugin/no-unsupported-browser-features': [
      true,
      {
        severity: 'error',
        // Exception: content-visibility is a rendering optimisation for the catalog cards;
        // Safari 17 ignores it and simply renders every card.
        ignore: ['css-content-visibility'],
        ignorePartialSupport: true,
      },
    ],
  },
  overrides: [
    {
      // The one file that defines the palette.
      files: ['.vitepress/theme/tokens.css'],
      rules: {
        'color-no-hex': null,
        'color-named': null,
        'function-disallowed-list': null,
        'scale-unlimited/declaration-strict-value': null,
        'declaration-property-value-disallowed-list': null,
      },
    },
  ],
}

export default config
