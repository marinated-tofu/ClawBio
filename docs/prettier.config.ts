import type { Config } from 'prettier'

const config: Config = {
  singleQuote: true,
  semi: false,
  printWidth: 120,
  trailingComma: 'all',
  plugins: ['prettier-plugin-astro'],
  overrides: [
    { files: '*.md', options: { proseWrap: 'preserve' } },
    { files: '*.astro', options: { parser: 'astro' } },
  ],
}

export default config
