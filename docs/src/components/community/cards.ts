import type { Dino } from './dinos.ts'
import type { Link } from '../links.ts'
import type { PixelArt } from '../home/pixel-art.ts'

export interface Card {
  title: string
  text: string
  note?: string
  art?: PixelArt
  dino?: Dino | undefined
  crown?: boolean
  link?: string
  links?: readonly Link[]
}
