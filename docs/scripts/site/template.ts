// A page's body, HTML with Vue components in it, as the source of an Astro page (or, for a page that
// is one piece of client state, of a Vue component). What never changes stays text; a component gets
// JavaScript only where the Markdown gives it a client: directive.
import { posix } from 'node:path'
import type { HeadConfig } from 'vitepress'
import { parse } from 'vue/compiler-sfc'
import type { Page } from './pages.ts'
import {
  attribute,
  badge,
  expression,
  hasState,
  isAttribute,
  isComponent,
  isElement,
  isLiveTree,
  withoutVPre,
} from './ast.ts'
import type { Child, Element, Prop } from './ast.ts'
import { NOTE, bodyComponent, globalImports, moveImports, partComponent } from './live.ts'
import type { Output } from './live.ts'
import { code, placePictures, raw } from './pieces.ts'
import type { Piece } from './pieces.ts'

/**
 * Components that react to the reader wherever they are used: their JavaScript loads shortly before
 * they come on the screen, so that a chart takes its size for the screen unseen. Any other component gets it where the page asks for it (`client:load`, `client:visible`).
 */
const LIVE = new Set(['DesignSample', 'DesignToken', 'SampleChart', 'SkillDemo', 'StepVideo'])
const NEAR = " client:visible={{ rootMargin: '600px' }}"

/** One attribute of a component's tag, as Astro writes it. */
function propSource(prop: Prop): string {
  if (isAttribute(prop)) {
    const { name, value } = prop
    if (value === undefined) {
      return ` ${name}`
    }
    return name.startsWith('client:')
      ? ` ${name}={${expression(value.content)}}`
      : ` ${name}={${JSON.stringify(value.content)}}`
  }
  const arg = prop.arg?.loc.source ?? ''
  const exp = prop.exp?.loc.source
  if (prop.name !== 'bind' || arg === '' || exp === undefined) {
    throw new Error(`An Astro page cannot have ${prop.loc.source}: put it in a component`)
  }
  return arg === 'key' ? '' : ` ${arg}={${expression(exp)}}`
}

const partName = (i: number): string => `Part${String(i)}`

/** The parts of a page: `src` is the text that the nodes' positions are in. */
class Template {
  public readonly components = new Set<string>()
  /** The parts that are Vue components of their own. */
  public readonly parts: Output[] = []
  private readonly src: string
  private readonly page: Page
  private tabLists = 0

  public constructor(src: string, page: Page) {
    this.src = src
    this.page = page
  }

  public list(nodes: readonly Child[]): Piece[] {
    return nodes.flatMap((node) => this.node(node))
  }

  private slice(start: number, end: number): Piece {
    return raw(withoutVPre(this.src.slice(start, end)))
  }

  private node(node: Child): Piece[] {
    if ('content' in node && typeof node.content === 'object') {
      return [code(`{${expression(node.content.loc.source)}}`)]
    }
    if (!isElement(node)) {
      return [this.slice(node.loc.start.offset, node.loc.end.offset)]
    }
    if (!isComponent(node)) {
      return this.plain(node)
    }
    if (node.tag === 'Badge') {
      const [open = '', close = ''] = badge(attribute(node, 'type') ?? 'tip', '\n').split('\n')
      return [raw(open), raw(attribute(node, 'text') ?? ''), ...this.list(node.children), raw(close)]
    }
    return node.tag === 'PluginTabs' ? this.tabs(node) : this.component(node)
  }

  /** An HTML element: its own tags as they are, around its children. */
  private plain(el: Element): Piece[] {
    const { start, end } = el.loc
    const [first] = el.children
    const last = el.children.at(-1)
    if (first === undefined || last === undefined) {
      return [this.slice(start.offset, end.offset)]
    }
    return [
      this.slice(start.offset, first.loc.start.offset),
      ...this.list(el.children),
      this.slice(last.loc.end.offset, end.offset),
    ]
  }

  /** A live part, in its place. */
  private part(el: Element): Piece[] {
    const own = el.props.filter((p) => isAttribute(p) && p.name.startsWith('client:')).map((p) => propSource(p))
    const name = partName(this.parts.length)
    this.parts.push(partComponent(this.page, el, this.parts.length))
    return [code(`<${name}${own.join('') || ' client:load'} />`)]
  }

  private component(el: Element): Piece[] {
    if (isLiveTree(el)) {
      return this.part(el)
    }
    this.components.add(el.tag)
    const loop = el.props.find((p) => !isAttribute(p) && p.name === 'for')
    const own = el.props.filter((p) => p !== loop).map((p) => propSource(p))
    const props = LIVE.has(el.tag) ? [NEAR, ...own] : own
    const children = el.children.flatMap((child) => this.slot(child))
    const tag = [code(`<${el.tag}${props.join('')}>`), ...children, code(`</${el.tag}>`)]
    const [, item, items] = /^v-for="(\w+) in (.+)"$/su.exec(loop?.loc.source ?? '') ?? []
    return item === undefined || items === undefined
      ? tag
      : [code(`{${expression(items)}.map((${item}) => (`), ...tag, code('))}')]
  }

