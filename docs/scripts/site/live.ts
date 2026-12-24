// The parts of a page that share live values, each written as one Vue component (site/generated/).
import { posix } from 'node:path'
import { compileScript, parse } from 'vue/compiler-sfc'
import { badge, expression, expressions, isAttribute } from './ast.ts'
import type { Element } from './ast.ts'
import type { Page } from './pages.ts'

/** Components a page uses without importing them. */
const GLOBALS: Readonly<Record<string, string>> = {
  DataList: '.vitepress/theme/components/DataList.vue',
  SkillDemo: '.vitepress/theme/components/SkillDemo.vue',
  SkillGraph: '.vitepress/theme/components/SkillGraph.vue',
  StepVideo: '.vitepress/theme/components/StepVideo.vue',
}

/** A page's own imports, from where its file is to where the page made from it is. */
export const moveImports = (script: string, from: string, to: string): string =>
  script.replaceAll(/(?<=\b(?:from|import)\s*\(?')(\.{1,2}\/[^']+)(?=')/gu, (path) =>
    posix.relative(to, posix.join(from, path)),
  )

/** The imports of the components that the page uses without importing them. */
export const globalImports = (used: Iterable<string>, script: string, to: string): string[] =>
  [...used]
    .filter((name) => !new RegExp(String.raw`\b${name}\b`, 'u').test(script))
    .map((name) => {
      const path = GLOBALS[name]
      if (path === undefined) {
        throw new Error(`Unknown component <${name}>: import it in the page's <script setup>`)
      }
      return `import ${name} from '${posix.relative(to, path)}'`
    })

/** A file to write, by its path in docs/. */
export interface Output {
  readonly path: string
  readonly text: string
}

const GENERATED = 'site/generated'
export const NOTE = 'Written by scripts/site/integration.ts. Do not edit.'

const fileOf = (page: Page, part = ''): string => `${GENERATED}/${page.path.replaceAll('/', '-')}${part}.vue`

const component = (path: string, script: string, template: string): Output => ({
  path,
  text: `<!-- ${NOTE} -->\n<script setup lang="ts">\n${script}\n</script>\n\n<template>${template}</template>\n`,
})

/** Text of the page as a component's template. Vue draws no badge there: VitePress' own is not in the browser. */
const templateOf = (html: string): string =>
  expression(html).replaceAll(/<Badge\b[^>]*>/gu, (tag) => {
    const [, type, text] = /^<Badge type="(\w+)" text="([^"]*)" \/>$/u.exec(tag) ?? []
    if (type === undefined || text === undefined) {
      throw new Error(`${tag} in a live part must be <Badge type="…" text="…" />`)
    }
    return badge(type, text)
  })

/** The site's components in a text, by their tags. */
const globalsIn = (html: string): string[] =>
  Object.keys(GLOBALS).filter((name) => new RegExp(String.raw`<${name}[\s/>]`, 'u').test(html))

/** A page that holds state of its own is one component, with the page's script. */
export function bodyComponent(page: Page): Output {
  const lines = [
    ...globalImports(globalsIn(page.html), page.script, GENERATED),
    moveImports(page.script, posix.dirname(page.file), GENERATED),
    `const frontmatter = ${JSON.stringify(page.frontmatter)}`,
  ]
  return component(fileOf(page), lines.join('\n'), `<div>${templateOf(page.html)}</div>`)
}

/** The page's script as Vue reads it: where each import comes from, and the names of its constants. */
function scriptOf(page: Page): { imports: Record<string, string>; names: string[] } {
  const { descriptor } = parse(`<script setup lang="ts">\n${page.script}\n</script>`)
  if (descriptor.scriptSetup === null || page.script === '') {
    return { imports: {}, names: [] }
  }
  const { imports = {}, bindings = {} } = compileScript(descriptor, { id: page.path })
  return {
    imports: Object.fromEntries(Object.entries(imports).map(([name, { source }]) => [name, source])),
    names: Object.keys(bindings),
  }
}

/** The entries of the front matter that a part reads (`$frontmatter.steps`), as its constant. */
function frontmatterOf(page: Page, text: string): string[] {
  const keys = new Set([...text.matchAll(/(?<![.\w$])frontmatter\.(\w+)/gu)].map(([, key]) => key))
  const own = Object.entries(page.frontmatter).filter(([key]) => keys.has(key))
  return own.length > 0 ? [`const frontmatter = ${JSON.stringify(Object.fromEntries(own))}`] : []
}

/**
 * One part of a page. The values it reads are in its script, which the browser loads with it: as
 * attributes of the part they would be in the page's HTML a second time, beside the text made of them.
 */
export function partComponent(page: Page, el: Element, i: number): Output {
  const client = el.props.find((p) => isAttribute(p) && p.name.startsWith('client:'))?.loc.source ?? ''
  const html = el.loc.source.replace(client, '')
  const { imports, names } = scriptOf(page)
  const tags = names.filter((name) => new RegExp(String.raw`<${name}[\s/>]`, 'u').test(html))
  const text = expression(expressions(el))
  const usesScript = names.some(
    (name) => !tags.includes(name) && new RegExp(String.raw`(?<![.\w$])${name}\b`, 'u').test(text),
  )
  const script = usesScript
    ? page.script
    : tags.map((name) => `import ${name} from '${imports[name] ?? ''}'`).join('\n')
  const lines = [
    ...globalImports(globalsIn(html), script, GENERATED),
    moveImports(script, posix.dirname(page.file), GENERATED),
    ...frontmatterOf(page, text),
  ]
  return component(fileOf(page, `-${String(i)}`), lines.join('\n'), templateOf(html))
}
