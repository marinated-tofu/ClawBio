---
title: '🦖 ClawBio — Bioinformatics AI Agent Skills'
description: 'ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.'
pageClass: cb-wide
head:
  - - meta
    - property: 'og:type'
      content: 'website'
  - - meta
    - property: 'og:site_name'
      content: 'ClawBio'
  - - meta
    - property: 'og:title'
      content: '🦖 ClawBio — Bioinformatics AI Agent Skills'
  - - meta
    - property: 'og:description'
      content: 'ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.'
  - - meta
    - property: 'og:image'
      content: 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png'
  - - meta
    - property: 'og:url'
      content: 'https://clawbio.ai'
  - - meta
    - name: 'twitter:card'
      content: 'summary_large_image'
  - - meta
    - name: 'twitter:site'
      content: '@manuelcorpas'
  - - meta
    - name: 'twitter:title'
      content: '🦖 ClawBio — Bioinformatics AI Agent Skills'
  - - meta
    - name: 'twitter:description'
      content: 'ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.'
  - - meta
    - name: 'twitter:image'
      content: 'https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png'
sections: true
agents: ['Claude Code', 'Codex', 'Cursor', 'VS Code', 'Zed']
prompt:
  next: 'Show the next example'
  where: 'in {agent}'
  ran: 'Ran'
examples:
  - ask: 'Check whether warfarin is safe with my genotype file'
    skill: 'pharmgx-reporter'
    result: 'pharmacogenomic report, CPIC guidelines cited'
  - ask: 'Annotate the variants in sample.vcf against ClinVar'
    skill: 'vcf-annotator'
    result: 'report.md and checksums written'
  - ask: 'What microbes and resistance genes are in this sample?'
    skill: 'claw-metagenomics'
    result: 'taxonomy, resistome and diversity report'
  - ask: 'Find recruiting trials for EGFR exon 19 lung cancer'
    skill: 'clinical-trial-finder'
    result: 'de-duplicated trial list and a CSV'
  - ask: 'What does my DNA say about my diet?'
    skill: 'nutrigx'
    result: 'nutrition report with a radar chart'
  - ask: 'Cluster and label the cells in this sample'
    skill: 'scrna-orchestrator'
    result: 'clusters, markers and figures'
sources:
  - { name: 'CPIC', text: 'Dosing by genotype', art: pill, link: '/docs/skills/pharmgx-reporter' }
  - { name: 'ClinVar', text: 'What a variant means', art: dna, link: '/docs/skills/vcf-annotator' }
  - { name: 'gnomAD', text: 'How common a variant is', art: crowd, link: '/docs/skills/vcf-annotator' }
  - { name: 'PubMed', text: 'Published research', art: paper, link: '/docs/skills/pubmed-summariser' }
  - {
      name: 'GWAS Catalog',
      text: 'Variants linked to traits',
      art: peaks,
      link: '/docs/skills/gwas-catalog-region-fetch',
    }
  - { name: 'UniProt', text: 'What a protein does', art: fold, link: '/docs/skills/omics-target-evidence-mapper' }
  - { name: 'PGS Catalog', text: 'Published risk scores', art: peaks, link: '/docs/skills/gwas-prs' }
  - {
      name: 'ClinicalTrials.gov',
      text: 'Trials that are open now',
      art: flask,
      link: '/docs/skills/clinical-trial-finder',
    }
  - { name: 'GEO', text: 'Gene expression datasets', art: grid, link: '/docs/skills/geo-fetch' }
  - { name: '1000 Genomes', text: 'DNA from 26 populations', art: crowd, link: '/docs/skills/ld-1000g-region-compute' }
  - { name: 'ClinPGx', text: 'Genes and medicines, once PharmGKB', art: pill, link: '/docs/skills/clinpgx' }
  - { name: 'Ensembl', text: 'The annotated genome', art: dna, link: '/docs/skills/variant-annotation' }
  - { name: 'Open Targets', text: 'Genes worth a drug', art: flask, link: '/docs/skills/omics-target-evidence-mapper' }
  - { name: 'GTEx', text: 'Gene activity by tissue', art: grid, link: '/docs/skills/gwas-lookup' }
  - { name: 'bioRxiv', text: 'Preprints', art: paper, link: '/docs/skills/lit-synthesizer' }
  - { name: 'FinnGen', text: 'Health and DNA in Finland', art: crowd, link: '/docs/skills/gwas-lookup' }
  - { name: 'PRIDE', text: 'Proteomics datasets', art: fold, link: '/docs/skills/pride-fetch' }
  - {
      name: 'eQTL Catalogue',
      text: 'Variants that switch genes',
      art: peaks,
      link: '/docs/skills/eqtl-catalogue-region-fetch',
    }
  - { name: 'ENA', text: 'Raw sequencing reads', art: dna, link: '/docs/skills/ena-fetch' }
  - { name: 'ArrayExpress', text: 'Functional genomics studies', art: grid, link: '/docs/skills/arrayexpress-fetch' }