  /** A component's child: `<template #name>` is the slot of that name. */
  private slot(child: Child): Piece[] {
    if (!isElement(child) || child.tag !== 'template') {
      return this.node(child)
    }
    const name = /^#(\w+)$/u.exec(child.props[0]?.loc.source ?? '')?.[1]
    if (name === undefined) {
      throw new Error(`An Astro page cannot have ${child.loc.source.slice(0, 60)}: put it in a component`)
    }
    return [code(`<Fragment slot="${name}">`), ...this.list(child.children), code('</Fragment>')]
  }

  /** The tabs of `:::tabs` (WAI-ARIA tabs pattern; site/client/tabs.ts moves between them). */
  private tabs(el: Element): Piece[] {
    this.tabLists += 1
    const key = attribute(el, 'sharedStateKey')
    const tabs = el.children
      .filter((child) => isElement(child))
      .map((tab, i) => {
        const [button, panel] = [
          `tab-${String(this.tabLists)}-${String(i)}`,
          `panel-${String(this.tabLists)}-${String(i)}`,
        ]
        const rest = `aria-controls="${panel}" aria-selected="${String(i === 0)}" tabindex="${i === 0 ? '0' : '-1'}"`
        return {
          button: `<button type="button" role="tab" class="plugin-tabs--tab" id="${button}" ${rest}>${attribute(tab, 'label') ?? ''}</button>`,
          panel: [
            raw(
              `<div role="tabpanel" class="plugin-tabs--content" id="${panel}" aria-labelledby="${button}" tabindex="0"${i === 0 ? '' : ' hidden'}>`,
            ),
            ...this.list(tab.children),
            raw('</div>'),
          ],
        }
      })
    return [
      raw(`<div class="plugin-tabs"${key === undefined ? '' : ` data-key="${key}"`}>`),
      raw(`<div class="plugin-tabs--tab-list" role="tablist">${tabs.map((t) => t.button).join('')}</div>`),
      ...tabs.flatMap((t) => t.panel),
      raw('</div>'),
    ]
  }
}

/** The pieces as Astro source, neighbouring text in one. */
function astroSource(pieces: readonly Piece[]): string {
  let out = ''
  let text = ''
  const flush = (): void => {
    if (text !== '') {
      out += `<Fragment set:html={${JSON.stringify(text)}} />`
      text = ''
    }
  }
  for (const piece of pieces) {
    if (piece.code) {
      flush()
      out += piece.text
    } else {
      text += piece.text
    }
  }
  flush()
  return out
}

const PAGES = 'site/pages'

const escape = (text: string): string => text.replaceAll('&', '&amp;').replaceAll('"', '&quot;')

/** The page's tags for its <head>, in the layout's slot for them. */
function headSource(head: readonly HeadConfig[]): string {
  const tags = head.map(([tag, attrs, content]) => {
    const own = Object.entries(attrs).map(([name, value]) => ` ${name}="${escape(value)}"`)
    return `<${tag}${own.join('')}>${content === undefined ? '' : `${content}</${tag}>`}`
  })
  return `<Fragment slot="head" set:html={${JSON.stringify(tags.join('\n'))}} />`
}

/** The Astro page: its imports and constants, and what is in its layout. */
function astroPage(
  { html: _html, script: _script, head, ...page }: Page,
  lines: readonly string[],
  body: string,
): Output {
  const file = `${PAGES}/${page.path}.astro`
  return {
    path: file,
    text: `---
// ${NOTE}
import Layout from '${posix.relative(posix.dirname(file), 'site/layouts/Page.astro')}'
const page = ${JSON.stringify(page)}
const { frontmatter } = page
${lines.join('\n')}
---
<Layout page={page}>${headSource(head)}${body}</Layout>
`,
  }
}

/** What to write for a page: an Astro page, and a Vue component for each part that is live as a whole. */
export function pageOutput(page: Page): Output[] {
  const source = `<template>${page.html}</template>`
  const { descriptor, errors } = parse(source)
  const [error] = errors
  if (error !== undefined) {
    throw new Error(`${page.file}: ${error.message}`)
  }
  const nodes = descriptor.template?.ast?.children ?? []
  const to = posix.dirname(`${PAGES}/${page.path}`)
  if (hasState(nodes)) {
    const body = bodyComponent(page)
    return [body, astroPage(page, [`import Body from '${posix.relative(to, body.path)}'`], '<Body client:load />')]
  }
  const template = new Template(source, page)
  const from = posix.dirname(page.file)
  const { pieces, imports } = placePictures(template.list(nodes), from, to)
  const own = moveImports(page.script, from, to)
  const parts = template.parts.map(({ path }, i) => `import ${partName(i)} from '${posix.relative(to, path)}'`)
  const lines = [...globalImports(template.components, own, to), ...imports, ...parts, own]
  return [...template.parts, astroPage(page, lines, astroSource(pieces))]
}
