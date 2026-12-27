import type { LumaData, LumaEvent } from '../../data/luma.ts'
import { DINOS } from './dinos.ts'
import type { DinoName } from './dinos.ts'
import type { EventLink, ListedEvent, NextEvent, PastEvent, TicketLabels, WallLabels } from './types.ts'

const INKS = ['bright', 'pale', 'deep', 'plain'] as const
const slugOf = (l: EventLink): string => l.href.replace(/^https:\/\/luma\.com\//u, '')

function plainCard(e: LumaEvent, labels: WallLabels): PastEvent {
  const names = Object.keys(DINOS).filter((name): name is DinoName => name in DINOS)
  const pick = Array.from(e.slug, (c) => c.codePointAt(0) ?? 0).reduce((a, b) => a + b, 0)
  const place = e.place ?? (e.online ? labels.online : undefined)
  const elsewhere = e.online ? 'online' : 'meetup'
  return {
    kind: /hackathon/iu.test(e.title) ? 'hackathon' : elsewhere,
    date: e.date,
    title: e.title,
    ...(place !== undefined && { place }),
    poster: {
      word: e.city ?? (e.online ? labels.online : 'ClawBio'),
      dino: names[pick % names.length] ?? 'rex',
      ink: INKS[pick % INKS.length] ?? 'bright',
    },
    links: [{ text: labels.page, href: e.href }],
  }
}

export function wallEvents(listed: readonly ListedEvent[], luma: LumaData, labels: WallLabels): PastEvent[] {
  const past = new Map(luma.past.map((e) => [e.slug, e]))
  const written = listed.flatMap(({ luma: slug, starts, ...own }) => {
    if (slug === undefined) {
      return [{ starts: starts ?? '', card: { kind: '', date: '', title: '', poster: {}, links: [], ...own } }]
    }
    const e = past.get(slug)
    return e === undefined
      ? []
      : [
          {
            starts: e.starts,
            card: {
              ...plainCard(e, labels),
              ...own,
              links: [{ text: labels.page, href: e.href }, ...(own.links ?? [])],
            },
          },
        ]
  })
  const covered = new Set(listed.flatMap((e) => [e.luma, ...(e.links ?? []).map((l) => slugOf(l))]))
  const fresh = luma.past
    .filter((e) => !covered.has(e.slug))
    .map((e) => ({ starts: e.starts, card: plainCard(e, labels) }))
  return [...written, ...fresh].toSorted((a, b) => Date.parse(b.starts) - Date.parse(a.starts)).map(({ card }) => card)
}

export function nextEvent(luma: LumaData, closed: NextEvent, labels: TicketLabels): NextEvent {
  const [e] = luma.upcoming
  if (e === undefined) {
    return closed
  }
  const place = e.place ?? (e.online ? labels.online : undefined)
  return {
    title: e.title,
    date: { days: e.days, month: e.month, weekdays: e.weekdays },
    facts: [e.time, ...(place === undefined ? [] : [place])],
    links: [{ text: e.open ? labels.register : labels.details, href: e.href }, ...closed.links],
  }
}
