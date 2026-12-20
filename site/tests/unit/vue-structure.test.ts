// Naming and folder conventions for the Vue theme, which ESLint cannot express for <script setup>
// components (vue/match-component-file-name needs a `name` option):
//   - every .vue file is PascalCase.vue and lives in components/, home/, home/pages/ or
//     home/components/ (one level of grouping folders, such as deck/ and guide/, is allowed there);
//   - components/ holds the reusable components: each one is registered in theme/index.ts or
//     imported by a Markdown page, and has a component test in tests/components/ (except SkillStatus,
//     a one-line badge covered through SkillCatalog's tests);
//   - home/pages/ holds one component per root page, each loaded by HomeLayout.vue;
//   - home/components/ holds the root pages' parts, each imported by some theme file or home/ page.
import { readFileSync, readdirSync } from 'node:fs'
import { basename, join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'

const THEME = '.vitepress/theme'

function walk(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)],
  )
}

const vueFiles = walk(THEME)
  .filter((f) => f.endsWith('.vue'))
  .map((f) => relative(THEME, f))
const componentNames = vueFiles.filter((f) => f.startsWith('components/')).map((f) => basename(f, '.vue'))
const pageFiles = vueFiles.filter((f) => f.startsWith('home/pages/'))
const markdown = walk('.')
  .filter((f) => f.endsWith('.md') && !/node_modules|\/dist\/|\/cache\//u.test(f))
  .map((f) => readFileSync(f, 'utf8'))
  .join('\n')
const themeIndex = readFileSync(join(THEME, 'index.ts'), 'utf8')
const homeLayout = readFileSync(join(THEME, 'home/HomeLayout.vue'), 'utf8')
/** Reusable components used neither by the theme nor by any Markdown page. */
const unusedComponents = componentNames.filter(
  (n) => !themeIndex.includes(`components/${n}.vue`) && !markdown.includes(`components/${n}.vue`),
)
const tested = new Set(readdirSync('tests/components').map((f) => f.replace(/\.test\.ts$/u, '')))
const themeSources = walk(THEME)
  .filter((f) => /\.(vue|ts)$/u.test(f))
  .map((f) => readFileSync(f, 'utf8'))
  .join('\n')
/** Shared root page parts (home/components/) that no theme file and no Markdown page imports. */
const orphanParts = vueFiles
  .filter((f) => f.startsWith('home/components/'))
  .filter((f) => !new RegExp(`/${basename(f)}'`, 'u').test(themeSources) && !markdown.includes(`/${basename(f)}'`))
const untested = componentNames.filter((n) => n !== 'SkillStatus' && !tested.has(n))

describe('vue theme structure', () => {
  it('names every component file in PascalCase', () => {
    expect(vueFiles.filter((f) => !/^[A-Z][A-Za-z0-9]*\.vue$/u.test(basename(f)))).toStrictEqual([])
  })

  it('keeps components in components/, home/, home/pages/ or home/components/ only', () => {
    const allowed = /^(components|home|home\/pages|home\/components(\/[a-z]+)?)\/[^/]+\.vue$/u

    expect(vueFiles.filter((f) => !allowed.test(f))).toStrictEqual([])
  })

  it('imports every shared root page part from some theme file', () => {
    expect(orphanParts).toStrictEqual([])
  })

  it('uses every reusable component from the theme or a Markdown page', () => {
    expect(unusedComponents).toStrictEqual([])
  })

  it('has a component test for every reusable component', () => {
    expect(untested).toStrictEqual([])
  })

  it('loads every root page component from HomeLayout.vue', () => {
    expect(pageFiles.filter((f) => !homeLayout.includes(`./pages/${basename(f)}`))).toStrictEqual([])
  })
})
