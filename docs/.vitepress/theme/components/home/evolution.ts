// What the herd's rexes evolve into for a few seconds (ContributorHerd.vue).
import { ref } from 'vue'
import type { Dino } from '../community/dinos.ts'

/** An evolved rex takes one of these colours (inks.css). */
const INKS = ['amber', 'rose', 'blue', 'violet', 'orange'] as const

export interface Evolution {
  /** Evolves a rex (`on`), or turns it back. */
  readonly evolve: (index: number, on: boolean) => void
  readonly evolved: (index: number) => boolean
  /** The species an evolved rex is, if there are any to be. */
  readonly became: (index: number) => Dino | undefined
  /** A rex's classes: its own shade of green, or its colour and size while it is evolved. */
  readonly look: (index: number) => string[]
}

export function useEvolution(species: () => readonly Dino[]): Evolution {
  const now = ref(new Set<number>())
  const evolved = (index: number): boolean => now.value.has(index)
  const became = (index: number): Dino | undefined => (evolved(index) ? species()[index % species().length] : undefined)
  return {
    evolve: (index, on) => {
      now.value[on ? 'add' : 'delete'](index)
    },
    evolved,
    became,
    look: (index) =>
      evolved(index)
        ? ['evolved', `ink-${String(INKS[index % INKS.length])}`, ...(became(index) ? ['other'] : [])]
        : [`shade-${String(index % 4)}`],
  }
}
