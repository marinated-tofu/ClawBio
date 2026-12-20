// The BioSkill Marketplace (marketplace.html): curated agent-skill repositories from across GitHub
// and ClawBio's own early skills, as gathered in March 2026, with the sorting and filtering the
// page offers. A snapshot by design: the page says "Data sourced from GitHub · March 2026".
import type { InjectionKey } from 'vue'

export type Readiness = 'ready' | 'partial' | 'not-ready'
/** A checklist mark: y done, p partly, n missing. */
export type Mark = 'y' | 'p' | 'n'

export interface Repo {
  org: string
  name: string
  url: string
  description: string
  /** Extra words the search box matches. */
  keywords: string
  skills: number
  /** Stars and forks for sorting (0 when unknown), and as shown. */
  stars: number
  starsText: string
  forks: number
  forksText: string
  readiness: Readiness
  tags: string[]
  checklist: [Mark, string][]
}

export interface NativeSkill {
  emoji: string
  name: string
  description: string
  status: string
  /** A green dot (runs today) or an amber one (SKILL.md only). */
  live: boolean
  python: boolean
  tests: number | null
  demo: boolean
}

export const READINESS_LABEL: Record<Readiness, string> = {
  ready: '✓ READY',
  partial: '~ PARTIAL',
  'not-ready': '— FRAMEWORK',
}
const READINESS_RANK: Record<Readiness, number> = { ready: 1, partial: 2, 'not-ready': 3 }
export const MARK_ICON: Record<Mark, string> = { y: '✓', p: '~', n: '—' }

