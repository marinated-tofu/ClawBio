/** Stylelint for theme CSS and Vue SFC <style> blocks (`npm run lint:style`). */
import type { Config } from 'stylelint'

/**
 * Colour longhands must read a design token (var(--cb-*) or var(--vp-*)). Shorthands such as
 * `border: 1px solid var(--cb-border)` mix lengths with a colour, so color-no-hex, color-named
 * and function-disallowed-list catch raw colours there instead.
 */
const colourProps = ['/color$/', 'fill', 'stroke']

const config: Config = {
  extends: ['stylelint-config-standard', 'stylelint-config-recommended-vue'],
  plugins: ['stylelint-declaration-strict-value'],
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
      colourProps,
      {
        ignoreValues: ['transparent', 'inherit', 'currentcolor', 'currentColor', 'initial', 'unset', 'none', '0'],
        disableFix: true,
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
      },
    },
  ],
}

export default config
