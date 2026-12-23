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
    result: '12 genes called, warfarin flagged, CPIC cited'
  - ask: 'Annotate the variants in sample.vcf against ClinVar'
    skill: 'vcf-annotator'
    result: 'report.md and checksums written'
  - ask: 'Is this new prescription safe with my current medicines?'
    skill: 'prescription-checker'
    result: '1 interaction to review, sources linked'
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
race:
  again: 'Race again'
  commits: 'commits: {count}'
---

<script setup lang="ts">
import { withBase } from 'vitepress'
import { VPButton, VPFeatures } from 'vitepress/theme-without-fonts'
import ContributorHerd from '../.vitepress/theme/components/ContributorHerd.vue'
import ContributorRace from '../.vitepress/theme/components/ContributorRace.vue'
import CopyPrompt from '../.vitepress/theme/components/CopyPrompt.vue'
import HelixPrompt from '../.vitepress/theme/components/HelixPrompt.vue'
import SourceBelt from '../.vitepress/theme/components/SourceBelt.vue'
import { benchDate, benchRows, n, passing } from '../.vitepress/data/home-facts.ts'
import { people, source } from '../.vitepress/data/people.ts'
import { data as projects } from '../.vitepress/data/related-projects.data.ts'

const count = (v: number | undefined): string => (v === undefined ? '?' : v.toLocaleString('en-GB'))
const stars = (repo: string): string => count(projects.numbers[repo]?.stars)
const forks = (repo: string): string => count(projects.numbers[repo]?.forks)
const why = [
  { title: "Local-first by default", details: "Your genome is analysed on your machine. Skills that transmit data to external services are clearly labelled and run only when you invoke them." },
  { title: "Reproducible", details: "Many skills export replay bundles with commands, environment metadata, and output checksums so runs can be rechecked without the original agent session." },
  { title: "Modular", details: "Each skill is a self-contained directory (SKILL.md + Python scripts) that plugs into the orchestrator — or runs standalone." },
  { title: "MIT Licensed", details: "Open-source, free, community-driven. Clone it, run it, build a skill, submit a PR." },
  { title: "Equity-aware", details: "Built-in support for underrepresented populations. HEIM diversity metrics baked into the roadmap." },
  { title: "Benchmark Validated", details: `Public scientific-correctness leaderboard: ${passing.pass}/${passing.total} tests passing (${passing.rate}%) as of ${benchDate}, across ${benchRows} of ${n.skills} skills, every failure tagged. The suite currently reports an overall FAIL: nutrigx-advisor regressed from 10/10 to 0/10. AD ground truth (34 genes, 3 evidence tiers), mock API server for offline CI, swappable fine-mapping (ABF vs SuSiE), benchmark scorer with precision/recall/F1.`, link: '/benchmarks/', linkText: 'View leaderboard' },
  { title: "Built on OpenClaw", details: "Powered by OpenClaw, the open agent platform that routes natural language to the right specialist skill. ClawBio is the bioinformatics catalogue any OpenClaw-compatible agent can call." },
  { title: "Claude Code Plugin", details: "Install with two commands: /plugin marketplace add ClawBio/ClawBio then /plugin install clawbio. All skills instantly available." },
]
const showcase = [
  { title: "PharmGx Reporter", details: "Pharmacogenomic report from 23andMe/AncestryDNA: 12 genes, 31 SNPs, 51 drugs, CPIC guidelines.", link: '/docs/skills/pharmgx-reporter', linkText: "Core" },
  { title: "NutriGx Advisor", details: "Personalised nutrition report from consumer genetic data: MTHFR, folate, vitamin D, caffeine, lactose, omega-3, and more.", link: '/docs/skills/nutrigx', linkText: "Core" },
  { title: "GWAS Lookup", details: "Federated variant lookup across 9 genomic databases: GWAS Catalog, Open Targets, PheWeb (UKB, FinnGen, BBJ), GTEx, eQTL Catalogue, and more.", link: '/docs/skills/gwas-lookup', linkText: "Core" },
  { title: "GWAS polygenic risk", details: "Calculate polygenic risk scores from DTC genetic data using curated PGS Catalog scores across 6 traits.", link: '/docs/skills/gwas-prs', linkText: "Core" },
  { title: "Equity Scorer", details: "Compute HEIM diversity and equity metrics from VCF or ancestry data: heterozygosity, FST, and population representation scores.", link: '/docs/skills/equity-scorer', linkText: "Core" },
  { title: `${n.moreSkills} more skills`, details: 'Search the full catalogue by name or theme.', link: '/docs/skills/', linkText: 'Browse skills' },
]
</script>

<HelixPrompt :examples="$frontmatter.examples" :agents="$frontmatter.agents" :labels="$frontmatter.prompt">

# The first _bioinformatics-native_ AI agent skill library

ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.

<template #actions>

[Read the docs](/docs/){.md-button .md-button--primary}
[Browse skills](/docs/skills/){.md-button}

<CopyPrompt />

</template>

</HelixPrompt>

**Skills draw on {{ $frontmatter.sources.length }} open evidence sources.** Pick one to see a skill that uses it.

