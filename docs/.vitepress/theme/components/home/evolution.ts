// The herd's evolution (ContributorHerd.vue): a rex that ate a piece of the chromosome is twice its
// size, in another colour, for a few seconds.
import { ref } from 'vue'

/** The colours it can take (inks.css). */
const INKS = ['amber', 'rose', 'blue', 'violet', 'orange'] as const

export interface Evolution {
  /** Evolves a rex (`on`), or turns it back. */
  readonly evolve: (index: number, on: boolean) => void
  readonly evolved: (index: number) => boolean
  /** A rex's classes: its own shade of green, or its colour and size while it is evolved. */
  readonly look: (index: number) => string[]
}

export function useEvolution(): Evolution {
  const now = ref(new Set<number>())
  const evolved = (index: number): boolean => now.value.has(index)
  return {
    evolve: (index, on) => {
      now.value[on ? 'add' : 'delete'](index)
    },
    evolved,
    look: (index) =>
      evolved(index) ? ['evolved', `ink-${String(INKS[index % INKS.length])}`] : [`shade-${String(index % 4)}`],
  }
}
