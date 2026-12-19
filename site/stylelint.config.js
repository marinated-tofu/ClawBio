/** Stylelint for theme CSS and Vue SFC <style> blocks, Tailwind v4 aware. */
export default {
  extends: ['stylelint-config-standard', 'stylelint-config-recommended-vue'],
  rules: {
    // Tailwind v4 CSS-first directives.
    'at-rule-no-unknown': [
      true,
      {
        ignoreAtRules: [
          'theme',
          'source',
          'utility',
          'variant',
          'custom-variant',
          'plugin',
          'apply',
          'reference',
          'config',
        ],
      },
    ],
    'at-rule-no-deprecated': [true, { ignoreAtRules: ['apply'] }],
    'import-notation': 'string',
    // Brand palette uses VitePress' --vp-* and Tailwind's --color-* naming.
    'custom-property-pattern': null,
    // Class names come from markup we do not write: VitePress' components (.VPFooter, .VPNavBar)
    // and the BEM classes in the pages ported from docs.clawbio.ai (.hero__title, .difficulty-badge--beginner).
    'selector-class-pattern': null,
    // `line-clamp` fallback needs the -webkit- box model.
    'property-no-vendor-prefix': [true, { ignoreProperties: ['box-orient', 'line-clamp'] }],
    'value-no-vendor-prefix': [true, { ignoreValues: ['box'] }],
  },
}
