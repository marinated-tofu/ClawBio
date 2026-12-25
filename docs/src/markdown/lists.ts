// A numbered list that something interrupts (a code block, bullets written at the margin) reads on screen as one
// list and is several to a screen reader, each of a step or two. What is between two steps belongs to the first of
// them, so it goes into that step and the list stays whole.
import { defineMdastPlugin } from 'satteri'
import type { MdastNode } from 'satteri'

type List = Extract<MdastNode, { type: 'list' }>

/** The numbered lists that go on from each other, with what is between them: from the one at `from`, until a heading or another list. */
function chainAt(siblings: readonly MdastNode[], from: number): { end: number; items: List['children'] } {
  const items: List['children'] = []
  let end = from
  for (const [i, node] of siblings.entries()) {
    if (
      i >= from &&
      node.type === 'list' &&
      node.ordered === true &&
      (i === from || (items.length > 0 && node.start === items.length + 1))
    ) {
      const step = items.at(-1)
      if (step) {
        const between = siblings.slice(end, i) as typeof step.children
        items[items.length - 1] = { ...step, children: [...step.children, ...between] }
      }
      items.push(...node.children)
      end = i + 1
    } else if (i > from && (node.type === 'heading' || (node.type === 'list' && node.ordered === true))) {
      break
    }
  }
  return { end, items }
}

export const lists = defineMdastPlugin({
  name: 'lists',
  list(node, ctx) {
    const { children: siblings } = ctx.parent(node) as { children: MdastNode[] }
    const at = ctx.indexOf(node) ?? 0
    let head = 0
    while (head < at) {
      head = Math.max(head + 1, chainAt(siblings, head).end)
    }
    const { end, items } = chainAt(siblings, at)
    if (head > at) {
      ctx.removeNode(node)
    } else if (end > at + 1) {
      ctx.setField(node, 'children', items)
      for (const other of siblings.slice(at + 1, end).filter(({ type }) => type !== 'list')) {
        ctx.removeNode(other)
      }
    }
  },
})
