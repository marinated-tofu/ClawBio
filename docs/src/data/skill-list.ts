// The skill library's page (skills/index.mdx): its list, and its graph.
import { graphSkill, skills } from './skills.ts'

// The catalog's words (its controls and counts), with the page's other text.
export const labels = {
  filter: 'Filter skills',
  search: 'Search skills',
  placeholder: 'Try RNA-seq, variants, proteomics…',
  reset: 'Reset',
  count: '{shown} of {total} skills',
  list: 'Skills',
  tags: 'Tags:',
  read: 'Read the {name} documentation',
}
export const view = {
  id: 'skill',
  filters: [
    {
      key: 'status',
      label: 'Status',
      all: 'All statuses',
      options: [
        { value: 'mvp', label: 'Core' },
        { value: 'planned', label: 'Extended' },
      ],
    },
    { key: 'tag', label: 'Tag', all: 'All tags' },
  ],
}

// The graph's words, then its skills.
export const graphLabels = {
  graph: 'Graph of every skill, grouped by theme. The list below has the same skills.',
  full: 'Full screen',
  replay: 'Replay',
  close: 'Close',
  works: 'Works with',
  open: 'Open the skill page',
}
export const graph = skills.map((skill) => graphSkill(skill))

export const items = skills.map((skill) => ({
  id: skill.name,
  title: skill.title,
  link: `/docs/skills/${skill.name}`,
  meta: [`v${skill.version.replace(/^v/u, '')}`, `Licence: ${skill.license}`],
  badge: skill.core ? { text: 'Core', type: 'tip' } : { text: 'Extended', type: 'info' },
  description: skill.description,
  tags: [...skill.plainTags],
  facets: { status: skill.core ? 'mvp' : 'planned', tag: [...skill.plainTags] },
  keywords: [skill.name, skill.cli_alias ?? '', ...skill.tags].join(' '),
}))