herd:
  hint: 'Every rex is a contributor. Choose one to say hello, or tap the ground to feed them.'
  rex: '{name}, commits: {count}'
  profile: 'GitHub profile'
  eaten: 'Eaten by'
  meet: 'Meet a rex'
  feed: 'Drop a DNA snack'
install:
  ways:
    - { name: 'pip', command: 'pip install clawbio' }
    - { name: 'conda', command: 'conda install -c bioconda clawbio' }
    - { name: 'AI agent' }
  labels: { ways: 'Ways to install', copy: 'Copy', copied: 'Copied' }
broken:
  # Samuel and Mietchen, GigaScience 2024, giad113 (abstract): 22,578 Python notebooks; 15,817 with their
  # dependencies declared; 10,388 with them installed; 1,203 run without errors; 879 with identical results.
  # In every 100: 70.1, 46.0, 5.3, 3.9.
  left: [100, 70, 46, 5, 4]
  steps:
    - {
        figure: '100',
        text: 'notebooks here stand for the 22,578 that the study collected from published medical research.',
      }
    - {
        figure: '70',
        text: 'list the software they need. The other 30 do not, so nobody could set them up automatically.',
      }
    - { figure: '46', text: 'could be set up. For 24 more, the software no longer installed.' }
    - { figure: '5', text: 'ran to the end. The other 41 stopped with an error.' }
    - { figure: '4', text: 'gave the same result as the original.' }
  labels: { going: 'Still going', lost: 'Failed at this step' }
same:
  labels:
    {
      medicine: 'Medicine',
      first: 'First run',
      second: 'Second run',
      match: 'Match',
      same: 'Same',
      differs: 'Different',
    }
  answers: { avoid: 'Avoid', caution: 'Take care', standard: 'Usual dose', indeterminate: 'Not enough data' }
rule:
  steps:
    - figure: 'Clopidogrel needs a gene to work'
      text: 'It is a blood thinner given after a heart attack or stroke. The body switches it on with an enzyme made by the gene CYP2C19. People with two copies of a variant called *2 cannot switch it on well, so guidelines say to avoid it if possible.'
    - figure: 'PharmGx Reporter checks that gene'
      text: 'This ClawBio skill reads CYP2C19 from a DNA test file, such as one from 23andMe. The guideline is in its code, where anyone can read it and test it.'
    - figure: 'Every agent gives the same answer'
      text: 'Claude Code, Codex and Cursor run the skill instead of answering from memory. The same DNA gets the same advice: avoid clopidogrel.'
  medicine: 'Clopidogrel'
  people:
    - { gene: 'CYP2C19 works', result: 'Switched on', works: true }
    - { gene: 'Two copies of *2', result: 'May not work', works: false }
  file: 'pharmgx_reporter.py'
  code: ['"Poor Metabolizer": ["*2/*2", …]', '"Clopidogrel": {', '  "poor_metabolizer": "avoid"', '}']
  agents: ['Claude Code', 'Codex', 'Cursor']
  answer: 'Avoid'
skyline: { demo: 'Has demo data', none: 'No demo data yet' }
race:
  again: 'Race again'
  commits: 'commits: {count}'
---

