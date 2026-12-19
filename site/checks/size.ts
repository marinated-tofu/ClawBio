// Bundle budgets over .vitepress/dist: every JS and CSS file compressed with gzip -9 and brotli q11,
// checked against the per-entry limits in checks/budgets.json, plus the total the home page loads.
// Also flags (in the report, without failing) images over images.maxBytes and <img> tags in built pages without width and height.
//   npm run build && npm run test:size
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { brotliCompressSync, constants, gzipSync } from 'node:zlib'
import { BASE, DIST, walk, writeReport } from './lib.ts'

interface Rule {
  name: string
  pattern: string
  gzip: number
  brotli: number
}
const budgets = JSON.parse(readFileSync(new URL('budgets.json', import.meta.url), 'utf8')) as {
  files: Rule[]
  initial: { page: string; gzip: number; brotli: number }
  images: { maxBytes: number }
}
const ASSETS = join(DIST, 'assets')
const measure = (file: string): { raw: number; gzip: number; brotli: number } => {
  const buf = readFileSync(file)
  return {
    raw: buf.length,
    gzip: gzipSync(buf, { level: 9 }).length,
    brotli: brotliCompressSync(buf, { params: { [constants.BROTLI_PARAM_QUALITY]: 11 } }).length,
  }
}
const problems: string[] = []
const entries: Record<
  string,
  { files: number; raw: number; gzip: number; brotli: number; largest: string; largestGzip: number }
> = {}
for (const f of walk(ASSETS).filter((name) => /\.(js|css)$/u.test(name))) {
  const rule = budgets.files.find((r) => new RegExp(r.pattern, 'u').test(f))
  if (!rule) {
    continue
  }
  const s = measure(join(ASSETS, f))
  const e = entries[rule.name] ?? { files: 0, raw: 0, gzip: 0, brotli: 0, largest: '', largestGzip: 0 }
  entries[rule.name] = e
  e.files += 1
  e.raw += s.raw
  e.gzip += s.gzip
  e.brotli += s.brotli
  if (s.gzip > e.largestGzip) {
    Object.assign(e, { largest: f, largestGzip: s.gzip })
  }
  if (s.gzip > rule.gzip) {
    problems.push(`${f} (${rule.name}): gzip ${s.gzip} > ${rule.gzip}`)
  }
  if (s.brotli > rule.brotli) {
    problems.push(`${f} (${rule.name}): brotli ${s.brotli} > ${rule.brotli}`)
  }
}

// What the home page loads up front: its stylesheets, module scripts and modulepreloads.
const home = readFileSync(join(DIST, budgets.initial.page), 'utf8')
const initialFiles = [...home.matchAll(/<(?:link|script)\b[^>]*?(?:href|src)="([^"]+\.(?:js|css))"/gu)]
  .flatMap((m) => m.slice(1, 2))
  .filter((u) => u.startsWith(BASE))
  .map((u) => u.slice(BASE.length))
const initial = { files: [...new Set(initialFiles)], gzip: 0, brotli: 0 }
for (const f of initial.files) {
  const s = measure(join(DIST, f))
  initial.gzip += s.gzip
  initial.brotli += s.brotli
}
if (initial.gzip > budgets.initial.gzip) {
  problems.push(`home page initial load: gzip ${initial.gzip} > ${budgets.initial.gzip}`)
}
if (initial.brotli > budgets.initial.brotli) {
  problems.push(`home page initial load: brotli ${initial.brotli} > ${budgets.initial.brotli}`)
}

// Images: heavy files, and <img> without intrinsic size (layout shift).
const images = walk(DIST).filter((f) => /\.(png|jpe?g|gif|webp|avif|svg)$/iu.test(f))
const heavyImages = images
  .map((f) => ({ file: f, bytes: readFileSync(join(DIST, f)).length }))
  .filter((i) => i.bytes > budgets.images.maxBytes)
const unsized: string[] = []
for (const f of walk(DIST).filter((name) => name.endsWith('.html'))) {
  for (const m of readFileSync(join(DIST, f), 'utf8').matchAll(/<img\b[^>]*>/giu)) {
    const [tag] = m
    if (!/\bwidth=/u.test(tag) || !/\bheight=/u.test(tag)) {
      unsized.push(`${f}: ${tag.slice(0, 120)}`)
    }
  }
}

const file = writeReport('size.json', {
  budgets,
  entries,
  initial,
  images: images.length,
  heavyImages,
  unsizedImages: unsized,
  problems,
})
for (const [name, e] of Object.entries(entries)) {
  console.log(
    `${name.padEnd(24)} ${String(e.files).padStart(4)} files  gzip ${(e.gzip / 1024).toFixed(1)} KB  brotli ${(e.brotli / 1024).toFixed(1)} KB  largest ${e.largest} (${(e.largestGzip / 1024).toFixed(1)} KB gz)`,
  )
}
console.log(
  `home initial load: ${initial.files.length} files, gzip ${(initial.gzip / 1024).toFixed(1)} KB, brotli ${(initial.brotli / 1024).toFixed(1)} KB`,
)
console.log(
  `flagged: ${heavyImages.length} images over ${budgets.images.maxBytes / 1024} KB, ${unsized.length} <img> without width/height (see report)`,
)
console.log(`size: ${problems.length} budget problems. Report: ${file}`)
for (const p of problems.slice(0, 60)) {
  console.log(`  ${p}`)
}
process.exit(problems.length > 0 ? 1 : 0)
