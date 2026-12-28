export const BRITISH: Readonly<Record<string, string>> = {
  color: 'colour',
  colors: 'colours',
  colored: 'coloured',
  coloring: 'colouring',
  analyze: 'analyse',
  analyzes: 'analyses',
  analyzed: 'analysed',
  analyzing: 'analysing',
  analyzer: 'analyser',
  organize: 'organise',
  organized: 'organised',
  organizes: 'organises',
  organizing: 'organising',
  organization: 'organisation',
  organizations: 'organisations',
  summarize: 'summarise',
  summarizes: 'summarises',
  summarized: 'summarised',
  summarizing: 'summarising',
  personalized: 'personalised',
  optimize: 'optimise',
  optimized: 'optimised',
  optimizing: 'optimising',
  optimization: 'optimisation',
  standardize: 'standardise',
  standardized: 'standardised',
  normalize: 'normalise',
  normalized: 'normalised',
  normalization: 'normalisation',
  visualize: 'visualise',
  visualized: 'visualised',
  visualization: 'visualisation',
  visualizations: 'visualisations',
  recognize: 'recognise',
  recognized: 'recognised',
  prioritize: 'prioritise',
  prioritized: 'prioritised',
  customize: 'customise',
  customized: 'customised',
  initialize: 'initialise',
  initialized: 'initialised',
  behavior: 'behaviour',
  behaviors: 'behaviours',
  favor: 'favour',
  favorite: 'favourite',
  center: 'centre',
  centers: 'centres',
  catalog: 'catalogue',
  catalogs: 'catalogues',
  modeling: 'modelling',
  labeled: 'labelled',
  labeling: 'labelling',
  canceled: 'cancelled',
  traveling: 'travelling',
  license: 'licence',
  defense: 'defence',
  gray: 'grey',
  tumor: 'tumour',
  tumors: 'tumours',
  pediatric: 'paediatric',
  hematology: 'haematology',
  leukemia: 'leukaemia',
  anemia: 'anaemia',
}

const NAMED = /^(?:GWAS|PGS|EBI|NHGRI-EBI|OpenClaw|MIT|Apache|BSD|GNU|Public|Commons)$/u

const LICENCE_NOUN =
  /^(?:a|an|the|this|that|its|their|your|our|any|each|same|data|model|software|code|permissive|open|cc0|cc-by)$/u

const isRight = (word: string, before: string): boolean =>
  (/^[A-Z]/u.test(word) && NAMED.test(before)) ||
  (/^licen[sc]e$/iu.test(word) && !LICENCE_NOUN.test(before.toLowerCase()))

export function americanWords(text: string): [string, string][] {
  const tokens = text.split(/\s+/u)
  return tokens
    .map((token, i): [string, string] => [
      token.replaceAll(/^[("'“‘]+|[)"'”’,;:.!?]+$/gu, ''),
      (tokens[i - 1] ?? '').replaceAll(/[^\w-]/gu, ''),
    ])
    .filter(([w]) => !/[-_/.@#\d]/u.test(w) && w !== w.toUpperCase() && BRITISH[w.toLowerCase()] !== undefined)
    .filter(([w, before]) => !isRight(w, before))
}

export function capitalWords(heading: string, proper: ReadonlySet<string>): string[] {
  const words = heading.split(/\s+/u)
  const startsPhrase = (i: number): boolean => i === 0 || /[:.?!]$|^[—–·-]$/u.test(words[i - 1] ?? '')
  return words.filter(
    (w, i) => !startsPhrase(i) && /^\p{Lu}[\p{Ll}'’]+[,;)]*$/u.test(w) && !proper.has(w.replace(/[,;)]+$/u, '')),
  )
}
