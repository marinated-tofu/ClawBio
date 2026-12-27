// The skills that the landing page (home/index.mdx) shows, and its library in one sentence.
import type { Card } from '../components/community/cards.ts'
import { formatCount, n } from './site-facts.ts'
import { skills, towers } from './skills.ts'

/** The skills that the page shows as cards, before one for all the others. */
const shown = [
  {
    title: 'PharmGx Reporter',
    text: 'Pharmacogenomic report from 23andMe or AncestryDNA data.',
    art: 'pill',
    link: '/docs/skills/pharmgx-reporter',
  },
  {
    title: 'NutriGx Advisor',
    text: 'Personalised nutrition report from consumer genetic data.',
    art: 'flask',
    link: '/docs/skills/nutrigx',
  },
  {
    title: 'GWAS Lookup',
    text: 'Federated variant lookup across 9 genomic databases.',
    art: 'peaks',
    link: '/docs/skills/gwas-lookup',
  },
  {
    title: 'GWAS polygenic risk',
    text: 'Polygenic risk scores from the PGS Catalog across 6 traits.',
    art: 'dna',
    link: '/docs/skills/gwas-prs',
  },
  {
    title: 'Equity Scorer',
    text: 'Diversity and equity metrics from VCF or ancestry data.',
    art: 'crowd',
    link: '/docs/skills/equity-scorer',
  },
] satisfies Card[]
export const showcase = [
  ...shown,
  {
    title: `${formatCount(skills.length - shown.length)} more skills`,
    text: 'Search the full catalogue by name or theme.',
    art: 'grid',
    link: '/docs/skills/',
  },
] satisfies Card[]
export const library = `${n.skills} skills in ${String(towers.length)} themes: ${towers.map((t) => `${t.name} ${String(t.skills)}`).join(', ')}.`
