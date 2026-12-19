// HTTP smoke test of the built site: key routes, the 404 page, crawler and agent files, every URL in
// sitemap.xml, and the agent-skills index (each SKILL.md must match its sha256 digest).
//   npm run build && npm run test:http          (TEST_BASE_URL=http://localhost:4173 to test another server)
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { BASE, serve, writeReport } from './lib.ts'

const local = process.env.TEST_BASE_URL ? null : await serve()
const origin = (process.env.TEST_BASE_URL ?? local!.origin).replace(/\/$/, '')
const checks: { path: string; status: number; type: string; ms: number }[] = []
const failures: string[] = []

async function get(path: string, expect = 200, type?: RegExp, body?: RegExp): Promise<string> {
  const start = performance.now()
  const res = await fetch(origin + path)
  const text = await res.text()
  const ct = res.headers.get('content-type') ?? ''
  checks.push({ path, status: res.status, type: ct.split(';')[0]!, ms: Math.round(performance.now() - start) })
  try {
    assert.equal(res.status, expect, `${path}: HTTP ${res.status}`)
    checkBody(path, ct, text, { type, body, page: ct.includes('text/html') && expect === 200 })
  } catch (e) {
    failures.push((e as Error).message)
  }
  return text
}

/** Content type, a <title> on HTML pages, and an expected body pattern. */
function checkBody(
  path: string,
  ct: string,
  text: string,
  want: { type: RegExp | undefined; body: RegExp | undefined; page: boolean },
) {
  if (want.type) assert.match(ct, want.type, `${path}: content-type ${ct}`)
  if (want.page) assert.match(text, /<title>[^<]+<\/title>/, `${path}: no <title>`)
  if (want.body) assert.match(text, want.body, `${path}: body does not match ${want.body}`)
}

const html = /text\/html/
for (const p of [
  '',
  'guide/',
  'tutorials/',
  'skills/',
  'skills/pharmgx-reporter',
  'reference/skillmd-spec',
  'benchmarks/',
  'hackathon/berlin/',
  'community/',
])
  await get(BASE + p, 200, html)
await get(BASE + 'this-page-does-not-exist', 404, html)
await get(BASE + 'robots.txt', 200, /text\/plain/, new RegExp(`Sitemap: https://clawbio\\.ai${BASE}sitemap\\.xml`))
await get(BASE + 'llms.txt', 200, /text\/plain/, /^# ClawBio/m)
await get(BASE + 'llms-full.txt', 200, /text\/plain/, /SKILL|skill/)
const sitemap = await get(BASE + 'sitemap.xml', 200, /xml/, /<urlset/)
const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]!).pathname)
if (locs.length < 50) failures.push(`sitemap.xml lists only ${locs.length} URLs`)
if (locs.some((l) => !l.startsWith(BASE))) failures.push(`sitemap.xml has URLs outside ${BASE}`)
let sitemapOk = 0
for (const l of locs) {
  const res = await fetch(origin + l, { method: 'HEAD' })
  if (res.status === 200) sitemapOk++
  else failures.push(`sitemap ${l}: HTTP ${res.status}`)
}
const index = JSON.parse(await get(BASE + '.well-known/agent-skills/index.json', 200, /json/)) as {
  skills: { name: string; url: string; digest: string }[]
}
if (index.skills.length < 50) failures.push(`agent-skills index lists only ${index.skills.length} skills`)
let digestsOk = 0
for (const s of index.skills) {
  const res = await fetch(origin + s.url)
  const buf = Buffer.from(await res.arrayBuffer())
  if (res.status === 200 && 'sha256:' + createHash('sha256').update(buf).digest('hex') === s.digest) digestsOk++
  else failures.push(`agent skill ${s.name}: HTTP ${res.status} or digest mismatch`)
}
local?.server.close()
const report = {
  origin,
  base: BASE,
  checks,
  sitemap: { urls: locs.length, ok: sitemapOk },
  agentSkills: { skills: index.skills.length, digestsOk },
  failures,
}
const file = writeReport('http.json', report)
console.log(
  `http: ${checks.length} routes, sitemap ${sitemapOk}/${locs.length} URLs 200, agent-skills ${digestsOk}/${index.skills.length} digests match, ${failures.length} failures. Report: ${file}`,
)
for (const f of failures.slice(0, 30)) console.log('  ' + f)
process.exit(failures.length ? 1 : 0)
