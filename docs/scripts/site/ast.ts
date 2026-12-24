// A page's body as Vue reads it: its elements, their attributes, and what makes a part of it live.
import type { parse } from 'vue/compiler-sfc'

type Root = NonNullable<NonNullable<ReturnType<typeof parse>['descriptor']['template']>['ast']>
export type Child = Root['children'][number]
export type Element = Extract<Child, { type: 1 }>
export type Prop = Element['props'][number]

export const isElement = (node: Child): node is Element => 'tag' in node

/** `name="value"`; a directive (`:name="value"`) has no value of its own. */
export const isAttribute = (prop: Prop): prop is Extract<Prop, { type: 6 }> => 'value' in prop

export const isComponent = ({ tag }: Element): boolean => /^[A-Z]/u.test(tag)

export const attribute = (el: Element, name: string): string | undefined =>
  el.props.find((p) => isAttribute(p) && p.name === name)?.loc.source.replaceAll(/^[^=]*=?"?|"$/gu, '')

/** An expression of the page: Vue's $frontmatter is a constant of the pages made from it. */
export const expression = (text: string): string => text.replaceAll('$frontmatter', 'frontmatter')

/** Vue's marker for a part that it does not compile. */
export const withoutVPre = (html: string): string => html.replaceAll(/(<[a-z][^<>]*?)\sv-pre(?:="")?(?=[\s>])/gu, '$1')

/** VitePress' badge, as the HTML that it draws. */
export const badge = (type: string, text: string): string => `<span class="VPBadge ${type}" dir="auto">${text}</span>`

/** A component whose children are other components that read its state. */
const FAMILIES = new Set(['SlideDeck'])

const directive = (el: Element, ...names: string[]): boolean =>
  el.props.some((p) => !isAttribute(p) && names.includes(p.name) && p.exp !== undefined)

/** True when an element gives its children live values (`v-slot="{ step }"`): all of it is one Vue component. */
export const isLiveTree = (el: Element): boolean =>
  FAMILIES.has(el.tag) ||
  directive(el, 'slot') ||
  el.children.some((child) => isElement(child) && child.tag === 'template' && directive(child, 'slot'))

/** True when the page itself holds state that its components change (`@hatched="..."`, `v-model`). */
export const hasState = (nodes: readonly Child[]): boolean =>
  nodes.some((node) => isElement(node) && (directive(node, 'on', 'model') || hasState(node.children)))

/** Every expression in an element and in what it holds, a line each. */
export function expressions(node: Child): string {
  if ('content' in node && typeof node.content === 'object') {
    return node.content.loc.source
  }
  if (!isElement(node)) {
    return ''
  }
  const own = node.props.map((p) => (isAttribute(p) ? '' : (p.exp?.loc.source ?? '')))
  return [...own, ...node.children.map((child) => expressions(child))].filter((text) => text !== '').join('\n')
}