<script setup lang="ts">
import { defineAsyncComponent, hydrateOnVisible } from 'vue'
import { withBase } from 'vitepress'
import { VPButton } from 'vitepress/theme-without-fonts'
import InstallBar from '../.vitepress/theme/components/InstallBar.vue'
import HelixHero from '../.vitepress/theme/components/HelixHero.vue'
import type { Card } from '../.vitepress/theme/components/PixelCards.vue'
import ScrollScene from '../.vitepress/theme/components/ScrollScene.vue'
import { benchDate, benchRows, n, passing } from '../.vitepress/data/home-facts.ts'
import { people, source } from '../.vitepress/data/people.ts'
import { data as projects } from '../.vitepress/data/related-projects.data.ts'
import replay from '../.vitepress/data/replay.json'
import { data as towers } from '../.vitepress/data/skill-themes.data.ts'

// Below the first screen: their code loads when they come near the window. Their HTML is there from the start.
const hydrate = hydrateOnVisible({ rootMargin: '600px' })
const ContributorHerd = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/ContributorHerd.vue') })
const ContributorRace = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/ContributorRace.vue') })
const SameAnswer = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/SameAnswer.vue') })
const SkillSkyline = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/SkillSkyline.vue') })
const PixelCards = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/PixelCards.vue') })
const NotebookField = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/NotebookField.vue') })
const DrugRule = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/DrugRule.vue') })
const SourceBelt = defineAsyncComponent({ hydrate, loader: () => import('../.vitepress/theme/components/SourceBelt.vue') })

const count = (v: number | undefined): string => (v === undefined ? '?' : v.toLocaleString('en-GB'))
const stars = (repo: string): string => count(projects.numbers[repo]?.stars)
const forks = (repo: string): string => count(projects.numbers[repo]?.forks)
const open = [
  { title: 'Runs on your machine', text: 'Your genome is analysed locally. Skills that send data to an outside service are labelled, and run only when you call them.', art: 'lock', size: 'big' },
  { title: 'Free to use and change', text: '', word: 'MIT' },
  { title: 'One folder per skill', text: 'Use one, or all of them.', art: 'folder' },
  { title: `${passing.pass} of ${passing.total} public tests pass`, text: `${benchDate}, ${benchRows} of ${n.skills} skills. The suite reports an overall FAIL: nutrigx-advisor fell from 10/10 to 0/10.`, tests: passing, size: 'wide', links: [{ text: 'View leaderboard', href: '/benchmarks/' }] },
  { title: 'Built on OpenClaw', text: 'Any OpenClaw-compatible agent can call it.', art: 'claw' },
  { title: 'Equity-aware', text: 'Built-in support for underrepresented populations.', art: 'crowd' },
  { title: 'A Claude Code plugin', text: 'Two commands install every skill.', code: ['/plugin marketplace add ClawBio/ClawBio', '/plugin install clawbio'], size: 'wide' },
] satisfies Card[]
const showcase = [
  { title: 'PharmGx Reporter', text: 'How your genes may affect common medicines.', art: 'pill', link: '/docs/skills/pharmgx-reporter' },
  { title: 'NutriGx Advisor', text: 'Personalised nutrition from consumer genetic data.', art: 'flask', link: '/docs/skills/nutrigx' },
  { title: 'GWAS Lookup', text: 'One variant, looked up in 9 genomic databases.', art: 'peaks', link: '/docs/skills/gwas-lookup' },
  { title: 'GWAS polygenic risk', text: 'Polygenic risk scores for 6 traits.', art: 'dna', link: '/docs/skills/gwas-prs' },
  { title: 'Equity Scorer', text: 'How diverse a dataset is, from a VCF or ancestry data.', art: 'crowd', link: '/docs/skills/equity-scorer' },
  { title: `${n.moreSkills} more skills`, text: 'Search the full catalogue by name or theme.', art: 'grid', link: '/docs/skills/' },
] satisfies Card[]
const library = `${n.skills} skills in ${towers.length} themes: ${towers.map((t) => `${t.name} ${t.skills}`).join(', ')}.`
</script>

<HelixHero>

# The first _bioinformatics-native_ AI agent skill library

ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.

<InstallBar :ways="$frontmatter.install.ways" :labels="$frontmatter.install.labels" />

