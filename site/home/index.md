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
---

<script setup lang="ts">
import { withBase } from 'vitepress'
import { VPButton, VPFeatures } from 'vitepress/theme'
import { data as people } from '../.vitepress/data/contributors.data.ts'
import { benchDate, benchRows, n, passing } from '../.vitepress/data/home-facts.ts'

// The contributors as VitePress feature cards (as on /docs/community/contributors).
const members = people.contributors.map((c) => ({
  icon: { src: `${c.avatar_url}?s=96`, alt: '', width: 48, height: 48 },
  title: c.login,
  link: c.html_url,
}))
const why = [
  { icon: "🏠", title: "Local-first by default", details: "Your genome is analysed on your machine. Skills that transmit data to external services are clearly labelled and run only when you invoke them." },
  { icon: "🔁", title: "Reproducible", details: "Many skills export replay bundles with commands, environment metadata, and output checksums so runs can be rechecked without the original agent session." },
  { icon: "🧩", title: "Modular", details: "Each skill is a self-contained directory (SKILL.md + Python scripts) that plugs into the orchestrator — or runs standalone." },
  { icon: "⚖️", title: "MIT Licensed", details: "Open-source, free, community-driven. Clone it, run it, build a skill, submit a PR." },
  { icon: "🌍", title: "Equity-aware", details: "Built-in support for underrepresented populations. HEIM diversity metrics baked into the roadmap." },
  { icon: "🎯", title: "Benchmark Validated", details: `Public scientific-correctness leaderboard: ${passing.pass}/${passing.total} tests passing (${passing.rate}%) as of ${benchDate}, across ${benchRows} of ${n.skills} skills, every failure tagged. The suite currently reports an overall FAIL: nutrigx-advisor regressed from 10/10 to 0/10. AD ground truth (34 genes, 3 evidence tiers), mock API server for offline CI, swappable fine-mapping (ABF vs SuSiE), benchmark scorer with precision/recall/F1.`, link: '/benchmarks/', linkText: 'View leaderboard' },
  { icon: "🦞", title: "Built on OpenClaw", details: "Powered by OpenClaw, the open agent platform that routes natural language to the right specialist skill. ClawBio is the bioinformatics catalogue any OpenClaw-compatible agent can call." },
  { icon: "🔌", title: "Claude Code Plugin", details: "Install with two commands: /plugin marketplace add ClawBio/ClawBio then /plugin install clawbio. All skills instantly available." },
]
const showcase = [
  { icon: "💊", title: "PharmGx Reporter", details: "Pharmacogenomic report from 23andMe/AncestryDNA: 12 genes, 31 SNPs, 51 drugs, CPIC guidelines.", link: '/docs/skills/pharmgx-reporter', linkText: "MVP" },
  { icon: "🥦", title: "NutriGx Advisor", details: "Personalised nutrition report from consumer genetic data: MTHFR, folate, vitamin D, caffeine, lactose, omega-3, and more.", link: '/docs/skills/nutrigx', linkText: "MVP" },
  { icon: "🔍", title: "GWAS Lookup", details: "Federated variant lookup across 9 genomic databases: GWAS Catalog, Open Targets, PheWeb (UKB, FinnGen, BBJ), GTEx, eQTL Catalogue, and more.", link: '/docs/skills/gwas-lookup', linkText: "MVP" },
  { icon: "📊", title: "GWAS polygenic risk", details: "Calculate polygenic risk scores from DTC genetic data using curated PGS Catalog scores across 6 traits.", link: '/docs/skills/gwas-prs', linkText: "MVP" },
  { icon: "⚖️", title: "Equity Scorer", details: "Compute HEIM diversity and equity metrics from VCF or ancestry data: heterozygosity, FST, and population representation scores.", link: '/docs/skills/equity-scorer', linkText: "MVP" },
]
</script>