<SourceBelt :sources="$frontmatter.sources" label="Evidence sources" />

## Build agentic bioinformatics with us {#events .cb-centre}

ClawBio is building a general-purpose agentic utility layer for bioinformatics. Follow the official calendar to join hackathons, workshops and meetups where the community builds, tests and extends the platform.

[Follow ClawBio on Luma](https://luma.com/clawbio){.md-button .md-button--primary}

<video width="1280" height="640" controls poster="https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png" preload="metadata">
<source src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4" type="video/mp4" />
<track kind="captions" srclang="en" label="English" :src="withBase('/captions/nutrigx-demo.vtt')" />
</video>

NutriGx Advisor — community-contributed skill running locally on raw genetic data

[Join the ClawBio community: follow the official calendar for hackathons, workshops, meetups and new events](https://luma.com/clawbio)

## Genomics skills, in your editor {#mcp .cb-editor}

Every ClawBio skill is a plain [Agent Skills](https://agentskills.io) folder: a `SKILL.md` contract, the script that executes it, demo data and tests. Claude Code installs the whole library as a plugin. Cursor, VS Code, Codex, Zed and any other editor that reads Agent Skills load the folders from `~/.agents/skills/`. The runnable skills execute on your machine and hand back the report, the structured result, and a `commands.sh` with SHA-256 checksums, so the analysis can be replayed without the agent that produced it.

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

- **{{ n.skills }} skills**, {{ n.cli }} with a deterministic CLI entry point
- **Demo data included**, your files only when you pass them
- **Local-first**. No server, no hosted endpoint, by design
- **New in [v0.7.0](/releases/v0.7.0/)**: the library installs as a Claude Code plugin or plain Agent Skills, and the headline skills write SHA-256 reproducibility bundles.

::: warning MCP server deprecated
The MCP server introduced in v0.6.0 is **deprecated as of v0.7.0 and will be removed in v0.8.0**. Existing `clawbio mcp` configurations keep working until then and print a notice on start. [Why, and how to migrate.](/docs/reference/mcp)
:::

[What is new in v0.7.0](/releases/v0.7.0/){.md-button .md-button--primary}
[Release notes](https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0){.md-button}
[MCP migration guide](/docs/reference/mcp){.md-button}

## Reproducing bioinformatics analyses is broken {.cb-split}

```text
# Without ClawBio
$ git clone repo && cd repo
# Wrong Python version...
# Reference data link is dead...
# Paths hardcoded to /home/jsmith/data/
# Email first author. Wait 3 weeks.
# Give up.
```

```text
# With ClawBio
$ python skills/multiqc-reporter/multiqc_reporter.py --demo --output /tmp/multiqc_demo

✓ Demo report regenerated.
✓ Replay command saved alongside outputs.
✓ Checksums available for verification.

# Or with natural language:
$ openclaw "Profile my pharmacogenes"
```

- Dependency hell & broken environments
- Dead links to reference data
- Hardcoded paths & missing configs
- AI hallucinates star alleles & outdated guidelines
- No audit trail, no checksums

Many skills write a `reproducibility/` bundle with replay commands, environment metadata, and output checksums. Exact files vary by skill, and some replays still require local tools or original inputs.

## Domain expertise, frozen into code {#why}

ChatGPT and Claude are smart generalists. ClawBio skills are domain experts' proven pipelines — executed correctly every time.

<VPFeatures :features="why" />

## {{ n.skills }} skills, {{ n.demo }} with runnable demo data {#skills}

Each skill includes demo data so you can try it immediately without your own files. {{ n.tests }} tests, {{ passing.pass }} / {{ passing.total }} publicly benchmarked passing.

<VPFeatures :features="showcase" />

\+ {{ n.moreSkills }} more skills in the [full skill directory](/docs/skills/) · [see which ones are publicly benchmarked](/benchmarks/)

<Badge type="info" text="bioinformatics" /> <Badge type="info" text="genomics" /> <Badge type="info" text="reproducibility" /> <Badge type="info" text="population-genetics" /> <Badge type="info" text="equity" /> <Badge type="info" text="ai-agents" /> <Badge type="info" text="local-first" /> <Badge type="info" text="openclaw" />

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

## Latest from the community {#updates}

- **fix(locuscompare): preserve single-cell eQTL study labels.** LocusCompare labelled single-cell expression QTL studies as generic eQTLs because the bundled catalogue index discarded the official study type; `study_type` now threads through fetching and caching so `sceQTL` is used consistently in the exposure title, both scatter axes and the manifest. Contributed by @camlloyd. _PR #1190 · merged · 17 December 2026_
- **Verify reproducibility bundles with shared replay tests for five archive fetchers.** ArrayExpress, BioStudies, ENA, GEO and PRIDE Fetch checked only the report and replayed with the development interpreter, hiding a dependency on PyYAML; a shared replay helper now restores just `commands.sh`, runs it from an unrelated directory with a dependency-free interpreter, and verifies every output and checksum against the original. Contributed by @camlloyd. _PR #1200 · merged · 13 December 2026_
- **Make BUSCO Assessor replay commands portable and verify the complete bundle.** The saved BUSCO command failed when run from another directory because the script path was relative to the caller, and the manifest omitted both replay files; `commands.sh` is now portable and `checksums.sha256` covers all eight demo files. Contributed by @camlloyd. _PR #1203 (closes #1201) · merged · 13 December 2026_
- **fix(variant-annotation): declare rest.ensembl.org as the host it fetches from.** The Variant Annotation demo calls the live Ensembl VEP API without declaring the host in SKILL.md, so a `--sandbox` allow-list couldn't be built for it; the skill now declares `rest.ensembl.org` and is covered by the repository's host-declaration test. Contributed by @camlloyd. _PR #1119 · merged · 12 December 2026_

::: details Six more updates

- **Make reproducibility bundles portable across ten skills.** A run of ten mechanical PRs moved Pathway Enricher, the scRNA Orchestrator, five archive fetchers, the GWAS Pipeline, Diff Visualizer, six GI skills, Proteomics Clock, Polars Bio, Illumina Bridge and Struct Predictor onto the shared `write_portable_commands_sh` writer, so each skill's `reproducibility/commands.sh` replays from any directory instead of only the repo root. Contributed by @camlloyd. _PRs #1172, #1204, #1206, #1208, #1210, #1212, #1214, #1216, #1218, #1220 · merged · 12 December 2026_
- **test(agent-evals): check pharmgx answers come from a skill run, not by hand.** A live agent eval for the AGENTS.md rule that a skill which can't run must not be worked out by hand: with the rule removed from AGENTS.md, agents reading a synthetic genome worked out star alleles and phenotypes themselves in 5 of 5 trials; with the rule present, 0 of 5 did. Contributed by @camlloyd. _PR #1199 · merged · 12 December 2026_
- **Include the Diff Visualizer version in Markdown reports.** Diff Visualizer's Markdown report left its version field blank even though `result.json` recorded it; the report now carries the same version string, backed by a regression test and an updated demo snapshot. Contributed by @camlloyd. _PR #1223 · merged · 12 December 2026_
- **fix(nutrigx): write complete reproducibility bundle after result.json.** NutriGx wrote its reproducibility bundle before `result.json`, so not every output was checksummed, and its `commands.sh` replayed only from the repo root; the bundle now follows `result.json`, checksums every output, and replays from any directory via the shared portable writer. Contributed by @Imad2702. _PR #1147 (closes #1146) · merged · 12 December 2026_
- **docs(equity-scorer): clarify cohort VCF requirements.** Equity Scorer's VCF input documentation suggested population labels could come from VCF metadata and omitted cohort, PCA and genotype-filtering requirements; SKILL.md now documents the actual `--pop-map` contract and adds a runnable plain-VCF example. Contributed by @camlloyd. _PR #1182 (closes #1180) · merged · 12 December 2026_
- **fix(affinity-proteomics): honor the requested FDR threshold.** Affinity Proteomics ignored a custom FDR cutoff and always applied alpha 0.05 for significance, misclassifying results at other thresholds; the requested `--fdr` value is now passed through to the Benjamini–Hochberg correction. Contributed by @camlloyd. _PR #1186 (closes #1183) · merged · 12 December 2026_

:::

[View all merged pull requests on GitHub](https://github.com/ClawBio/ClawBio/pulls?q=is%3Apr+is%3Amerged)

## Built in the open by a global community {#contributors}

More than {{ n.contributors }} contributors from labs around the world have shipped skills, fixes, and benchmarks into ClawBio. Every skill is a piece of someone's domain expertise, frozen into reproducible code that any agent can call.

<ContributorHerd :people="people" :labels="$frontmatter.herd" />

### The commit race

The top ten contributors. Crowns mark the people who run the project.

<ContributorRace :people="people.slice(0, 10)" :labels="$frontmatter.race" />

Commits on the main branch, as GitHub counts them ({{ source }}). Bots are left out.

[See all contributors](https://github.com/ClawBio/ClawBio/graphs/contributors){.md-button}
[Add your skill](/docs/contributing/){.md-button .md-button--primary}

### Contribute a skill {#community}

If you work with genomics, proteomics, metabolomics, imaging, or clinical data — wrap your pipeline as a skill.

[Join the Slack](/join/slack/){.md-button .md-button--primary}
[Read the contribution guide](/docs/contributing/){.md-button}

## Get started in 30 seconds

Install with pip, conda, as a Claude Code plugin, or as Agent Skills in any editor that reads them. Every skill includes demo data.

::: code-group

```text [pip]
# Option 1: pip (recommended)
pip install clawbio
clawbio run pharmgx --demo
```

```text [conda]
# Option 2: conda
conda install -c bioconda clawbio
```

```text [Claude Code]
# Option 3: Claude Code plugin
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio
```

```text [Agent Skills]
# Option 4: Agent Skills (Cursor, VS Code, Codex, Zed)
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/
```

:::

[Star on GitHub](https://github.com/ClawBio/ClawBio){.md-button .md-button--primary}
[Documentation](/docs/){.md-button}
