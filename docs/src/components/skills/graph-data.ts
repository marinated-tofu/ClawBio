import type { Size } from './force.ts'

export interface GraphSkill {
  name: string
  title: string
  theme: string
  description?: string
  links?: string[]
}

export interface GraphTheme {
  id: string
  name: string
}

export interface Layout {
  links: (readonly [number, number])[]
  near: Set<number>[]
  places: (readonly [number, number])[]
}

export function layoutOf(
  skills: readonly GraphSkill[],
  themes: readonly GraphTheme[],
  { width, height }: Size,
): Layout {
  const at = new Map(skills.map((s, i) => [s.name, i]))
  const links = skills.flatMap((s, i) =>
    (s.links ?? [])
      .map((l) => at.get(l))
      .filter((j) => j !== undefined)
      .map((j) => [i, j] as const),
  )
  const near = skills.map(() => new Set<number>())
  for (const [a, b] of links) {
    near[a]?.add(b)
    near[b]?.add(a)
  }
  const middle = [width / 2, height / 2] as const
  const ring = new Map(
    themes.map((t, i) => {
      const angle = (i / themes.length) * 2 * Math.PI - Math.PI / 2
      return [t.id, [middle[0] + width * 0.4 * Math.cos(angle), middle[1] + height * 0.37 * Math.sin(angle)] as const]
    }),
  )
  return { links, near, places: skills.map((s) => ring.get(s.theme) ?? middle) }
}

/** A skill, and the ones it works with. */
export interface Neighbourhood {
  readonly skill: GraphSkill
  readonly neighbours: GraphSkill[]
}