export const repos: Repo[] = [
  {
    org: 'ClawBio',
    name: 'ClawBio',
    url: 'https://github.com/ClawBio/ClawBio',
    description:
      'Bioinformatics-native AI agent skill library. Local-first genomic analysis with reproducibility bundles; the live catalogue is skills/catalog.json.',
    keywords: 'clawbio genomics pharmacogenomics single-cell gwas prs equity nutrigenomics ancestry variant galaxy',
    skills: 28,
    stars: 342,
    starsText: '342',
    forks: 50,
    forksText: '50',
    readiness: 'ready',
    tags: ['PGx', 'GWAS', 'scRNA', 'equity', 'Galaxy'],
    checklist: [
      ['y', 'SKILL.md + YAML frontmatter'],
      ['y', 'metadata.openclaw section'],
      ['y', 'trigger_keywords routing'],
      ['y', 'Python CLI + api.py'],
      ['y', 'pytest suites (2,318 tests)'],
      ['y', 'Demo data & --demo flag'],
      ['y', 'result.json output'],
      ['y', 'Reproducibility bundle'],
    ],
  },
  {
    org: 'GPTomics',
    name: 'bioSkills',
    url: 'https://github.com/GPTomics/bioSkills',
    description:
      '425 bioinformatics SKILL.md files across 62 categories. RNA-seq, variant analysis, sequencing QC, pathways, single-cell, and epigenomics.',
    keywords: 'gptomics bioskills rnaseq single-cell variant sequencing epigenomics pathways differential expression',
    skills: 425,
    stars: 331,
    starsText: '331',
    forks: 52,
    forksText: '52',
    readiness: 'ready',
    tags: ['RNA-seq', 'scRNA', 'variants', 'epigenomics'],
    checklist: [
      ['y', 'SKILL.md with methodology'],
      ['y', 'Structured for AI agents'],
      ['y', 'Code patterns & best practices'],
      ['p', 'OpenClaw frontmatter (varies)'],
      ['n', 'No Python CLI scripts'],
      ['n', 'No test suites'],
    ],
  },
  {
    org: 'FreedomIntelligence',
    name: 'OpenClaw-Medical-Skills',
    url: 'https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills',
    description:
      'Largest open-source medical AI skills library. 869 skills covering clinical research, genomics, drug discovery, biomedical ontologies, and lab automation.',
    keywords: 'freedomintelligence medical clinical genomics drug discovery ontology hpo snomed alphafold crispr',
    skills: 869,
    stars: 1037,
    starsText: '1,037',
    forks: 123,
    forksText: '123',
    readiness: 'ready',
    tags: ['clinical', 'drug discovery', 'AlphaFold', 'CRISPR'],
    checklist: [
      ['y', 'SKILL.md format'],
      ['y', 'OpenClaw-compatible'],
      ['y', 'Categorized skill directory'],
      ['p', 'Quality varies (869 entries)'],
      ['n', 'Methodology-only (no scripts)'],
    ],
  },
  {
    org: 'wu-yc',
    name: 'LabClaw',
    url: 'https://github.com/wu-yc/LabClaw',
    description:
      'Skill operating layer for Stanford LabOS. 211 production-ready SKILL.md files for biomedical AI — biology, lab automation, drug discovery, and data science.',
    keywords: 'labclaw stanford labos drug discovery metabolic modeling phylogenetics cobra bioservices gget cellxgene',
    skills: 211,
    stars: 317,
    starsText: '317',
    forks: 54,
    forksText: '54',
    readiness: 'ready',
    tags: ['lab automation', 'COBRA', 'gget', 'CELLxGENE'],
    checklist: [
      ['y', 'SKILL.md structured format'],
      ['y', 'OpenClaw-compatible metadata'],
      ['y', 'Modular skill directory'],
      ['y', 'When/how/output guidance'],
      ['n', 'No CLI scripts (methodology-only)'],
    ],
  },
  {
    org: 'K-Dense-AI',
    name: 'claude-scientific-skills',
    url: 'https://github.com/K-Dense-AI/claude-scientific-skills',
    description:
      '250+ scientific database skills with access to UniProt, ChEMBL, Ensembl, AlphaFold DB, and 60+ Python packages including BioPython, Scanpy, and RDKit.',
    keywords:
      'kdense scientific uniprot chembl ensembl biopython alphafold pubmed bioinformatics proteomics cheminformatics rdkit scanpy',
    skills: 250,
    stars: 14_531,
    starsText: '14.5k',
    forks: 1585,
    forksText: '1,585',
    readiness: 'partial',
    tags: ['UniProt', 'ChEMBL', 'Ensembl', 'BioPython'],
    checklist: [
      ['y', 'SKILL.md files present'],
      ['p', 'Custom format (not full OpenClaw)'],
      ['y', 'Database API patterns'],
      ['y', 'MCP server integration'],
      ['n', 'Missing openclaw.metadata block'],
      ['n', 'No trigger_keywords'],
    ],
  },
  {
    org: 'the-omics-os',
    name: 'lobster-local',
    url: 'https://github.com/the-omics-os/lobster-local',
    description:
      'Self-evolving agentic framework for bioinformatics. Modular platform with pluggable execution. Download → QC → Cluster → Annotate in one conversation.',
    keywords: 'lobster omics multi-omics rnaseq proteomics genomics literature mining scanpy mudata',
    skills: 10,
    stars: 50,
    starsText: '50',
    forks: 4,
    forksText: '4',
    readiness: 'partial',
    tags: ['scRNA-seq', 'proteomics', 'MuData', 'literature'],
    checklist: [
      ['y', 'Claude Code integration'],
      ['y', 'Modular agent routing'],
      ['p', 'Custom skill format'],
      ['n', 'Not standard SKILL.md'],
      ['n', 'No OpenClaw metadata'],
    ],
  },
  {
    org: 'Runchuan-BU',
    name: 'BioClaw',
    url: 'https://github.com/Runchuan-BU/BioClaw',
    description:
      'AI-powered bioinformatics assistant from Stanford/Princeton. NanoClaw architecture with BLAST, BWA, PyMOL, FastQC. Accessible via WhatsApp.',
    keywords: 'bioclaw stanford princeton blast bwa pymol fastqc whatsapp nanoclaw sequence alignment',
    skills: 8,
    stars: 178,
    starsText: '178',
    forks: 21,
    forksText: '21',
    readiness: 'partial',
    tags: ['BLAST', 'BWA', 'PyMOL', 'FastQC'],
    checklist: [
      ['y', 'Built on OpenClaw ecosystem'],
      ['p', 'Container-based skills'],
      ['n', 'Not standard SKILL.md format'],
      ['n', 'No OpenClaw metadata block'],
      ['n', 'WhatsApp-only interface'],
    ],
  },
  {
    org: 'snap-stanford',
    name: 'Biomni',
    url: 'https://github.com/snap-stanford/Biomni',
    description:
      'General-purpose biomedical AI agent from Stanford SNAP. 105 software tools + 150 specialized bio tools + 59 databases. CRISPR, GWAS, rare disease diagnosis.',
    keywords: 'biomni stanford gwas crispr admet rare disease microbiome drug repurposing clinical snap',
    skills: 314,
    stars: 2826,
    starsText: '2,826',
    forks: 508,
    forksText: '508',
    readiness: 'not-ready',
    tags: ['CRISPR', 'GWAS', 'ADMET', 'rare disease'],
    checklist: [
      ['y', 'Comprehensive tool library'],
      ['y', 'Research-grade evaluation'],
      ['n', 'Custom Python framework'],
      ['n', 'No SKILL.md files'],
      ['n', 'No OpenClaw integration'],
      ['n', 'Needs full adaptation'],
    ],
  },
  {
    org: 'pritampanda15',
    name: 'bioclaw',
    url: 'https://github.com/pritampanda15/bioclaw',
    description:
      'Bioinformatics agent for NGS analysis and drug design. Pipeline-oriented approach for next-generation sequencing workflows.',
    keywords: 'bioclaw ngs drug design nextflow pipeline agent sequencing',
    skills: 5,
    stars: 0,
    starsText: '—',
    forks: 0,
    forksText: '—',
    readiness: 'not-ready',
    tags: ['NGS', 'drug design', 'pipelines'],
    checklist: [
      ['p', 'Bioinformatics domain'],
      ['n', 'No SKILL.md format'],
      ['n', 'No OpenClaw metadata'],
      ['n', 'Custom architecture'],
    ],
  },
]

