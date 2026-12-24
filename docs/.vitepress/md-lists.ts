// A numbered list that something interrupts (a code block, bullets written at the margin) reads on
// screen as one list and is several to a screen reader, each of a step or two. What is between two
// steps belongs to the first of them, so it goes into that step and the list stays whole.
import type { MarkdownRenderer } from 'vitepress'

type Token = ReturnType<MarkdownRenderer['parse']>[number]

interface List {
  /** Where its closing token is, in the tokens written so far; nowhere while it is open. */
  close: number | undefined
  items: number
}

/** Joins the numbered lists of one page, a token at a time. */
class Joiner {
  public readonly out: Token[] = []
  /** The last numbered list of each level, while its parent is open. */
  private readonly last = new Map<number, List>()

  private static count(list: List | undefined): void {
    if (list && list.close === undefined) {
      list.items += 1
    }
  }

  public add(token: Token): void {
    if (token.type !== 'ordered_list_open') {
      this.note(token)
      this.out.push(token)
    } else if (!this.join(token)) {
      this.last.set(token.level, { close: undefined, items: 0 })
      this.out.push(token)
    }
  }

  /** Takes a list that goes on from the last one of its level into it; false when it does not. */
  private join(token: Token): boolean {
    const before = this.last.get(token.level)
    if (before?.close === undefined || Number(token.attrGet('start') ?? 1) !== before.items + 1) {
      return false
    }
    const between = this.out.slice(before.close + 1)
    if (between.some((t) => t.type === 'heading_open')) {
      return false
    }
    // Out come the end of the list and of its last item; the item ends after what was between.
    const end = this.out.splice(before.close - 1).slice(0, 1)
    for (const t of between) {
      t.level += 2
    }
    this.out.push(...between, ...end)
    before.close = undefined
    return true
  }

  /** Counts a list's items, marks its end, and forgets the lists of a parent that ends. */
  private note({ type, level, nesting }: Token): void {
    const own = this.last.get(level)
    if (type === 'list_item_open') {
      Joiner.count(this.last.get(level - 1))
    } else if (type === 'ordered_list_close' && own) {
      own.close = this.out.length
    } else if (nesting === -1) {
      this.forget(level)
    }
  }

  private forget(level: number): void {
    for (const inner of this.last.keys()) {
      if (inner > level) {
        this.last.delete(inner)
      }
    }
  }
}

/** `tokens`, with each numbered list that goes on from the one before it joined to that one. */
function joinLists(tokens: readonly Token[]): Token[] {
  const joiner = new Joiner()
  for (const token of tokens) {
    joiner.add(token)
  }
  return joiner.out
}

/** A markdown-it plugin. */
export function lists(md: MarkdownRenderer): void {
  md.core.ruler.after('block', 'clawbio_lists', (state) => {
    state.tokens = joinLists(state.tokens)
  })
  // A list of tasks stands in a group of checkboxes, which a screen reader names; it stays a list too.
  md.core.ruler.push('clawbio_task_lists', (state) => {
    const open = new Set<number>()
    state.tokens = state.tokens.flatMap((token) => {
      if (String(token.attrGet('class') ?? '').includes('task-list-container')) {
        open.add(token.level)
        const group = new state.Token('group_open', 'div', 1)
        group.attrs = [
          ['role', 'group'],
          ['aria-label', 'Tasks'],
        ]
        return [group, token]
      }
      return token.type === 'bullet_list_close' && open.delete(token.level)
        ? [token, new state.Token('group_close', 'div', -1)]
        : [token]
    })
  })
}
