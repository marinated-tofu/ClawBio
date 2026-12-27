import type { VNode } from 'vue'
import { clamp, randomFrom } from '../draw.ts'
import type { Visual } from '../draw.ts'
import { CHARTS } from './charts.ts'
import { GENOME } from './genome.ts'
import { LISTS } from './lists.ts'

// oxlint-disable-next-line typescript/no-unsafe-type-assertion -- the settings come from JSON, a different shape for each name
const VISUALS = { ...CHARTS, ...GENOME, ...LISTS } as unknown as Readonly<Record<string, Visual<object>>>

export function drawVisual(name: string, progress: number, settings: object, seed: string): VNode[] {
  return VISUALS[name]?.(clamp(progress), settings, randomFrom(seed)) ?? []
}
