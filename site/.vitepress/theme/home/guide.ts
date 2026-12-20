// The two workshop guides (workshop-30x-wgs, workshop-variant-interpretation) share their
// layout; these are the rows and cards each guide fills it with.

/** A row of a guide's "Essential links" table; `internal` links are paths of this site. */
export interface GuideLink {
  name: string
  href: string
  text: string
  notes: string
  internal?: boolean
}

/** A titled card: a skill the workshop uses, or a take-home message. */
export interface GuideCard {
  title: string
  text: string
}

/** A guide's top: section nav, hero and contents (ids and labels), and its Colab notebook. */
export interface GuideIntro {
  nav: [string, string][]
  toc: [string, string][]
  badge: string
  lead: string
  meta: string
  colab: string
}

/** A guide's materials: its links, the skills it uses and how long the practical takes. */
export interface GuideMaterialsData {
  links: GuideLink[]
  skills: GuideCard[]
  minutes: number
}

/** A guide's setup step: its Colab notebook and what the first cells print. */
export interface GuideSetup {
  colab: string
  outputs: string[]
}
