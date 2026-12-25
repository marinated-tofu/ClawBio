// ClawBio's events for the Events page. LUMA_API_KEY is a key of the ClawBio calendar (Luma: Settings,
// Developer). Without it (previews, local builds), with SITE_LIVE_NUMBERS=0 (CI's audits and screenshots) or
// when Luma does not answer, the events come from the sample in luma-events.json, in the format of its answer.
import { lumaData, lumaEntries, lumaOrSample } from './luma.ts'
import type { LumaPage } from './luma.ts'
import sample from './luma-events.json' with { type: 'json' }

const { entries } = sample as LumaPage
const key = process.env['LUMA_API_KEY']
const now = new Date()

export const luma =
  key && process.env['SITE_LIVE_NUMBERS'] !== '0'
    ? await lumaOrSample(
        entries,
        () => lumaEntries(fetch, key),
        now,
        // "::warning::" shows it on the GitHub Actions run.
        (reason) => {
          console.warn(`::warning::[luma] ${reason}; using the sample events`)
        },
      )
    : lumaData(entries, now)
