---
title: '🦖 ClawBio — Bioinformatics AI Agent Skills'
description: 'ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.'
page: landing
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
import { url } from '../.vitepress/theme/home/url.ts'
import { benchDate, benchRows, n, passing } from '../.vitepress/theme/home/facts.ts'
</script>

<!-- markdownlint-disable MD033 MD026 -- a clawbio.ai page: its layout is HTML around the Markdown text, as its classes need -->

<main id="content">
<a href="https://luma.com/clawbio" class="u-d-block-bg-gradient-plus6" target="_blank" rel="noopener noreferrer">📅 Join the ClawBio community: follow the official calendar for hackathons, workshops, meetups and new events →</a>

<section class="hero">

<div class="hero-badge">📊 Publicly benchmarked · {{ n.stars }} stars · {{ n.skills }} skills · {{ n.contributors }} contributors · {{ n.tests }} tests</div>

<h1>The first <em>bioinformatics-native</em><br />AI agent skill library</h1>

ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.

<div class="hero-ctas u-mb-2rem"><a :href="url('/docs/skills/')" class="btn btn-primary u-fs-1p2rem-p-0p95rem-2p2rem">Browse skills →</a></div>

<div class="u-mw-440px-m-0-auto-2rem">

<div class="u-bg-var-bg3-hex-b-1px-solid-border-plus8"><span class="u-c-text-muted-userselect-none">$ </span>pip install clawbio</div>

