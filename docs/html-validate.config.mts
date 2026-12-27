import { defineConfig } from 'html-validate'

export default defineConfig({
  root: true,
  extends: ['html-validate:recommended', 'html-validate:a11y', 'html-validate:document'],
  rules: {
    'valid-id': ['error', { relaxed: true }],
    'no-raw-characters': ['error', { relaxed: true }],
    'require-sri': ['error', { target: 'crossorigin' }],
    'long-title': ['error', { maxlength: 73 }],
    'no-inline-style': ['error', { allowedProperties: ['display', 'text-align'] }],
    'no-dup-class': 'error',
    'no-trailing-whitespace': 'error',
    'attribute-empty-style': 'error',
    'attribute-boolean-style': 'error',
  },
})
