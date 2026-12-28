import { shallowRef } from 'vue'
import type { Dino } from './dinos.ts'

export const INKS = ['green', 'amber', 'rose', 'blue', 'violet', 'orange'] as const
export type Ink = (typeof INKS)[number]

export interface Guest {
  name: string
  dino: Dino
  ink: Ink
}
export const visitor = shallowRef<Guest>()
