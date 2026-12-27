// As few components as possible, each reusable (site rule 5):
//   - every component is in src/components/ or is a layout;
//   - there are at most MAX of them, beside the parts of the page's own frame (src/components/page/);
//   - each is used by at least two pages or components, unless ONE_PLACE says why it has just one;
//   - no page has styles of its own: no stylesheet beside the shared ones, and no <style> in a Markdown page.
//   npm run check:components          (part of npm run verify)
import { globSync, readFileSync } from 'node:fs'
import { basename, extname } from 'node:path'
import process from 'node:process'

const MAX = 39
/** Components with one place, each with its reason. */
const ONE_PLACE: Readonly<Record<string, string>> = {
  HelixHero: "the landing page's first screen",
  InstallBar: "the landing page's install command, first and last on the page",
  SourceBelt: "the landing page's evidence sources",
  ScrollScene: 'the landing page, for its two scrolling scenes',
  NotebookField: "the landing page's study of published notebooks",
  SameAnswer: "the landing page's two runs of one skill",
  DrugRule: "the landing page's picture of what a skill is",
  SkillSkyline: "the landing page's picture of the library",
  EventHero: "the Events page's first screen and next event",
  EventWall: "the Events page's past events",
  SkillGraph: "the skill catalogue's map of all skills",
  BenchHero: "the Benchmarks page's first screen and the run's picture",
  EventTrail: "the community page's year of events",
  TrailMap: "EventTrail's map",
  DataTable: "DataList's table",
  DataCell: "DataTable's cells",
  DataCards: "DataList's cards",
  CardArt: "PixelCards' pictures",
  HatchRex: "the community page's egg",
  ContributorRace: "the contributors page's commit race",
  PixelCards: 'the community page, for its workshops, its skills and its people',
  RexCrowd: 'the community page, for the people who came',
  DesignToken: "the design system's colours, spacing and corners",
  TypeSample: "the design system's type scale",
  EaseCurve: "the design system's easing curves",
  DesignSample: "the design system's live controls",
  SampleChart: "the design system's charts",
  SparkLine: "the design system's trends in a table",
  StatTile: "the design system's headline number",
  SkillDemo: 'every skill page',
  SkillNeighbours: 'every skill page',
}

const find = (...globs: string[]): string[] =>
  globSync(globs, { exclude: ['node_modules/**', '.output/**', 'public/**', 'redirects-dist/**', 'test-results/**'] })
const all = find('**/*.{vue,astro}').filter((file) => !file.startsWith('src/pages/'))
const components = all.filter((file) => !/^src\/(?:layouts|components\/page)\//u.test(file))
const pages = find('**/*.{md,mdx}', 'src/pages/**/*.astro')
const text = new Map([...new Set([...all, ...pages])].map((file) => [file, readFileSync(file, 'utf8')]))

const usersOf = (file: string): string[] =>
  [...text].filter(([user, source]) => user !== file && source.includes(`/${basename(file)}'`)).map(([user]) => user)

const errors = [
  ...all
    .filter((file) => !/^src\/(?:components|layouts)\//u.test(file))
    .map((file) => `${file}: a component outside src/components/`),
  ...components
    .map((file) => ({ file, name: basename(file, extname(file)), users: usersOf(file) }))
    .filter(({ name, users }) => users.length < (name in ONE_PLACE ? 1 : 2))
    .map(({ file, users }) => `${file}: used by ${users.join(', ') || 'nothing'}; a component has two places or more`),
  ...find('**/*.css')
    .filter((file) => !/^src\/(?:styles|components)\//u.test(file))
    .map((file) => `${file}: a stylesheet that is not in src/styles/ or beside its component`),
  ...pages
    .filter((file) => !file.endsWith('.astro') && /^<style\b/mu.test(text.get(file) ?? ''))
    .map((file) => `${file}: a page with a <style> of its own`),
]
if (components.length > MAX) {
  errors.push(`${components.length} components; the site may have at most ${MAX}`)
}
for (const error of errors) {
  console.error(`✗ ${error}`)
}
console.log(`components: ${components.length} of at most ${MAX}, ${errors.length} errors`)
process.exitCode = errors.length > 0 ? 1 : 0
