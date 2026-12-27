import { posix } from 'node:path'
import { defineMdastPlugin } from 'satteri'
import type { MdastContent, MdastNode, MdastPluginDefinition } from 'satteri'
import { element, fileOf, text } from './nodes.ts'
import type { Attributes } from './nodes.ts'

const BLOCKS: Record<string, { tag: string; className: string; title?: string; role?: string }> = {
  info: { tag: 'div', className: 'notice info', title: 'INFO', role: 'note' },
  tip: { tag: 'div', className: 'notice tip', title: 'TIP', role: 'note' },
  warning: { tag: 'div', className: 'notice warning', title: 'WARNING', role: 'note' },
  danger: { tag: 'div', className: 'notice danger', title: 'DANGER', role: 'note' },
  details: { tag: 'details', className: 'notice', title: 'Details' },
  section: { tag: 'section', className: 'cb-section' },
  reel: { tag: 'section', className: 'reel' },
}

interface Block {
  readonly name: string
  readonly attributes?: Attributes | null | undefined
  readonly children: readonly MdastNode[]
}

function partsOf({ children }: Block): { label: readonly MdastNode[] | undefined; inner: readonly MdastNode[] } {
  const [first, ...rest] = children
  return first?.type === 'paragraph' && first.data?.directiveLabel === true
    ? { label: first.children, inner: rest }
    : { label: undefined, inner: children }
}

function actions({ attributes, children }: Block): MdastContent {
  const links = children.flatMap((child) => (child.type === 'paragraph' ? child.children : []))
  const buttons = links
    .flatMap((link) => (link.type === 'link' ? [link] : []))
    .map(({ url: href, children: name }, i) =>
      element('a', { href, class: i === 0 && attributes?.['class'] === 'primary' ? 'button brand' : 'button' }, name),
    )
  return element(
    'div',
    { class: 'actions' },
    buttons.flatMap((button) => [button, text(' ')]),
  )
}

function block(node: Block): MdastContent {
  const { tag, className, title, role } = BLOCKS[node.name] ?? { tag: 'div', className: node.name }
  const { class: own, ...attributes } = node.attributes ?? {}
  const { label = title === undefined ? undefined : [text(title)], inner } = partsOf(node)
  const heading = label && element(tag === 'details' ? 'summary' : 'p', { class: 'title' }, label)
  return element(
    tag,
    { ...attributes, role, class: [className, own ?? []].flat().join(' ') },
    [heading ?? [], inner].flat(),
  )
}

function tabs(node: Block, id: string): MdastContent {
  const all = node.children.filter((child) => child.type === 'containerDirective').map((tab) => partsOf(tab))
  const buttons = all.map(({ label = [] }, i) =>
    element(
      'button',
      {
        type: 'button',
        role: 'tab',
        id: `${id}-tab-${String(i)}`,
        'aria-controls': `${id}-${String(i)}`,
        'aria-selected': String(i === 0),
        tabindex: i === 0 ? '0' : '-1',
        'data-file': label.flatMap((part) =>
          part.type === 'text' ? (/\.(json|md|py)$/u.exec(part.value)?.[1] ?? []) : [],
        )[0],
      },
      label,
    ),
  )
  const panels = all.map(({ inner }, i) =>
    element(
      'div',
      { role: 'tabpanel', id: `${id}-${String(i)}`, 'aria-labelledby': `${id}-tab-${String(i)}`, hidden: i > 0 },
      inner,
    ),
  )
  const { class: own } = node.attributes ?? {}
  return element('div', { class: ['tabs', own ?? []].flat().join(' ') }, [
    element('div', { role: 'tablist' }, buttons),
    ...panels,
  ])
}

export const blocks = (): MdastPluginDefinition => {
  let count = 0
  return defineMdastPlugin({
    name: 'blocks',
    containerDirective(node, ctx) {
      if (node.name === 'tabs') {
        count += 1
        ctx.replaceNode(node, tabs(node, `${posix.parse(fileOf(ctx.fileURL)).name}-tabs-${String(count)}`))
      } else if (node.name === 'actions') {
        ctx.replaceNode(node, actions(node))
      } else if (node.name !== 'tab') {
        ctx.replaceNode(node, block(node))
      }
    },
    textDirective(node, ctx) {
      if (node.name === 'badge') {
        const { class: own } = node.attributes ?? {}
        ctx.replaceNode(node, element('span', { class: ['badge', own ?? []].flat().join(' ') }, node.children))
      }
    },
  })
}
