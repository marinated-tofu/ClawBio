// Fails when the built site carries a secret, an internal host or IP, or a path from someone's machine.
// Scans every text file in .vitepress/dist. Documented exceptions (a tutorial that tells readers to open
// http://localhost:8501 on their own machine) live in checks/guard-allow.json with a reason each.
//   npm run build && npm run guard
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { DIST, walk, writeReport } from './lib.ts'

const RULES: [string, RegExp][] = [
  ['private key', /-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----/],
  ['AWS access key', /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/],
  ['GitHub token', /\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b/],
  ['Anthropic key', /\bsk-ant-[A-Za-z0-9_-]{20,}/],
  ['OpenAI-style key', /\bsk-(?:proj-)?[A-Za-z0-9]{32,}\b/],
  ['Google API key', /\bAIza[0-9A-Za-z_-]{35}\b/],
  ['Slack token', /\bxox[abprs]-[A-Za-z0-9-]{10,}/],
  ['Stripe live key', /\b[rs]k_live_[A-Za-z0-9]{20,}/],
  ['JWT', /\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/],
  ['credential in URL', /\b[a-z][a-z0-9+.-]*:\/\/[^\s/:@"'<>]+:[^\s/@"'<>]{3,}@[a-z0-9.-]+/i],
  [
    'private IPv4',
    /\b(?:10\.(?:\d{1,3}\.){2}\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b/,
  ],
  ['internal host', /\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:internal|corp|lan|intranet)\b/i],
  ['loopback URL', /\bhttps?:\/\/(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d+)?/i],
  [
    'local path',
    /(?:\/home\/[a-z_][a-z0-9_-]*\/|\/Users\/[A-Za-z][\w.-]*\/|[A-Z]:\\Users\\|\/root\/|\/mnt\/(?:user-data|project-files)\/)/,
  ],
]
type Allow = { file: string; rule: string; match: string; reason: string }
const allow = (JSON.parse(readFileSync(new URL('./guard-allow.json', import.meta.url), 'utf8')) as { allow: Allow[] })
  .allow
const used = new Set<Allow>()
const hits: { file: string; line: number; rule: string; match: string }[] = []
const files = walk(DIST).filter((f) => /\.(html|js|mjs|css|json|txt|md|xml|svg|map)$/.test(f))
for (const f of files) {
  readFileSync(join(DIST, f), 'utf8')
    .split('\n')
    .forEach((line, i) => {
      for (const [rule, re] of RULES) {
        for (const m of line.matchAll(new RegExp(re.source, re.flags + 'g'))) {
          const a = allow.find((x) => x.rule === rule && new RegExp(x.file).test(f) && m[0].startsWith(x.match))
          if (a) used.add(a)
          else hits.push({ file: f, line: i + 1, rule, match: m[0].slice(0, 80) })
        }
      }
    })
}
const unused = allow.filter((a) => !used.has(a))
const file = writeReport('guard.json', {
  files: files.length,
  rules: RULES.map(([r]) => r),
  allowed: used.size,
  unusedAllowances: unused,
  hits,
})
console.log(
  `guard: ${files.length} files, ${RULES.length} rules, ${hits.length} hits, ${used.size} documented exceptions used. Report: ${file}`,
)
for (const h of hits.slice(0, 40)) console.log(`  ${h.file}:${h.line} ${h.rule}: ${h.match}`)
for (const a of unused) console.log(`  unused allowance (remove it): ${a.rule} ${a.match} in ${a.file}`)
process.exit(hits.length || unused.length ? 1 : 0)
