// Build-time list of ClawBio's events for home/events/index.md, from Luma's API (luma.ts).
// LUMA_API_KEY is a key of the ClawBio calendar (Luma: Settings, Developer). Without it (previews,
// local builds), with SITE_LIVE_NUMBERS=0 (CI's audits and screenshots) or when Luma does not
// answer, the events come from the sample in luma-events.json, in the format of Luma's answer.
import { readFileSync } from 'node:fs'
import { defineLoader } from 'vitepress'
import { lumaData, lumaEntries, overlay } from './luma.ts'
import type { LumaData, LumaEntry, LumaPage } from './luma.ts'

async function entries(): Promise<LumaEntry[]> {
  const sample = (JSON.parse(readFileSync(new URL('luma-events.json', import.meta.url), 'utf8')) as LumaPage).entries
  const key = process.env['LUMA_API_KEY'] ?? ''
  if (key === '' || process.env['SITE_LIVE_NUMBERS'] === '0') {
    console.warn('[luma] no live events asked for; using the sample in luma-events.json')
    return sample
  }
  try {
    return overlay(sample, await lumaEntries(fetch, key))
  } catch (error) {
    // "::warning::" shows it on the GitHub Actions run.
    console.warn(`::warning::[luma] ${error instanceof Error ? error.message : String(error)}; using the sample events`)
    return sample
  }
}

export declare const data: LumaData

export default defineLoader({
  load: async (): Promise<LumaData> => lumaData(await entries(), new Date()),
})