🚀 New in [v0.7.0](/releases/v0.7.0/){.u-c-accent}: the library installs as a [Claude Code plugin or plain Agent Skills](#mcp){.u-c-accent}, and the headline skills write SHA-256 reproducibility bundles. {.u-c-text-muted-fs-0p82rem-plus1}

</div>

<div class="hero-ctas"><a href="https://luma.com/clawbio" class="btn btn-secondary" target="_blank" rel="noopener noreferrer">📅 Follow Event Calendar</a> <a href="https://github.com/ClawBio/ClawBio" class="btn btn-secondary" target="_blank">⭐ View on GitHub</a> <a :href="url('/benchmarks/')" class="btn btn-secondary">📊 Leaderboard · {{ passing.pass }}/{{ passing.total }}</a> <a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" class="btn btn-secondary" target="_blank">🧬 Submit a Skill</a></div>

<div class="hero-pills"><span class="pill">bioinformatics</span><span class="pill">genomics</span><span class="pill">reproducibility</span><span class="pill">population-genetics</span><span class="pill">equity</span><span class="pill">ai-agents</span><span class="pill">local-first</span><span class="pill">openclaw</span></div>

</section>

<section id="events" class="u-p-2p6rem-2rem-ta-center-plus3">

<div class="u-mw-760px-m-0-auto">

<div class="section-label">ClawBio Community</div>

## Build agentic bioinformatics with us {.u-fs-clamp-1p5rem-3vw-2rem-mb-0p75rem}

ClawBio is building a general-purpose agentic utility layer for bioinformatics. Follow the official calendar to join hackathons, workshops and meetups where the community builds, tests and extends the platform. {.u-c-text-muted-fs-1p02rem-plus2}

<a href="https://luma.com/clawbio" class="btn btn-primary u-bg-accent2-c-hex" target="_blank" rel="noopener noreferrer">
📅 Follow ClawBio on Luma</a>

</div>

</section>

<section class="u-p-3rem-2rem-ta-center">

<div class="u-mw-800px-m-0-auto">

<video controls preload="metadata" poster="https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png" class="u-w-100pc-r-10px-plus1">
            <source src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4" type="video/mp4" />
            <track kind="captions" srclang="en" label="English" :src="url('/captions/nutrigx-demo.vtt')" />
          </video>

NutriGx Advisor — community-contributed skill running locally on raw genetic data {.u-c-text-muted-fs-0p85rem-plus1}

</div>

</section>

<section id="mcp" class="u-p-3p5rem-2rem-bt-1px-solid-border-plus1">

<div class="u-mw-1000px-m-0-auto">

<div class="u-ff-ui-monospace-sfmono-regular-menlo-plus5">v0.7.0 · Agent Skills</div>

## Genomics skills, in your editor {.u-fs-2p1rem-lh-1p15-plus1}

Every ClawBio skill is a plain [Agent Skills](https://agentskills.io){.u-c-accent target="_blank"} folder: a <code class="u-fs-0p85rem">SKILL.md</code> contract, the script that executes it, demo data and tests. Claude Code installs the whole library as a plugin. Cursor, VS Code, Codex, Zed and any other editor that reads Agent Skills load the folders from <code class="u-fs-0p85rem">~/.agents/skills/</code>. The runnable skills execute on your machine and hand back the report, the structured result, and a <code class="u-fs-0p85rem">commands.sh</code> with SHA-256 checksums, so the analysis can be replayed without the agent that produced it. {.u-c-text-muted-mw-760px-plus3}

<div class="u-d-grid-cols-repeat-auto-fit-minmax-m-plus2">

<div>

<div class="u-bg-var-bg3-hex-b-1px-solid-border-plus8-2" tabindex="0" role="region" aria-label="Install command"><span class="u-c-text-muted-userselect-none">> </span>/plugin marketplace add ClawBio/ClawBio</div>

Then <code class="u-fs-0p85rem">/plugin install clawbio</code>. Other editors: copy or symlink the skill folders you need into <code class="u-fs-0p85rem">~/.agents/skills/</code>. {.u-c-text-muted-fs-0p86rem-plus2}

<ul class="u-ls-none-p-0-plus4">
                <li>
                  ✅ <strong class="u-c-text">{{ n.skills }} skills</strong>, {{ n.cli }} with a deterministic CLI entry
                  point
                </li>
                <li>🔒 <strong class="u-c-text">Demo data included</strong>, your files only when you pass them</li>
                <li>🏠 <strong class="u-c-text">Local-first</strong>. No server, no hosted endpoint, by design</li>
              </ul>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus6" tabindex="0" role="region" aria-label="Install commands"><pre class="u-m-0-c-text-muted"><span class="u-c-hex"># Claude Code</span>
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio&#10;
<span class="u-c-hex"># Cursor, VS Code, Codex, Zed: Agent Skills</span>
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/&#10;
<span class="u-c-hex"># Python, any language</span>
pip install clawbio
clawbio run pharmgx --demo</pre></div>

</div>

The MCP server introduced in v0.6.0 is <strong class="u-c-text">deprecated as of v0.7.0 and will be removed in v0.8.0</strong>. Existing <code class="u-fs-0p8rem">clawbio mcp</code> configurations keep working until then and print a notice on start. <a class="u-c-accent" :href="url('/docs/reference/mcp')">Why, and how to migrate.</a> {.u-c-text-muted-fs-0p84rem-plus2}

<div class="hero-ctas u-mt-1p6rem"><a :href="url('/releases/v0.7.0/')" class="btn btn-primary">🚀 What is new in v0.7.0</a> <a href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0" class="btn btn-secondary" target="_blank">🏷️ Release notes</a> <a :href="url('/docs/reference/mcp')" class="btn btn-secondary">📄 MCP migration guide</a></div>

</div>

</section>

<section class="problem-bg">

<div class="section-inner">

<div class="section-label">The Problem</div>

<div class="section-title">Reproducing bioinformatics analyses is broken</div>

<div class="problem-grid">

<div>

<div class="code-block">

<div class="comment"># Without ClawBio</div>

<div class="error">$ git clone repo && cd repo</div>

<div class="error"># Wrong Python version...</div>

<div class="error"># Reference data link is dead...</div>

<div class="error"># Paths hardcoded to /home/jsmith/data/</div>

<div class="error"># Email first author. Wait 3 weeks.</div>

<div class="error"># Give up.</div>

</div>

<ul class="pain-list">
                <li><span class="x">✗</span> Dependency hell &amp; broken environments</li>
                <li><span class="x">✗</span> Dead links to reference data</li>
                <li><span class="x">✗</span> Hardcoded paths &amp; missing configs</li>
                <li><span class="x">✗</span> AI hallucinates star alleles &amp; outdated guidelines</li>
                <li><span class="x">✗</span> No audit trail, no checksums</li>
              </ul>

</div>

<div>

<div class="code-block">

<div class="comment"># With ClawBio</div>

<div class="cmd">$ python skills/multiqc-reporter/multiqc_reporter.py --demo --output /tmp/multiqc_demo</div>

<br />

<div class="success">✓ Demo report regenerated.</div>

<div class="success">✓ Replay command saved alongside outputs.</div>

<div class="success">✓ Checksums available for verification.</div>

<br />

<div class="comment"># Or with natural language:</div>

<div class="cmd">$ openclaw "Profile my pharmacogenes"</div>

</div>

Many skills write a <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">reproducibility/</code> bundle with replay commands, environment metadata, and output checksums. Exact files vary by skill, and some replays still require local tools or original inputs. {.u-c-text-muted-fs-0p9rem-plus1}

</div>

</div>

</div>

</section>

<section id="why">

<div class="section-inner">

<div class="section-label">Why ClawBio</div>

<div class="section-title">Domain expertise, frozen into code</div>

ChatGPT and Claude are smart generalists. ClawBio skills are domain experts' proven pipelines — executed correctly every time. {.section-sub}

<div class="features-grid">

<div class="feature-card">

<div class="feature-icon">🏠</div>

<div class="feature-title">Local-first by default</div>

<div class="feature-desc">Your genome is analysed on your machine. Skills that transmit data to external services are clearly labelled and run only when you invoke them.</div>

</div>

<div class="feature-card">

<div class="feature-icon">🔁</div>

<div class="feature-title">Reproducible</div>

<div class="feature-desc">Many skills export replay bundles with commands, environment metadata, and output checksums so runs can be rechecked without the original agent session.</div>

</div>

<div class="feature-card">

<div class="feature-icon">🧩</div>

<div class="feature-title">Modular</div>

<div class="feature-desc">Each skill is a self-contained directory (SKILL.md + Python scripts) that plugs into the orchestrator — or runs standalone.</div>

</div>

<div class="feature-card">

<div class="feature-icon">⚖️</div>

<div class="feature-title">MIT Licensed</div>

<div class="feature-desc">Open-source, free, community-driven. Clone it, run it, build a skill, submit a PR.</div>

</div>

<div class="feature-card">

<div class="feature-icon">🌍</div>

<div class="feature-title">Equity-aware</div>

<div class="feature-desc">Built-in support for underrepresented populations. HEIM diversity metrics baked into the roadmap.</div>

</div>

<div class="feature-card">

<div class="feature-icon">🎯</div>

<div class="feature-title"><a :href="url('/benchmarks/')" class="u-c-inherit-td-none-plus1">Benchmark Validated</a></div>

<div class="feature-desc">Public scientific-correctness leaderboard: {{ passing.pass }}/{{ passing.total }} tests passing ({{ passing.rate }}%) as of {{ benchDate }}, across {{ benchRows }} of {{ n.skills }} skills, every failure tagged. The suite currently reports an overall FAIL: nutrigx-advisor regressed from 10/10 to 0/10. AD ground truth (34 genes, 3 evidence tiers), mock API server for offline CI, swappable fine-mapping (ABF vs SuSiE), benchmark scorer with precision/recall/F1. <a :href="url('/benchmarks/')" class="u-c-accent2">View leaderboard</a> · <a href="https://doi.org/10.5281/zenodo.19420648" class="u-c-accent2">DOI</a></div>

</div>

<div class="feature-card">

<div class="feature-icon">🦞</div>

<div class="feature-title">Built on OpenClaw</div>

<div class="feature-desc">Powered by OpenClaw, the open agent platform that routes natural language to the right specialist skill. ClawBio is the bioinformatics catalogue any OpenClaw-compatible agent can call.</div>

</div>

<div class="feature-card">

<div class="feature-icon">🔌</div>

<div class="feature-title">Claude Code Plugin</div>

<div class="feature-desc">Install with two commands: <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">/plugin marketplace add ClawBio/ClawBio</code> then <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">/plugin install clawbio</code>. All skills instantly available.</div>

</div>

</div>

</div>

</section>

<section id="skills" class="u-bg-bg2-bt-1px-solid-border-plus1">

<div class="section-inner">

<div class="section-label">Skills Library</div>

<div class="section-title">{{ n.skills }} skills · {{ n.demo }} with runnable demo data · {{ n.tests }} tests · {{ passing.pass }} / {{ passing.total }} publicly benchmarked passing</div>

Each skill includes demo data so you can try it immediately without your own files. {.section-sub}

<div class="skills-grid">

<div class="skill-card">

<div>

<div class="skill-name">💊 PharmGx Reporter</div>

<div class="skill-desc">Pharmacogenomic report from 23andMe/AncestryDNA: 12 genes, 31 SNPs, 51 drugs, CPIC guidelines.</div>

</div>
<span class="skill-badge badge-mvp">MVP</span>

</div>

<div class="skill-card">

<div>

<div class="skill-name">🥦 NutriGx Advisor</div>

<div class="skill-desc">Personalised nutrition report from consumer genetic data: MTHFR, folate, vitamin D, caffeine, lactose, omega-3, and more.</div>

</div>
<span class="skill-badge badge-mvp">MVP</span>

</div>

<div class="skill-card">

<div>

<div class="skill-name">🔍 GWAS Lookup</div>

<div class="skill-desc">Federated variant lookup across 9 genomic databases: GWAS Catalog, Open Targets, PheWeb (UKB, FinnGen, BBJ), GTEx, eQTL Catalogue, and more.</div>

</div>
<span class="skill-badge badge-mvp">MVP</span>

</div>

<div class="skill-card">

<div>

<div class="skill-name">📊 GWAS Polygenic Risk</div>

<div class="skill-desc">Calculate polygenic risk scores from DTC genetic data using curated PGS Catalog scores across 6 traits.</div>

</div>
<span class="skill-badge badge-mvp">MVP</span>

</div>

<div class="skill-card">

<div>

<div class="skill-name">⚖️ Equity Scorer</div>

<div class="skill-desc">Compute HEIM diversity and equity metrics from VCF or ancestry data: heterozygosity, FST, and population representation scores.</div>

</div>
<span class="skill-badge badge-mvp">MVP</span>

</div>

</div>

\+ {{ n.moreSkills }} more skills in the <a class="u-c-accent" :href="url('/docs/skills/')">full skill directory</a> · [see which ones are publicly benchmarked →](/benchmarks/){.u-c-accent2} {.u-c-text-muted-mt-1p5rem-plus1}

</div>

</section>

<section id="community">

<div class="section-inner">

<div class="section-label">Community</div>

<div class="section-title">Contribute a skill</div>

If you work with genomics, proteomics, metabolomics, imaging, or clinical data — wrap your pipeline as a skill. {.section-sub}

<div class="u-mt-2rem-d-flex-plus2"><a href="https://clawbio.ai/join/slack/" class="btn btn-primary" target="_blank">💬 Join the Slack</a> <a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" class="btn btn-secondary" target="_blank">📖 Read the contribution guide</a></div>

</div>

</section>

<section id="marketplace">

<div class="section-inner">

<div class="section-label">Ecosystem</div>

<div class="section-title">2,100+ skills across 9 repositories</div>

Open-source biology skill repos from Stanford, Imperial, and the community. {.section-sub}

<div class="u-ox-auto-mt-2rem"><table class="u-w-100pc-bc-collapse-plus1">
              <thead>
                <tr class="u-bb-2px-solid-border-ta-left">
                  <th class="u-p-0p6rem-1rem-c-text-muted-plus1">Repo</th>
                  <th class="u-p-0p6rem-1rem-c-text-muted-plus2">OpenClaw</th>
                  <th class="u-p-0p6rem-1rem-c-text-muted-plus2-2">Stars</th>
                  <th class="u-p-0p6rem-1rem-c-text-muted-plus2-2">Forks</th>
                  <th class="u-p-0p6rem-1rem-c-text-muted-plus2-2">Skills</th>
                </tr>
              </thead>
              <tbody>
                <tr class="u-bb-1px-solid-border-bg-tint">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/ClawBio/ClawBio" target="_blank" class="u-c-accent">ClawBio</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1">&#10003;</td>
                  <td class="u-p-0p6rem-1rem-ta-right">{{ n.stars }}</td>
                  <td class="u-p-0p6rem-1rem-ta-right">{{ n.forks }}</td>
                  <td class="u-p-0p6rem-1rem-ta-right">{{ n.skills }}</td>
                </tr>
                <tr class="u-bb-1px-solid-border">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills" target="_blank" class="u-c-accent2">OpenClaw-Medical-Skills</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1">&#10003;</td>
                  <td class="u-p-0p6rem-1rem-ta-right">1,037</td>
                  <td class="u-p-0p6rem-1rem-ta-right">123</td>
                  <td class="u-p-0p6rem-1rem-ta-right">869</td>
                </tr>
                <tr class="u-bb-1px-solid-border">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/GPTomics/bioSkills" target="_blank" class="u-c-accent2">bioSkills</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1">&#10003;</td>
                  <td class="u-p-0p6rem-1rem-ta-right">331</td>
                  <td class="u-p-0p6rem-1rem-ta-right">52</td>
                  <td class="u-p-0p6rem-1rem-ta-right">425</td>
                </tr>
                <tr class="u-bb-1px-solid-border">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/wu-yc/LabClaw" target="_blank" class="u-c-accent2">LabClaw</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1">&#10003;</td>
                  <td class="u-p-0p6rem-1rem-ta-right">317</td>
                  <td class="u-p-0p6rem-1rem-ta-right">54</td>
                  <td class="u-p-0p6rem-1rem-ta-right">211</td>
                </tr>
                <tr class="u-bb-1px-solid-border">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/K-Dense-AI/claude-scientific-skills" target="_blank" class="u-c-accent2">claude-scientific-skills</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1-2">~</td>
                  <td class="u-p-0p6rem-1rem-ta-right">14.5k</td>
                  <td class="u-p-0p6rem-1rem-ta-right">1,585</td>
                  <td class="u-p-0p6rem-1rem-ta-right">250</td>
                </tr>
                <tr class="u-bb-1px-solid-border">
                  <td class="u-p-0p6rem-1rem">
                    <a href="https://github.com/snap-stanford/Biomni" target="_blank" class="u-c-accent2">Biomni</a>
                  </td>
                  <td class="u-p-0p6rem-1rem-ta-center-plus1-3">—</td>
                  <td class="u-p-0p6rem-1rem-ta-right">2,826</td>
                  <td class="u-p-0p6rem-1rem-ta-right">508</td>
                  <td class="u-p-0p6rem-1rem-ta-right">314</td>
                </tr>
              </tbody>
            </table></div>

[View all 9 repos in the full marketplace →](/marketplace/){.u-c-accent2-fs-0p9rem} {.u-mt-1p25rem-ta-center}

</div>

</section>

<section id="updates" class="u-bt-1px-solid-border">

<div class="section-inner">

<div class="section-label">Recent Updates</div>

<div class="section-title">Latest from the community</div>

<div class="updates-list u-d-grid-cols-minmax-0-1fr-plus2">

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🏷️</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>fix(locuscompare): preserve single-cell eQTL study labels.</strong> LocusCompare labelled single-cell expression QTL studies as generic eQTLs because the bundled catalogue index discarded the official study type; <code class="u-fs-0p85rem">study_type</code> now threads through fetching and caching so <code class="u-fs-0p85rem">sceQTL</code> is used consistently in the exposure title, both scatter axes and the manifest. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1190 · merged · 17 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🗄️</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>Verify reproducibility bundles with shared replay tests for five archive fetchers.</strong> ArrayExpress, BioStudies, ENA, GEO and PRIDE Fetch checked only the report and replayed with the development interpreter, hiding a dependency on PyYAML; a shared replay helper now restores just <code class="u-fs-0p85rem">commands.sh</code>, runs it from an unrelated directory with a dependency-free interpreter, and verifies every output and checksum against the original. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1200 · merged · 13 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🧬</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>Make BUSCO Assessor replay commands portable and verify the complete bundle.</strong> The saved BUSCO command failed when run from another directory because the script path was relative to the caller, and the manifest omitted both replay files; <code class="u-fs-0p85rem">commands.sh</code> is now portable and <code class="u-fs-0p85rem">checksums.sha256</code> covers all eight demo files. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1203 (closes #1201) · merged · 13 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🔌</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>fix(variant-annotation): declare rest.ensembl.org as the host it fetches from.</strong> The Variant Annotation demo calls the live Ensembl VEP API without declaring the host in SKILL.md, so a <code class="u-fs-0p85rem">--sandbox</code> allow-list couldn't be built for it; the skill now declares <code class="u-fs-0p85rem">rest.ensembl.org</code> and is covered by the repository's host-declaration test. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1119 · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">📦</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>Make reproducibility bundles portable across ten skills.</strong> A run of ten mechanical PRs moved Pathway Enricher, the scRNA Orchestrator, five archive fetchers, the GWAS Pipeline, Diff Visualizer, six GI skills, Proteomics Clock, Polars Bio, Illumina Bridge and Struct Predictor onto the shared <code class="u-fs-0p85rem">write_portable_commands_sh</code> writer, so each skill's <code class="u-fs-0p85rem">reproducibility/commands.sh</code> replays from any directory instead of only the repo root. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PRs #1172, #1204, #1206, #1208, #1210, #1212, #1214, #1216, #1218, #1220 · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🧪</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>test(agent-evals): check pharmgx answers come from a skill run, not by hand.</strong> A live agent eval for the AGENTS.md rule that a skill which can't run must not be worked out by hand: with the rule removed from AGENTS.md, agents reading a synthetic genome worked out star alleles and phenotypes themselves in 5 of 5 trials; with the rule present, 0 of 5 did. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1199 · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">📝</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>Include the Diff Visualizer version in Markdown reports.</strong> Diff Visualizer's Markdown report left its version field blank even though <code class="u-fs-0p85rem">result.json</code> recorded it; the report now carries the same version string, backed by a regression test and an updated demo snapshot. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1223 · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">🥦</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>fix(nutrigx): write complete reproducibility bundle after result.json.</strong> NutriGx wrote its reproducibility bundle before <code class="u-fs-0p85rem">result.json</code>, so not every output was checksummed, and its <code class="u-fs-0p85rem">commands.sh</code> replayed only from the repo root; the bundle now follows <code class="u-fs-0p85rem">result.json</code>, checksums every output, and replays from any directory via the shared portable writer. Contributed by @Imad2702.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1147 (closes #1146) · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">⚖️</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>docs(equity-scorer): clarify cohort VCF requirements.</strong> Equity Scorer's VCF input documentation suggested population labels could come from VCF metadata and omitted cohort, PCA and genotype-filtering requirements; SKILL.md now documents the actual <code class="u-fs-0p85rem">--pop-map</code> contract and adds a runnable plain-VCF example. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1182 (closes #1180) · merged · 12 December 2026</div>

</div>

</div>

<div class="u-bg-bg2-b-1px-solid-border-plus5">
<span class="u-fs-1p5rem-fsh-0">📊</span>

<div>

<div class="u-fw-600-fs-0p95rem"><strong>fix(affinity-proteomics): honor the requested FDR threshold.</strong> Affinity Proteomics ignored a custom FDR cutoff and always applied alpha 0.05 for significance, misclassifying results at other thresholds; the requested <code class="u-fs-0p85rem">--fdr</code> value is now passed through to the Benjamini–Hochberg correction. Contributed by @camlloyd.</div>

<div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1186 (closes #1183) · merged · 12 December 2026</div>

</div>

</div>

</div>

[View all merged pull requests on GitHub →](https://github.com/ClawBio/ClawBio/pulls?q=is%3Apr+is%3Amerged){.u-c-accent2-fs-0p9rem target="_blank"} {.u-mt-1p25rem}

</div>

</section>

<section id="contributors" class="u-bg-bg2-bt-1px-solid-border-plus1">

<div class="section-inner u-ta-center">

<div class="section-title">Built in the open by a global community</div>

More than {{ n.contributors }} contributors from labs around the world have shipped skills, fixes, and benchmarks into ClawBio. Every skill is a piece of someone's domain expertise, frozen into reproducible code that any agent can call. {.u-c-text-muted-mw-660px-plus1}

<div class="contrib-grid"><a href="https://github.com/camlloyd" target="_blank" title="Cameron Lloyd" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/camlloyd.png?size=128" alt="Cameron Lloyd" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Cameron Lloyd</span>
            </a> <a href="https://github.com/jaymoore-research" target="_blank" title="Jay Moore" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/jaymoore-research.png?size=128" alt="Jay Moore" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Jay Moore</span>
            </a> <a href="https://github.com/YonghaoZhao722" target="_blank" title="Yonghao Zhao" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/YonghaoZhao722.png?size=128" alt="Yonghao Zhao" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Yonghao Zhao</span>
            </a> <a href="https://github.com/smoe" target="_blank" title="Steffen Möller" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/smoe.png?size=128" alt="Steffen Möller" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Steffen Möller</span>
            </a> <a href="https://github.com/danilomonge" target="_blank" title="Danilo Monge" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/danilomonge.png?size=128" alt="Danilo Monge" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Danilo Monge</span>
            </a> <a href="https://github.com/drdaviddelorenzo" target="_blank" title="David de Lorenzo" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/drdaviddelorenzo.png?size=128" alt="David de Lorenzo" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">David de Lorenzo</span>
            </a> <a href="https://github.com/dalloliogm" target="_blank" title="Giovanni Dall'Olio" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/dalloliogm.png?size=128" alt="Giovanni Dall'Olio" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Giovanni Dall'Olio</span>
            </a> <a href="https://github.com/sooraj-codes" target="_blank" title="Sooraj" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/sooraj-codes.png?size=128" alt="Sooraj" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Sooraj</span>
            </a> <a href="https://github.com/Babajan-B" target="_blank" title="Babajan Banaganapalli" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/Babajan-B.png?size=128" alt="Babajan Banaganapalli" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Babajan Banaganapalli</span>
            </a> <a href="https://github.com/RezaJF" target="_blank" title="Reza Jabal" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/RezaJF.png?size=128" alt="Reza Jabal" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Reza Jabal</span>
            </a> <a href="https://github.com/alexharston" target="_blank" title="Alex Harston" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/alexharston.png?size=128" alt="Alex Harston" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Alex Harston</span>
            </a> <a href="https://github.com/boldakov" target="_blank" title="Alexander Boldakov" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/boldakov.png?size=128" alt="Alexander Boldakov" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Alexander Boldakov</span>
            </a> <a href="https://github.com/romainstuder" target="_blank" title="romainstuder" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/romainstuder.png?size=128" alt="romainstuder" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">romainstuder</span>
            </a> <a href="https://github.com/madaraviv" target="_blank" title="madaraviv" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/madaraviv.png?size=128" alt="madaraviv" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">madaraviv</span>
            </a> <a href="https://github.com/clinicaerus" target="_blank" title="UNIMED Consulting" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/clinicaerus.png?size=128" alt="UNIMED Consulting" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">UNIMED Consulting</span>
            </a> <a href="https://github.com/familygenome" target="_blank" title="familygenome" class="u-td-none-d-flex-plus2">
              <img src="https://github.com/familygenome.png?size=128" alt="familygenome" width="64" height="64" loading="lazy" class="u-r-50pc-b-1px-solid-border-plus1" />
              <span class="u-fs-0p72rem-c-text-muted-plus2">familygenome</span>
            </a></div>

<div class="hero-ctas u-mt-2p8rem"><a href="https://github.com/ClawBio/ClawBio/graphs/contributors" class="btn btn-secondary" target="_blank">See all contributors</a> <a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" class="btn btn-primary" target="_blank">🧬 Add your skill</a></div>

</div>

</section>

<section class="cta-section">

<div class="section-inner">

## Get started in 30 seconds

Install with pip, conda, as a Claude Code plugin, or as Agent Skills in any editor that reads them. Every skill includes demo data.

<div class="u-bg-bg2-b-1px-solid-border-plus9"><span class="u-c-hex"># Option 1: pip (recommended)</span><br /> <span class="u-c-accent2">pip install clawbio</span><br /> <span class="u-c-accent2">clawbio run pharmgx --demo</span><br /><br /> <span class="u-c-hex"># Option 2: conda</span><br /> <span class="u-c-accent2">conda install -c bioconda clawbio</span><br /><br /> <span class="u-c-hex"># Option 3: Claude Code plugin</span><br /> <span class="u-c-accent2">/plugin marketplace add ClawBio/ClawBio</span><br /> <span class="u-c-accent2">/plugin install clawbio</span><br /><br /> <span class="u-c-hex"># Option 4: Agent Skills (Cursor, VS Code, Codex, Zed)</span><br /> <span class="u-c-accent2">git clone https://github.com/ClawBio/ClawBio</span><br /> <span class="u-c-accent2">cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/</span></div>

<div class="hero-ctas"><a href="https://luma.com/clawbio" class="btn btn-primary u-bg-accent2-c-hex" target="_blank" rel="noopener noreferrer">📅 Follow Event Calendar</a> <a href="https://github.com/ClawBio/ClawBio" class="btn btn-primary" target="_blank">⭐ Star on GitHub</a> <a :href="url('/docs/')" class="btn btn-secondary">📄 Documentation</a></div>

</div>

</section>

</main>
