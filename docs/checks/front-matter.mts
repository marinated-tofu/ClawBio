// Validates the front matter of every tracked hand-written Markdown page in site/ against
// front-matter.schema.json with ajv (MDN's front-matter linter does the same for its pages).
// Generated pages (.vitepress/generated/manifest.json, gitignored) are left out: their front
// matter comes from the generator, which has its own tests.
//   npm run lint:frontmatter
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { Ajv } from 'ajv'
import matter from 'gray-matter'

const SITE = join(import.meta.dirname, '..')
const schema = JSON.parse(readFileSync(join(import.meta.dirname, 'front-matter.schema.json'), 'utf8')) as object
const validate = new Ajv({ allErrors: true, strict: false }).compile(schema)
const files = execFileSync('git', ['ls-files', '*.md'], { cwd: SITE, encoding: 'utf8' })
  .split('\n')
  .filter((f) => f !== '')
const problems = files.flatMap((file) => {
  const { data } = matter(readFileSync(join(SITE, file), 'utf8'))
  if (validate(data)) {
    return []
  }
  return (validate.errors ?? []).map(
    (e) => `${file}: ${e.instancePath || '(front matter)'} ${e.message ?? ''} ${JSON.stringify(e.params)}`,
  )
})
for (const p of problems) {
  console.log(`FAIL ${p}`)
}
console.log(`front matter: ${files.length} pages, ${problems.length} problems`)
process.exit(problems.length > 0 ? 1 : 0)
