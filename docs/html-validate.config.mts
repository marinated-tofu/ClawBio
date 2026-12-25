// The html-validate CLI on every built page (`npm run build && npm run test:html`): every rule of its recommended, a11y
// (WCAG techniques H30, H32, H36, H37, H63, H67, H71) and document presets. The options below each carry a reason.
// The slide decks, copied as published, are left out (.htmlvalidateignore).
import { defineConfig } from 'html-validate'

export default defineConfig({
  root: true,
  extends: ['html-validate:recommended', 'html-validate:a11y', 'html-validate:document'],
  rules: {
    // HTML allows any id without spaces: a heading's comes from its text ("1-exome-summary").
    'valid-id': ['error', { relaxed: true }],
    // A bare "&" followed by a space is valid HTML5 text; ambiguous ampersands are still errors.
    'no-raw-characters': ['error', { relaxed: true }],
    // Subresource integrity is for other hosts' files: the site has none, and one may not come in without it.
    'require-sri': ['error', { target: 'crossorigin' }],
    // Titles are the page's H1 plus " | ClawBio". The longest ones are the Benchmarks page's headline and
    // a skill's full name; search engines cut a title at about 60 to 70 characters.
    'long-title': ['error', { maxlength: 73 }],
    // Only custom properties, a Markdown table column's alignment, and what a Vue component hides at first (v-show).
    'no-inline-style': ['error', { allowedProperties: ['display', 'text-align'] }],
    // On, though the presets leave formatting to Prettier.
    'no-dup-class': 'error',
    'no-trailing-whitespace': 'error',
    'attribute-empty-style': 'error',
    'attribute-boolean-style': 'error',
  },
})
