// What the Events page's front matter (home/events/index.md) passes to EventHero and EventWall.
import type { DinoName } from './dinos.ts'

export interface EventLink {
  text: string
  href: string
}

export interface Photo {
  src: string
  alt: string
  width: number
  height: number
}

/** The band under the first screen: a ticket when it has a date, else what to do meanwhile. */
export interface NextEvent {
  title: string
  text: string
  links: EventLink[]
  /** "5–6", "December 2026", "Saturday and Sunday" */
  date?: { days: string; month: string; weekdays?: string }
  facts?: string[]
}

export interface PastEvent {
  /** A key of the labels' `kinds`. */
  kind: string
  date: string
  title: string
  /** The title's language when it is not the page's. */
  lang?: string
  place: string
  /** Guests on Luma, where Luma shows them. */
  guests?: number
  /** A photo, or a word with a dinosaur (dinos.ts) in one of the poster inks, or all three. */
  poster: { word?: string; dino?: DinoName; photo?: string; ink?: 'bright' | 'pale' | 'deep' | 'plain' }
  links: EventLink[]
}

export interface WallLabels {
  /** The filter's name, "All", and each kind's plural. */
  show: string
  all: string
  kinds: Record<string, string>
  /** "{count} guests on Luma" */
  guests: string
  /** The last card, which leads to the calendar. */
  more: EventLink
}
