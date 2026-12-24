// A page's HTML, with Vue components in it, as an Astro page (site/pages/). The text stays as it is; a
// component is drawn in the build and gets JavaScript only where its tag has a client: directive.
import { posix } from 'node:path'
import type { HeadConfig } from 'vitepress'
import type { Page } from './pages.ts'

/** Components that react to the reader wherever they are used: their JavaScript loads shortly before they are seen. */
const LIVE = /^<(?:DesignSample|DesignToken|SampleChart|SkillDemo|StepVideo)\b/u
const NEAR = `$& client:visible={{ rootMargin: '600px' }}`

/** Code, which stays; and what is not text: `{{ }}` and the tags of components and their slots. */
const TOKEN =
  /<(code|pre)\b[^>]*\sv-pre[\s\S]*?<\/\1>|\{\{[\s\S]+?\}\}|<\/?(?:[A-Z]\w*|template)\b(?:"[^"]*"|[^">])*>/gu

/** A token as Astro writes it. */
function source(token: string): string {
  const text = token
    .replaceAll('$frontmatter', 'page.frontmatter')
    .replace(/^\{(\{[\s\S]+\})\}$/u, '$1')
    .replace(/^<template #(\w+)>$/u, '<Fragment slot="$1">')
    .replace('</template>', '</Fragment>')
    .replaceAll(/\s:key="[^"]*"/gu, '')
    .replaceAll(/\s(?::([\w-]+)|(client:\w+))="([^"]*)"/gu, ' $1$2={$3}')
    .replace(LIVE, NEAR)
  const [loop = '', item = '', items = ''] = / v-for="(\w+) in ([^"]+)"/u.exec(text) ?? []
  const tag = text.replace(loop, '')
  if (/^<[^>]*\s(?:v-|[#@])/u.test(tag)) {
    throw new Error(`An Astro page cannot have ${token}: put it in a component`)
  }
  return loop === '' ? tag : `{${items}.map((${item}) => (${tag}))}`
}

/** VitePress' badge, as the HTML that it draws. */
const badges = (html: string): string =>
  html.replaceAll(/<Badge type="(\w+)" text="([^"]*)" \/>/gu, '<span class="VPBadge $1" dir="auto">$2</span>')

/** The tabs of `:::tabs` (WAI-ARIA tabs pattern; site/client/tabs.ts moves between them). */
function tabs(html: string): string {
  let lists = 0
  return html.replaceAll(
    /<PluginTabs (?:sharedStateKey="([^"]*)")?>([\s\S]*?)<\/PluginTabs>/gu,
    (_, key: string | undefined, inner: string) => {
      lists += 1
      const id = `-${String(lists)}-`
      const buttons: string[] = []
      const panels = inner.replaceAll(/<PluginTabsTab label="([^"]*)">/gu, (_tag, label: string) => {
        const i = buttons.length
        const own = `${id}${String(i)}`
        buttons.push(
          `<button type="button" role="tab" class="plugin-tabs--tab" id="tab${own}" aria-controls="panel${own}" aria-selected="${String(i === 0)}" tabindex="${i === 0 ? '0' : '-1'}">${label}</button>`,
        )
        return `<div role="tabpanel" class="plugin-tabs--content" id="panel${own}" aria-labelledby="tab${own}" tabindex="0"${i === 0 ? '' : ' hidden'}>`
      })
      return `<div class="plugin-tabs"${key === undefined ? '' : ` data-key="${key}"`}><div class="plugin-tabs--tab-list" role="tablist">${buttons.join('')}</div>${panels.replaceAll('</PluginTabsTab>', '</div>')}</div>`
    },
  )
}

const asText = (html: string): string =>
  `<Fragment set:html={${JSON.stringify(html.replaceAll(/(<(?:code|pre)\b[^>]*?) v-pre(?:="")?/gu, '$1'))}} />`

/** A tag of the page's <head>. */
const headTag = ([tag, attributes, text]: HeadConfig): string =>
  `<${[tag, ...Object.entries(attributes).map(([name, value]) => `${name}="${value.replaceAll('"', '&quot;')}"`)].join(' ')}>${text === undefined ? '' : `${text}</${tag}>`}`

/** The source of the Astro page `site/pages/<path>.astro`. */
export function astroPage({ html: own, script, file, head, ...page }: Page): string {
  const html = tabs(badges(own))
  const to = posix.dirname(`site/pages/${page.path}`)
  // The site's components need no import in Markdown.
  const used = [...new Set([...html.matchAll(/<([A-Z]\w*)/gu)].map(([, name = '']) => name))]
    .filter((name) => !new RegExp(String.raw`^import .*\b${name}\b`, 'mu').test(script))
    .map((name) => `import ${name} from '${posix.relative(to, `.vitepress/theme/components/${name}.vue`)}'`)
  const lines = [
    `import Layout from '${posix.relative(to, 'site/layouts/Page.astro')}'`,
    ...used,
    script.replaceAll(/(?<=\bfrom ')\.{1,2}\/[^']+/gu, (path) =>
      posix.relative(to, posix.join(posix.dirname(file), path)),
    ),
    `const page = ${JSON.stringify(page)}`,
  ]
  let body = ''
  let at = 0
  for (const { 0: token, 1: code, index } of html.matchAll(TOKEN)) {
    if (code === undefined) {
      body += asText(html.slice(at, index)) + source(token)
      at = index + token.length
    }
  }
  return `---
// Written by scripts/site/integration.ts from docs/${file}. Do not edit.
${lines.join('\n')}
---
<Layout page={page}><Fragment slot="head">${asText(head.map((tag) => headTag(tag)).join('\n'))}</Fragment>${body}${asText(html.slice(at))}</Layout>
`
}
