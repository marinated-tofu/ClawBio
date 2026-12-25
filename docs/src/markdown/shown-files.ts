// Files of the repository that are pages here, or parts of one: each SKILL.md, CONTRIBUTING.md and the like.
import { defineMdastPlugin } from 'satteri'
import type { MdastNode } from 'satteri'
import { element, fileOf, text } from './nodes.ts'

/** `<sample>` and the like: words of a skill's text that look like HTML. */
const isPlaceholder = (node: MdastNode): node is Extract<MdastNode, { type: 'html' }> =>
  node.type === 'html' &&
  !/^<(?:!--|\/?(?:a|b|br|code|details|div|em|i|img|kbd|p|strong|su[bp]|summary)\b)/iu.test(node.value)

/** The page has its own heading: one shown in it starts a level lower, and a skill's `<sample>` is text. */
export const shownFiles = defineMdastPlugin({
  name: 'shown-files',
  heading(node, ctx) {
    if (node.depth !== 1 || fileOf(ctx.fileURL).startsWith('docs/')) {
      return
    }
    if (ctx.indexOf(node) === 0) {
      ctx.removeNode(node)
    } else {
      ctx.setField(node, 'depth', 2)
    }
  },
  // In one piece with the words around it, which may be a quotation.
  paragraph(node, ctx) {
    const { children } = node
    if (!fileOf(ctx.fileURL).startsWith('docs/') && children.some((child) => isPlaceholder(child))) {
      const words: typeof children = []
      for (const child of children) {
        const own = isPlaceholder(child) ? ({ type: 'text', value: child.value } as const) : child
        const last = words.at(-1)
        if (last?.type === 'text' && own.type === 'text') {
          words[words.length - 1] = { type: 'text', value: last.value + own.value }
        } else {
          words.push(own)
        }
      }
      ctx.setField(node, 'children', words)
    }
  },
  html(node, ctx) {
    if (!fileOf(ctx.fileURL).startsWith('docs/') && ctx.parent(node).type !== 'paragraph' && isPlaceholder(node)) {
      ctx.replaceNode(node, ctx.parent(node).type === 'root' ? element('p', {}, [text(node.value)]) : text(node.value))
    }
  },
})
