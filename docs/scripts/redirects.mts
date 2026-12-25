// The redirects of docs.clawbio.ai, the documentation's address before it moved to clawbio.ai/docs/, into
// redirects-dist/: a page for each old address and a 404.html that keeps any other path. ClawBio/docs publishes
// the folder (cutover/docs-repo-deploy.yml, which has Node and nothing else installed).
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import moved from '../redirects/docs-site.json' with { type: 'json' }
import { redirectPage } from '../src/redirects.ts'

const OUT = join(import.meta.dirname, '..', 'redirects-dist')
const TARGET = 'https://clawbio.ai/docs'
const SAYS = 'The ClawBio documentation has moved to'

rmSync(OUT, { recursive: true, force: true })
for (const [from, to] of Object.entries(moved)) {
  mkdirSync(join(OUT, from), { recursive: true })
  writeFileSync(join(OUT, from, 'index.html'), redirectPage(TARGET + to, SAYS))
}
writeFileSync(
  join(OUT, '404.html'),
  `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>This page has moved</title>
<meta name="robots" content="noindex">
<script>location.replace(${JSON.stringify(TARGET)} + location.pathname + location.search + location.hash)</script>
</head>
<body>
<p>${SAYS} <a href="${TARGET}/">${TARGET}/</a>.</p>
</body>
</html>
`,
)
writeFileSync(join(OUT, 'CNAME'), 'docs.clawbio.ai\n')
writeFileSync(join(OUT, '.nojekyll'), '')
console.log(`${Object.keys(moved).length} redirects and a 404.html in redirects-dist/`)