export const nativeSkills: NativeSkill[] = [
  {
    emoji: '💊',
    name: 'pharmgx-reporter',
    description: 'Pharmacogenomics report — 12 genes, 31 SNPs, 51 drugs',
    status: 'MVP',
    live: true,
    python: true,
    tests: 24,
    demo: true,
  },
  {
    emoji: '🍅',
    name: 'nutrigx-advisor',
    description: 'Nutrigenomics advisor — diet & nutrition genetics',
    status: 'MVP',
    live: true,
    python: true,
    tests: 9,
    demo: true,
  },
  {
    emoji: '⚖',
    name: 'equity-scorer',
    description: 'HEIM genomic equity score — population representation',
    status: 'MVP',
    live: true,
    python: true,
    tests: 24,
    demo: true,
  },
  {
    emoji: '🧬',
    name: 'genome-compare',
    description: 'IBS genome comparison — vs George Church & ancestry',
    status: 'MVP',
    live: true,
    python: true,
    tests: 28,
    demo: true,
  },
  {
    emoji: '🎲',
    name: 'gwas-prs',
    description: 'Polygenic risk scores — PGS Catalog integration',
    status: 'MVP',
    live: true,
    python: true,
    tests: 25,
    demo: true,
  },
  {
    emoji: '🔍',
    name: 'gwas-lookup',
    description: 'Federated variant query — 9 genomic databases',
    status: 'MVP',
    live: true,
    python: true,
    tests: 15,
    demo: true,
  },
  {
    emoji: '📊',
    name: 'clinpgx',
    description: 'ClinPGx API — gene-drug pharmacogenomic lookup',
    status: 'MVP',
    live: true,
    python: true,
    tests: 32,
    demo: true,
  },
  {
    emoji: '🔬',
    name: 'scrna-orchestrator',
    description: 'Single-cell RNA-seq pipeline — Scanpy + doublet removal',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: true,
  },
  {
    emoji: '🌍',
    name: 'galaxy-bridge',
    description: 'Galaxy tool hub — search & run 8,000+ bioinformatics tools',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: true,
  },
  {
    emoji: '📄',
    name: 'profile-report',
    description: 'Unified personal genomic profile report',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: true,
  },
  {
    emoji: '🇬🇧',
    name: 'ukb-navigator',
    description: 'UK Biobank schema search — semantic field discovery',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: true,
  },
  {
    emoji: '📸',
    name: 'data-extractor',
    description: 'Scientific figure digitization — extract data from plots',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: false,
  },
  {
    emoji: '💬',
    name: 'bio-orchestrator',
    description: 'Auto-router — routes queries to the right skill',
    status: 'MVP',
    live: true,
    python: true,
    tests: null,
    demo: true,
  },
  {
    emoji: '🏭',
    name: 'claw-ancestry-pca',
    description: 'PCA ancestry estimation — population structure',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📈',
    name: 'claw-semantic-sim',
    description: 'Semantic similarity — disease neglect & research gaps',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📖',
    name: 'lit-synthesizer',
    description: 'Literature search — PubMed, bioRxiv, citation graphs',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🧰',
    name: 'vcf-annotator',
    description: 'VEP / ClinVar / gnomAD variant annotation',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🧮',
    name: 'struct-predictor',
    description: 'AlphaFold / Boltz protein structure prediction',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🔄',
    name: 'repro-enforcer',
    description: 'Reproducibility — Nextflow, Singularity, Conda export',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📄',
    name: 'seq-wrangler',
    description: 'Sequence QC — FASTQ, BAM, alignment, trimming',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🧪',
    name: 'claw-metagenomics',
    description: 'Metagenomics profiling & community analysis',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📷',
    name: 'drug-photo',
    description: 'Drug photo identification & pill matching',
    status: 'SKILL.md',
    live: false,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📝',
    name: 'labstep',
    description: 'Labstep ELN API — experiments, protocols, inventory',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '💡',
    name: 'labstep-sentiment',
    description: 'Research findings & experiment sentiment analysis',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🧪',
    name: 'nucleic-acid-analysis',
    description: 'Qubit, TapeStation, qPCR data extraction',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📁',
    name: 'read-from-sharepoint',
    description: 'Read lab data from OneDrive/SharePoint (read-only)',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '📋',
    name: 'experiment-summary',
    description: 'Generate experiment summary .docx from lab data',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
  {
    emoji: '🛠',
    name: 'lab-orchestrator',
    description: 'Lab workflow orchestration — routes to sub-skills',
    status: 'SKILL.md',
    live: true,
    python: false,
    tests: null,
    demo: false,
  },
]

// ---------- sorting ----------

export type SortValue = string | number
export interface Column<T> {
  label: string
  numeric: boolean
  align?: 'right' | 'center'
  value: (row: T) => SortValue
}

const tick = (yes: boolean): string => (yes ? MARK_ICON.y : MARK_ICON.n)

export const repoColumns: Column<Repo>[] = [
  { label: 'Repository', numeric: false, value: (r) => `${r.org}${r.name}` },
  { label: 'Description', numeric: false, value: (r) => r.description },
  { label: 'Skills', numeric: true, align: 'right', value: (r) => r.skills },
  { label: 'Stars', numeric: true, align: 'right', value: (r) => r.stars },
  { label: 'Forks', numeric: true, align: 'right', value: (r) => r.forks },
  { label: 'OpenClaw Ready', numeric: true, value: (r) => READINESS_RANK[r.readiness] },
  { label: 'Domains', numeric: false, value: (r) => r.tags.join('') },
]

export const skillColumns: Column<NativeSkill>[] = [
  { label: 'Skill', numeric: false, value: (s) => `${s.emoji}${s.name}` },
  { label: 'Description', numeric: false, value: (s) => s.description },
  { label: 'Status', numeric: false, value: (s) => s.status },
  { label: 'Python', numeric: false, align: 'center', value: (s) => tick(s.python) },
  { label: 'Tests', numeric: true, align: 'center', value: (s) => s.tests ?? 0 },
  { label: 'Demo', numeric: false, align: 'center', value: (s) => tick(s.demo) },
]

export interface Sort {
  column: number
  ascending: boolean
}

/** The next sort after a click on `column`: ascending first, then flipping on each click. */
export const nextSort = (current: Sort | null, column: number): Sort => ({
  column,
  ascending: current?.column === column ? !current.ascending : true,
})

/** Rows in the order of `sort` (a stable sort; numbers by value, text case-insensitively). */
export function sortRows<T>(rows: readonly T[], columns: readonly Column<T>[], sort: Sort | null): T[] {
  const column = sort === null ? undefined : columns[sort.column]
  if (sort === null || column === undefined) {
    return [...rows]
  }
  const { value, numeric } = column
  const direction = sort.ascending ? 1 : -1
  return rows.toSorted((a, b) => {
    const va = value(a)
    const vb = value(b)
    const order = numeric ? Number(va) - Number(vb) : String(va).toLowerCase().localeCompare(String(vb).toLowerCase())
    return direction * order
  })
}

// ---------- search and filter ----------

export type Filter = 'all' | Readiness

/** Whether a repository shows for a search text and a readiness filter. */
export function repoMatches(repo: Repo, query: string, filter: Filter): boolean {
  if (filter !== 'all' && repo.readiness !== filter) {
    return false
  }
  const q = query.toLowerCase()
  if (q === '') {
    return true
  }
  const text = [
    repo.keywords,
    repo.org,
    repo.name,
    repo.description,
    String(repo.skills),
    `★ ${repo.starsText}`,
    `☍ ${repo.forksText}`,
    READINESS_LABEL[repo.readiness],
    ...repo.tags,
  ]
  return text.join(' ').toLowerCase().includes(q)
}

/** "9 repos", "1 repo". */
export const repoCount = (n: number): string => `${String(n)} repo${n === 1 ? '' : 's'}`

/** The repository table's state, which MarketplacePage provides to each RepoRows. */
export interface RepoTable {
  /** Whether the repository's row is shown under the search and filter. */
  shown: (name: string) => boolean
  /** Whether the repository's readiness checklist is open. */
  isOpen: (name: string) => boolean
  toggle: (name: string) => void
}
export const REPO_TABLE: InjectionKey<RepoTable> = Symbol('repo table')