[📅 Join the ClawBio community: follow the official calendar for hackathons, workshops, meetups and new events →](https://luma.com/clawbio)

<Badge type="tip" :text="`📊 Publicly benchmarked · ${n.stars} stars · ${n.skills} skills · ${n.contributors} contributors · ${n.tests} tests`" />

# The first _bioinformatics-native_ AI agent skill library

ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.

[Browse skills →](/docs/skills/){.md-button .md-button--primary}

```text
pip install clawbio
```

🚀 New in [v0.7.0](/releases/v0.7.0/): the library installs as a [Claude Code plugin or plain Agent Skills](#mcp), and the headline skills write SHA-256 reproducibility bundles.

[Follow Event Calendar](https://luma.com/clawbio){.md-button}
[View on GitHub](https://github.com/ClawBio/ClawBio){.md-button}
[Submit a Skill](/docs/contributing/){.md-button}

<VPButton tag="a" theme="alt" :text="`Leaderboard · ${passing.pass}/${passing.total}`" href="/benchmarks/" />

<Badge type="info" text="bioinformatics" /> <Badge type="info" text="genomics" /> <Badge type="info" text="reproducibility" /> <Badge type="info" text="population-genetics" /> <Badge type="info" text="equity" /> <Badge type="info" text="ai-agents" /> <Badge type="info" text="local-first" /> <Badge type="info" text="openclaw" />

<Badge type="tip" text="ClawBio Community" />

## Build agentic bioinformatics with us {#events}

ClawBio is building a general-purpose agentic utility layer for bioinformatics. Follow the official calendar to join hackathons, workshops and meetups where the community builds, tests and extends the platform.

[Follow ClawBio on Luma](https://luma.com/clawbio){.md-button .md-button--primary}

<video width="1280" height="640" controls poster="https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png" preload="metadata">
<source src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4" type="video/mp4" />
<track kind="captions" srclang="en" label="English" :src="withBase('/captions/nutrigx-demo.vtt')" />
</video>

NutriGx Advisor — community-contributed skill running locally on raw genetic data

<Badge type="tip" text="v0.7.0 · Agent Skills" />

## Genomics skills, in your editor {#mcp}

Every ClawBio skill is a plain [Agent Skills](https://agentskills.io) folder: a `SKILL.md` contract, the script that executes it, demo data and tests. Claude Code installs the whole library as a plugin. Cursor, VS Code, Codex, Zed and any other editor that reads Agent Skills load the folders from `~/.agents/skills/`. The runnable skills execute on your machine and hand back the report, the structured result, and a `commands.sh` with SHA-256 checksums, so the analysis can be replayed without the agent that produced it.

```text
> /plugin marketplace add ClawBio/ClawBio
```

Then `/plugin install clawbio`. Other editors: copy or symlink the skill folders you need into `~/.agents/skills/`.

- ✅ **{{ n.skills }} skills**, {{ n.cli }} with a deterministic CLI entry point
- 🔒 **Demo data included**, your files only when you pass them
- 🏠 **Local-first**. No server, no hosted endpoint, by design

```text
# Claude Code
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio

# Cursor, VS Code, Codex, Zed: Agent Skills
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/

# Python, any language
pip install clawbio
clawbio run pharmgx --demo
```

The MCP server introduced in v0.6.0 is **deprecated as of v0.7.0 and will be removed in v0.8.0**. Existing `clawbio mcp` configurations keep working until then and print a notice on start. [Why, and how to migrate.](/docs/reference/mcp)

[What is new in v0.7.0](/releases/v0.7.0/){.md-button .md-button--primary}
[Release notes](https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0){.md-button}
[MCP migration guide](/docs/reference/mcp){.md-button}

<Badge type="tip" text="The Problem" />

## Reproducing bioinformatics analyses is broken

```text
# Without ClawBio
$ git clone repo && cd repo
# Wrong Python version...
# Reference data link is dead...
# Paths hardcoded to /home/jsmith/data/
# Email first author. Wait 3 weeks.
# Give up.
```

- ✗ Dependency hell & broken environments
- ✗ Dead links to reference data
- ✗ Hardcoded paths & missing configs
- ✗ AI hallucinates star alleles & outdated guidelines
- ✗ No audit trail, no checksums

```text
# With ClawBio
$ python skills/multiqc-reporter/multiqc_reporter.py --demo --output /tmp/multiqc_demo

✓ Demo report regenerated.
✓ Replay command saved alongside outputs.
✓ Checksums available for verification.

# Or with natural language:
$ openclaw "Profile my pharmacogenes"
```

Many skills write a `reproducibility/` bundle with replay commands, environment metadata, and output checksums. Exact files vary by skill, and some replays still require local tools or original inputs.

<Badge type="tip" text="Why ClawBio" />

## Domain expertise, frozen into code {#why}

ChatGPT and Claude are smart generalists. ClawBio skills are domain experts' proven pipelines — executed correctly every time.

<VPFeatures :features="why" />

<Badge type="tip" text="Skills Library" />

## {{ n.skills }} skills · {{ n.demo }} with runnable demo data · {{ n.tests }} tests · {{ passing.pass }} / {{ passing.total }} publicly benchmarked passing {#skills}

Each skill includes demo data so you can try it immediately without your own files.

<VPFeatures :features="showcase" />

\+ {{ n.moreSkills }} more skills in the [full skill directory](/docs/skills/) · [see which ones are publicly benchmarked →](/benchmarks/)

<Badge type="tip" text="Community" />

## Contribute a skill {#community}

If you work with genomics, proteomics, metabolomics, imaging, or clinical data — wrap your pipeline as a skill.

[Join the Slack](/join/slack/){.md-button .md-button--primary}
[Read the contribution guide](/docs/contributing/){.md-button}

<Badge type="tip" text="Ecosystem" />

## 2,100+ skills across 9 repositories {#marketplace}

Open-source biology skill repos from Stanford, Imperial, and the community.

[See the related projects →](/docs/community/related-projects)

<Badge type="tip" text="Recent Updates" />

## Latest from the community {#updates}

- 🏷️ **fix(locuscompare): preserve single-cell eQTL study labels.** LocusCompare labelled single-cell expression QTL studies as generic eQTLs because the bundled catalogue index discarded the official study type; `study_type` now threads through fetching and caching so `sceQTL` is used consistently in the exposure title, both scatter axes and the manifest. Contributed by @camlloyd. _PR #1190 · merged · 17 Dec 2026_
- 🗄️ **Verify reproducibility bundles with shared replay tests for five archive fetchers.** ArrayExpress, BioStudies, ENA, GEO and PRIDE Fetch checked only the report and replayed with the development interpreter, hiding a dependency on PyYAML; a shared replay helper now restores just `commands.sh`, runs it from an unrelated directory with a dependency-free interpreter, and verifies every output and checksum against the original. Contributed by @camlloyd. _PR #1200 · merged · 13 Dec 2026_
- 🧬 **Make BUSCO Assessor replay commands portable and verify the complete bundle.** The saved BUSCO command failed when run from another directory because the script path was relative to the caller, and the manifest omitted both replay files; `commands.sh` is now portable and `checksums.sha256` covers all eight demo files. Contributed by @camlloyd. _PR #1203 (closes #1201) · merged · 13 Dec 2026_
- 🔌 **fix(variant-annotation): declare rest.ensembl.org as the host it fetches from.** The Variant Annotation demo calls the live Ensembl VEP API without declaring the host in SKILL.md, so a `--sandbox` allow-list couldn't be built for it; the skill now declares `rest.ensembl.org` and is covered by the repository's host-declaration test. Contributed by @camlloyd. _PR #1119 · merged · 12 Dec 2026_
- 📦 **Make reproducibility bundles portable across ten skills.** A run of ten mechanical PRs moved Pathway Enricher, the scRNA Orchestrator, five archive fetchers, the GWAS Pipeline, Diff Visualizer, six GI skills, Proteomics Clock, Polars Bio, Illumina Bridge and Struct Predictor onto the shared `write_portable_commands_sh` writer, so each skill's `reproducibility/commands.sh` replays from any directory instead of only the repo root. Contributed by @camlloyd. _PRs #1172, #1204, #1206, #1208, #1210, #1212, #1214, #1216, #1218, #1220 · merged · 12 Dec 2026_
- 🧪 **test(agent-evals): check pharmgx answers come from a skill run, not by hand.** A live agent eval for the AGENTS.md rule that a skill which can't run must not be worked out by hand: with the rule removed from AGENTS.md, agents reading a synthetic genome worked out star alleles and phenotypes themselves in 5 of 5 trials; with the rule present, 0 of 5 did. Contributed by @camlloyd. _PR #1199 · merged · 12 Dec 2026_
- 📝 **Include the Diff Visualizer version in Markdown reports.** Diff Visualizer's Markdown report left its version field blank even though `result.json` recorded it; the report now carries the same version string, backed by a regression test and an updated demo snapshot. Contributed by @camlloyd. _PR #1223 · merged · 12 Dec 2026_
- 🥦 **fix(nutrigx): write complete reproducibility bundle after result.json.** NutriGx wrote its reproducibility bundle before `result.json`, so not every output was checksummed, and its `commands.sh` replayed only from the repo root; the bundle now follows `result.json`, checksums every output, and replays from any directory via the shared portable writer. Contributed by @Imad2702. _PR #1147 (closes #1146) · merged · 12 Dec 2026_
- ⚖️ **docs(equity-scorer): clarify cohort VCF requirements.** Equity Scorer's VCF input documentation suggested population labels could come from VCF metadata and omitted cohort, PCA and genotype-filtering requirements; SKILL.md now documents the actual `--pop-map` contract and adds a runnable plain-VCF example. Contributed by @camlloyd. _PR #1182 (closes #1180) · merged · 12 Dec 2026_
- 📊 **fix(affinity-proteomics): honor the requested FDR threshold.** Affinity Proteomics ignored a custom FDR cutoff and always applied alpha 0.05 for significance, misclassifying results at other thresholds; the requested `--fdr` value is now passed through to the Benjamini–Hochberg correction. Contributed by @camlloyd. _PR #1186 (closes #1183) · merged · 12 Dec 2026_

[View all merged pull requests on GitHub →](https://github.com/ClawBio/ClawBio/pulls?q=is%3Apr+is%3Amerged)

## Built in the open by a global community {#contributors}

More than {{ n.contributors }} contributors from labs around the world have shipped skills, fixes, and benchmarks into ClawBio. Every skill is a piece of someone's domain expertise, frozen into reproducible code that any agent can call.

<VPFeatures :features="members" />

[See all contributors](https://github.com/ClawBio/ClawBio/graphs/contributors){.md-button}
[Add your skill](/docs/contributing/){.md-button .md-button--primary}

## Get started in 30 seconds

Install with pip, conda, as a Claude Code plugin, or as Agent Skills in any editor that reads them. Every skill includes demo data.

```text
# Option 1: pip (recommended)
pip install clawbio
clawbio run pharmgx --demo

# Option 2: conda
conda install -c bioconda clawbio

# Option 3: Claude Code plugin
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio

# Option 4: Agent Skills (Cursor, VS Code, Codex, Zed)
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/
```

[Follow Event Calendar](https://luma.com/clawbio){.md-button .md-button--primary}
[Star on GitHub](https://github.com/ClawBio/ClawBio){.md-button .md-button--primary}
[Documentation](/docs/){.md-button}