[Read the docs](/docs/){.md-button .md-button--primary}
[Browse skills](/docs/skills/){.md-button}

</HelixHero>

**Skills draw on {{ $frontmatter.sources.length }} open evidence sources.** Pick one to see a skill that uses it.

<SourceBelt :sources="$frontmatter.sources" label="Evidence sources" />

## {{ n.skills }} skills, {{ n.demo }} with runnable demo data {#skills}

Each one teaches your AI agent a biology job, such as checking how your genes affect a medicine.

<SkillSkyline :towers="towers" :examples="$frontmatter.examples" :agents="$frontmatter.agents" :labels="{ ...$frontmatter.skyline, ...$frontmatter.prompt, summary: library }" />

<PixelCards :cards="showcase" layout="row" />

## Reproducing bioinformatics analyses is broken {#broken}

When scientists publish a discovery, they often share the code behind it in a file called a notebook. Anyone should be able to run it and get the same result. One study tried.

<ScrollScene :steps="$frontmatter.broken.steps" v-slot="{ step }">
<NotebookField :left="$frontmatter.broken.left" :step="step" :labels="$frontmatter.broken.labels" />
</ScrollScene>

Source: [Samuel and Mietchen, GigaScience, 2024](https://doi.org/10.1093/gigascience/giad113). Numbers are rounded to every 100 notebooks.

## With ClawBio, the same DNA gets the same answer {#replay .cb-proof}

[PharmGx Reporter](/docs/skills/pharmgx-reporter) is a skill that checks how your genes affect medicines. We ran it twice on one person's public DNA file. If the two reports disagreed, you could not trust either.

<SameAnswer :medicines="replay.medicines" :labels="$frontmatter.same.labels" :answers="$frontmatter.same.answers" :total="`${replay.same} of ${replay.total} medicines got the same answer`" />

Each report is saved with the exact commands and a fingerprint of every file, so anyone can run it again and check. Run on 23 Dec 2026; only the time printed on the report changed. Some other skills need extra tools or your original files to repeat a run. ClawBio is a research tool, not medical advice.

## Written by researchers. _Run by any AI agent._ {#why}

Skill authors include researchers at Imperial College London, the UK Dementia Research Institute and EMBL-EBI. Here is what one skill knows.

<ScrollScene :steps="$frontmatter.rule.steps" v-slot="{ step }">
<DrugRule :rule="$frontmatter.rule" :step="step" />
</ScrollScene>

Source: [CPIC guideline for CYP2C19 and clopidogrel, 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9287492/).

## Open, local and tested {#open}

<PixelCards :cards="open" layout="mosaic" />

## Genomics skills, in your editor {#mcp .cb-editor}

Every skill is a plain [Agent Skills](https://agentskills.io) folder. Install the library once, then ask your agent in your own words.

::: code-group

```text [Any AI agent]
<!--@include: @/.vitepress/parts/install-prompt.md{4,11}-->
```

```text [Terminal (Mac, Linux)]
git clone --depth 1 https://github.com/ClawBio/ClawBio.git
cd ClawBio
curl -LsSf https://astral.sh/uv/install.sh | sh
~/.local/bin/uv run python clawbio.py run pharmgx --demo
```

```text [Claude Code]
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio
```

```text [Agent Skills]
# Cursor, VS Code, Codex, Zed: Agent Skills
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/
```

```text [Python]
# Python, any language
pip install clawbio
clawbio run pharmgx --demo
```

:::

Other editors: copy or symlink the skill folders you need into `~/.agents/skills/`.

<!--@include: ../.vitepress/parts/pharmgx-files.md-->

- **{{ n.cli }} of {{ n.skills }} skills** also run from the command line
- **Demo data included**, your files only when you pass them
- **Local-first**. No server, no hosted endpoint
- **New in [v0.7.0](/releases/v0.7.0/)**: installs as a Claude Code plugin

[What is new in v0.7.0](/releases/v0.7.0/){.md-button .md-button--primary}
[Release notes](https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0){.md-button}

## Built in the open by a global community {#contributors}

More than {{ n.contributors }} contributors from labs around the world. Every rex is one of them.

<ContributorHerd :people="people" :labels="$frontmatter.herd" />

### The commit race

The top ten contributors. Crowns mark the people who run the project.

<ContributorRace :people="people.slice(0, 10)" :labels="$frontmatter.race" />

Commits on the main branch, as GitHub counts them ({{ source }}). Bots are left out.

[Add your skill](/docs/contributing/){.md-button .md-button--primary}
[Join the Slack](/join/slack/){.md-button}
[See all contributors](https://github.com/ClawBio/ClawBio/graphs/contributors){.md-button}

## Latest from the community {#updates .cb-beside}

Merged in December 2026.

[View all merged pull requests on GitHub](https://github.com/ClawBio/ClawBio/pulls?q=is%3Apr+is%3Amerged)

- [LocusCompare keeps single-cell eQTL study labels](https://github.com/ClawBio/ClawBio/pull/1190)

  @camlloyd, 17 Dec 2026

- [Five archive fetchers get replay tests](https://github.com/ClawBio/ClawBio/pull/1200)

  @camlloyd, 13 Dec 2026

- [BUSCO Assessor replays from any folder](https://github.com/ClawBio/ClawBio/pull/1203)

  @camlloyd, 13 Dec 2026

- [NutriGx checksums every output](https://github.com/ClawBio/ClawBio/pull/1147)

  @Imad2702, 12 Dec 2026

- [Affinity Proteomics uses the FDR threshold you ask for](https://github.com/ClawBio/ClawBio/pull/1186)

  @camlloyd, 12 Dec 2026

## 2,100+ skills across 9 repositories {#marketplace .cb-beside}

Open-source biology skill repos from Stanford, Imperial, and the community.

[See the related projects](/docs/community/related-projects)

| Repository                                                                                | OpenClaw |                                                      Stars |                                                      Forks |         Skills |
| ----------------------------------------------------------------------------------------- | -------- | ---------------------------------------------------------: | ---------------------------------------------------------: | -------------: |
| [ClawBio](https://github.com/ClawBio/ClawBio)                                             | Yes      |                                              {{ n.stars }} |                                              {{ n.forks }} | {{ n.skills }} |
| [OpenClaw-Medical-Skills](https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills) | Yes      | {{ stars('FreedomIntelligence/OpenClaw-Medical-Skills') }} | {{ forks('FreedomIntelligence/OpenClaw-Medical-Skills') }} |            869 |
| [bioSkills](https://github.com/GPTomics/bioSkills)                                        | Yes      |                          {{ stars('GPTomics/bioSkills') }} |                          {{ forks('GPTomics/bioSkills') }} |            425 |
| [Biomni](https://github.com/snap-stanford/Biomni)                                         | No       |                        {{ stars('snap-stanford/Biomni') }} |                        {{ forks('snap-stanford/Biomni') }} |            314 |
| [claude-scientific-skills](https://github.com/K-Dense-AI/claude-scientific-skills)        | Partly   |         {{ stars('K-Dense-AI/claude-scientific-skills') }} |         {{ forks('K-Dense-AI/claude-scientific-skills') }} |            250 |
| [LabClaw](https://github.com/wu-yc/LabClaw)                                               | Yes      |                               {{ stars('wu-yc/LabClaw') }} |                               {{ forks('wu-yc/LabClaw') }} |            211 |

## Build agentic bioinformatics with us {#events .cb-centre}

Join a hackathon, workshop or meetup.

[Follow ClawBio on Luma](https://luma.com/clawbio){.md-button .md-button--primary}

<video width="1280" height="640" controls poster="https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png" preload="metadata">
<source src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4" type="video/mp4" />
<track kind="captions" srclang="en" label="English" :src="withBase('/captions/nutrigx-demo.vtt')" />
</video>

NutriGx Advisor, a community-contributed skill, running locally on raw genetic data

## Get started in 30 seconds {#start .cb-call}

Install it, then run `clawbio run pharmgx --demo` to see your first report.

<InstallBar :ways="$frontmatter.install.ways.filter((w) => w.name !== 'conda')" :labels="$frontmatter.install.labels" />

[Read the docs](/docs/){.md-button .md-button--primary}
[Star on GitHub](https://github.com/ClawBio/ClawBio){.md-button}
