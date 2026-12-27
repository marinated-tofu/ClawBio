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

export interface NextEvent {
  title: string
  text?: string
  links: EventLink[]
  date?: { days: string; month: string; weekdays?: string }
  facts?: string[]
}

export interface PastEvent {
  kind: string
  date: string
  title: string
  lang?: string
  place?: string
  guests?: number
  poster: { word?: string; dino?: DinoName; photo?: string; ink?: 'bright' | 'pale' | 'deep' | 'plain' }
  links: EventLink[]
}

export interface ListedEvent extends Partial<PastEvent> {
  luma?: string
  starts?: string
}

export interface TicketLabels {
  register: string
  details: string
  online: string
}

export interface WallLabels {
  show: string
  all: string
  kinds: Record<string, string>
  guests: string
  page: string
  online: string
  more: EventLink
}
