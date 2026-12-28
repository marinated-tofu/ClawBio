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
