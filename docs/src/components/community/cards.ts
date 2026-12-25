// What a card of PixelCards.vue holds.
import type { Dino } from './dinos.ts'
import type { Link } from '../links.ts'
import type { PixelArt } from '../home/pixel-art.ts'

export interface Card {
  title: string
  text: string
  /** A small line of its own: when, where, by whom. */
  note?: string
  /** A nine by nine drawing; without one, a rex or another dino. */
  art?: PixelArt
  dino?: Dino | undefined
  crown?: boolean
  /** Where the title links to. */
  link?: string
  links?: readonly Link[]
  /** A large word, the lines of a command or a row of tests instead of a drawing. */
  word?: string
  code?: readonly string[]
  tests?: { pass: number; total: number }
  /** A mosaic tile's size: twice as wide, or twice as wide and high. */
  size?: 'big' | 'wide'
  /** A place still open: drawn as an outline. */
  open?: boolean
}
