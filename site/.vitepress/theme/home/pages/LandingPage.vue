<script setup lang="ts">
import { useTemplateRef } from 'vue'
import { data as bench } from '../../../data/leaderboard.data.ts'
import { totals } from '../../../data/leaderboard.ts'
import { data as facts } from '../../../data/site-facts.data.ts'
import { formatCount } from '../../../data/site-facts.ts'
import { useNavMenu } from '../nav-menu.ts'
import { url } from '../url.ts'
import '../styles/landing.css'

/** The skills the landing page shows as cards; the rest are counted in "+ N more skills". */
const showcase = [
  {
    name: '💊 PharmGx Reporter',
    desc: 'Pharmacogenomic report from 23andMe/AncestryDNA: 12 genes, 31 SNPs, 51 drugs, CPIC guidelines.',
  },
  {
    name: '🥦 NutriGx Advisor',
    desc: 'Personalised nutrition report from consumer genetic data: MTHFR, folate, vitamin D, caffeine, lactose, omega-3, and more.',
  },
  {
    name: '🔍 GWAS Lookup',
    desc: 'Federated variant lookup across 9 genomic databases: GWAS Catalog, Open Targets, PheWeb (UKB, FinnGen, BBJ), GTEx, eQTL Catalogue, and more.',
  },
  {
    name: '📊 GWAS Polygenic Risk',
    desc: 'Calculate polygenic risk scores from DTC genetic data using curated PGS Catalog scores across 6 traits.',
  },
  {
    name: '⚖️ Equity Scorer',
    desc: 'Compute HEIM diversity and equity metrics from VCF or ancestry data: heterozygosity, FST, and population representation scores.',
  },
]

const n = {
  stars: formatCount(facts.stars),
  forks: formatCount(facts.forks),
  contributors: formatCount(facts.contributors),
  skills: formatCount(facts.skills),
  demo: formatCount(facts.demo),
  cli: formatCount(facts.cli),
  tests: formatCount(facts.tests),
  moreSkills: formatCount(facts.skills - showcase.length),
}
const passing = totals(bench)
/** "26 Jul 2026" */
const benchDate = new Date(`${bench.date}T00:00:00Z`).toLocaleDateString('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})

const menuButton = useTemplateRef<HTMLButtonElement>('menuButton')
const { open: menuOpen, toggle: toggleMenu, close: closeMenu } = useNavMenu(menuButton)
</script>

<template>
  <div class="cb-landing">
    <nav aria-label="Main" :data-open="menuOpen || undefined">
      <a class="nav-logo" href="#"><span>🦖</span> ClawBio</a>
      <button
        ref="menuButton"
        class="nav-toggle"
        type="button"
        :aria-expanded="menuOpen"
        aria-controls="nav-links"
        @click="toggleMenu"
      >
        <svg
          class="icon-menu"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M2.5 4.5h13M2.5 9h13M2.5 13.5h13" />
        </svg>
        <svg
          class="icon-close"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M4 4l10 10M14 4L4 14" />
        </svg>
        Menu
      </button>
      <ul id="nav-links" class="nav-links">
        <li><a :href="url('/skills.html')" @click="closeMenu">Skills</a></li>
        <li><a href="#why" @click="closeMenu">Why ClawBio</a></li>
        <li><a href="#community" @click="closeMenu">Community</a></li>
        <li>
          <a href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer" @click="closeMenu">📅 Events</a>
        </li>
        <li><a :href="url('/benchmarks.html')" @click="closeMenu">Benchmarks</a></li>
        <li><a :href="url('/docs/')" @click="closeMenu">Docs</a></li>
        <li>
          <a
            href="https://github.com/ClawBio/ClawBio"
            target="_blank"
            aria-label="GitHub"
            title="GitHub"
            @click="closeMenu"
            ><svg width="20" height="20" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true" class="u-va-4px">
              <path
                d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"
              /></svg
          ></a>
        </li>
      </ul>
    </nav>

    <main id="content">
      <a href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer" class="u-d-block-bg-gradient-plus6"
        >📅 Join the ClawBio community: follow the official calendar for hackathons, workshops, meetups and new events
        &rarr;</a
      >
      <section class="hero">
        <div class="hero-badge">
          📊 Publicly benchmarked · {{ n.stars }} stars · {{ n.skills }} skills · {{ n.contributors }} contributors ·
          {{ n.tests }} tests
        </div>
        <h1>The first <em>bioinformatics-native</em><br />AI agent skill library</h1>
        <p>
          ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.
        </p>
        <div class="hero-ctas u-mb-2rem">
          <a class="btn btn-primary u-fs-1p2rem-p-0p95rem-2p2rem" :href="url('/skills.html')">Browse skills &rarr;</a>
        </div>
        <div class="u-mw-440px-m-0-auto-2rem">
          <div class="u-bg-var-bg3-hex-b-1px-solid-border-plus8">
            <span class="u-c-text-muted-userselect-none">$ </span>pip install clawbio
          </div>
          <p class="u-c-text-muted-fs-0p82rem-plus1">
            🚀 New in <a :href="url('/releases/v0.7.0/')" class="u-c-accent">v0.7.0</a>: the library installs as a
            <a href="#mcp" class="u-c-accent">Claude Code plugin or plain Agent Skills</a>, and the headline skills
            write SHA-256 reproducibility bundles.
          </p>
        </div>
        <div class="hero-ctas">
          <a class="btn btn-secondary" href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer"
            >📅 Follow Event Calendar</a
          >
          <a class="btn btn-secondary" href="https://github.com/ClawBio/ClawBio" target="_blank">⭐ View on GitHub</a>
          <a class="btn btn-secondary" :href="url('/benchmarks.html')"
            >📊 Leaderboard · {{ passing.pass }}/{{ passing.total }}</a
          >
          <a
            class="btn btn-secondary"
            href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md"
            target="_blank"
            >🧬 Submit a Skill</a
          >
        </div>
        <div class="hero-pills">
          <span class="pill">bioinformatics</span><span class="pill">genomics</span
          ><span class="pill">reproducibility</span><span class="pill">population-genetics</span
          ><span class="pill">equity</span><span class="pill">ai-agents</span><span class="pill">local-first</span
          ><span class="pill">openclaw</span>
        </div>
      </section>
      <section id="events" class="u-p-2p6rem-2rem-ta-center-plus3">
        <div class="u-mw-760px-m-0-auto">
          <div class="section-label">ClawBio Community</div>
          <h2 class="u-fs-clamp-1p5rem-3vw-2rem-mb-0p75rem">Build agentic bioinformatics with us</h2>
          <p class="u-c-text-muted-fs-1p02rem-plus2">
            ClawBio is building a general-purpose agentic utility layer for bioinformatics. Follow the official calendar
            to join hackathons, workshops and meetups where the community builds, tests and extends the platform.
          </p>
          <a
            class="btn btn-primary u-bg-accent2-c-hex"
            href="https://luma.com/clawbio"
            target="_blank"
            rel="noopener noreferrer"
            >📅 Follow ClawBio on Luma</a
          >
        </div>
      </section>
      <section class="u-p-3rem-2rem-ta-center">
        <div class="u-mw-800px-m-0-auto">
          <video
            controls
            preload="metadata"
            poster="https://raw.githubusercontent.com/ClawBio/ClawBio/main/img/clawbio-social-preview.png"
            class="u-w-100pc-r-10px-plus1"
          >
            <source
              src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4"
              type="video/mp4"
            />
            <track kind="captions" srclang="en" label="English" :src="url('/captions/nutrigx-demo.vtt')" />
          </video>
          <p class="u-c-text-muted-fs-0p85rem-plus1">
            NutriGx Advisor — community-contributed skill running locally on raw genetic data
          </p>
        </div>
      </section>

      <section id="mcp" class="u-p-3p5rem-2rem-bt-1px-solid-border-plus1">
        <div class="u-mw-1000px-m-0-auto">
          <div class="u-ff-ui-monospace-sfmono-regular-menlo-plus5">v0.7.0 · Agent Skills</div>
          <h2 class="u-fs-2p1rem-lh-1p15-plus1">Genomics skills, in your editor</h2>
          <p class="u-c-text-muted-mw-760px-plus3">
            Every ClawBio skill is a plain
            <a href="https://agentskills.io" target="_blank" class="u-c-accent">Agent Skills</a> folder: a
            <code class="u-fs-0p85rem">SKILL.md</code> contract, the script that executes it, demo data and tests.
            Claude Code installs the whole library as a plugin. Cursor, VS Code, Codex, Zed and any other editor that
            reads Agent Skills load the folders from <code class="u-fs-0p85rem">~/.agents/skills/</code>. The runnable
            skills execute on your machine and hand back the report, the structured result, and a
            <code class="u-fs-0p85rem">commands.sh</code> with SHA-256 checksums, so the analysis can be replayed
            without the agent that produced it.
          </p>

          <div class="u-d-grid-cols-repeat-auto-fit-minmax-m-plus2">
            <div>
              <div
                class="u-bg-var-bg3-hex-b-1px-solid-border-plus8-2"
                tabindex="0"
                role="region"
                aria-label="Install command"
              >
                <span class="u-c-text-muted-userselect-none">&gt; </span>/plugin marketplace add ClawBio/ClawBio
              </div>
              <p class="u-c-text-muted-fs-0p86rem-plus2">
                Then <code class="u-fs-0p85rem">/plugin install clawbio</code>. Other editors: copy or symlink the skill
                folders you need into <code class="u-fs-0p85rem">~/.agents/skills/</code>.
              </p>
              <ul class="u-ls-none-p-0-plus4">
                <li>
                  ✅ <strong class="u-c-text">{{ n.skills }} skills</strong>, {{ n.cli }} with a deterministic CLI entry
                  point
                </li>
                <li>🔒 <strong class="u-c-text">Demo data included</strong>, your files only when you pass them</li>
                <li>🏠 <strong class="u-c-text">Local-first</strong>. No server, no hosted endpoint, by design</li>
              </ul>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus6" tabindex="0" role="region" aria-label="Install commands">
              <pre class="u-m-0-c-text-muted"><span class="u-c-hex"># Claude Code</span>
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio

<span class="u-c-hex"># Cursor, VS Code, Codex, Zed: Agent Skills</span>
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/

<span class="u-c-hex"># Python, any language</span>
pip install clawbio
clawbio run pharmgx --demo</pre>
            </div>
          </div>

          <p class="u-c-text-muted-fs-0p84rem-plus2">
            The MCP server introduced in v0.6.0 is
            <strong class="u-c-text">deprecated as of v0.7.0 and will be removed in v0.8.0</strong>. Existing
            <code class="u-fs-0p8rem">clawbio mcp</code> configurations keep working until then and print a notice on
            start.
            <a :href="url('/docs/reference/mcp')" class="u-c-accent">Why, and how to migrate.</a>
          </p>

          <div class="hero-ctas u-mt-1p6rem">
            <a class="btn btn-primary" :href="url('/releases/v0.7.0/')">🚀 What is new in v0.7.0</a>
            <a class="btn btn-secondary" href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0" target="_blank"
              >🏷️ Release notes</a
            >
            <a class="btn btn-secondary" :href="url('/docs/reference/mcp')">📄 MCP migration guide</a>
          </div>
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
                <div class="error">$ git clone repo &amp;&amp; cd repo</div>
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
                <div class="cmd">
                  $ python skills/multiqc-reporter/multiqc_reporter.py --demo --output /tmp/multiqc_demo
                </div>
                <br />
                <div class="success">✓ Demo report regenerated.</div>
                <div class="success">✓ Replay command saved alongside outputs.</div>
                <div class="success">✓ Checksums available for verification.</div>
                <br />
                <div class="comment"># Or with natural language:</div>
                <div class="cmd">$ openclaw &quot;Profile my pharmacogenes&quot;</div>
              </div>
              <p class="u-c-text-muted-fs-0p9rem-plus1">
                Many skills write a <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">reproducibility/</code> bundle with
                replay commands, environment metadata, and output checksums. Exact files vary by skill, and some replays
                still require local tools or original inputs.
              </p>
            </div>
          </div>
        </div>
      </section>
      <section id="why">
        <div class="section-inner">
          <div class="section-label">Why ClawBio</div>
          <div class="section-title">Domain expertise, frozen into code</div>
          <p class="section-sub">
            ChatGPT and Claude are smart generalists. ClawBio skills are domain experts' proven pipelines — executed
            correctly every time.
          </p>
          <div class="features-grid">
            <div class="feature-card">
              <div class="feature-icon">🏠</div>
              <div class="feature-title">Local-first by default</div>
              <div class="feature-desc">
                Your genome is analysed on your machine. Skills that transmit data to external services are clearly
                labelled and run only when you invoke them.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🔁</div>
              <div class="feature-title">Reproducible</div>
              <div class="feature-desc">
                Many skills export replay bundles with commands, environment metadata, and output checksums so runs can
                be rechecked without the original agent session.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🧩</div>
              <div class="feature-title">Modular</div>
              <div class="feature-desc">
                Each skill is a self-contained directory (SKILL.md + Python scripts) that plugs into the orchestrator —
                or runs standalone.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">⚖️</div>
              <div class="feature-title">MIT Licensed</div>
              <div class="feature-desc">
                Open-source, free, community-driven. Clone it, run it, build a skill, submit a PR.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🌍</div>
              <div class="feature-title">Equity-aware</div>
              <div class="feature-desc">
                Built-in support for underrepresented populations. HEIM diversity metrics baked into the roadmap.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🎯</div>
              <div class="feature-title">
                <a :href="url('/benchmarks.html')" class="u-c-inherit-td-none-plus1">Benchmark Validated</a>
              </div>
              <div class="feature-desc">
                Public scientific-correctness leaderboard: {{ passing.pass }}/{{ passing.total }} tests passing ({{
                  passing.rate
                }}%) as of {{ benchDate }}, across {{ bench.rows.length }} of {{ n.skills }} skills, every failure
                tagged. The suite currently reports an overall FAIL: nutrigx-advisor regressed from 10/10 to 0/10. AD
                ground truth (34 genes, 3 evidence tiers), mock API server for offline CI, swappable fine-mapping (ABF
                vs SuSiE), benchmark scorer with precision/recall/F1.
                <a :href="url('/benchmarks.html')" class="u-c-accent2">View leaderboard</a> ·
                <a href="https://doi.org/10.5281/zenodo.19420648" class="u-c-accent2">DOI</a>
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🦞</div>
              <div class="feature-title">Built on OpenClaw</div>
              <div class="feature-desc">
                Powered by OpenClaw, the open agent platform that routes natural language to the right specialist skill.
                ClawBio is the bioinformatics catalogue any OpenClaw-compatible agent can call.
              </div>
            </div>
            <div class="feature-card">
              <div class="feature-icon">🔌</div>
              <div class="feature-title">Claude Code Plugin</div>
              <div class="feature-desc">
                Install with two commands:
                <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">/plugin marketplace add ClawBio/ClawBio</code> then
                <code class="u-bg-bg3-p-0p1rem-0p4rem-plus2">/plugin install clawbio</code>. All skills instantly
                available.
              </div>
            </div>
          </div>
        </div>
      </section>
      <section id="skills" class="u-bg-bg2-bt-1px-solid-border-plus1">
        <div class="section-inner">
          <div class="section-label">Skills Library</div>
          <div class="section-title">
            {{ n.skills }} skills · {{ n.demo }} with runnable demo data · {{ n.tests }} tests · {{ passing.pass }} /
            {{ passing.total }} publicly benchmarked passing
          </div>
          <p class="section-sub">Each skill includes demo data so you can try it immediately without your own files.</p>
          <div class="skills-grid">
            <div v-for="card in showcase" :key="card.name" class="skill-card">
              <div>
                <div class="skill-name">{{ card.name }}</div>
                <div class="skill-desc">{{ card.desc }}</div>
              </div>
              <span class="skill-badge badge-mvp">MVP</span>
            </div>
          </div>
          <p class="u-c-text-muted-mt-1p5rem-plus1">
            + {{ n.moreSkills }} more skills in the
            <a :href="url('/skills.html')" class="u-c-accent">full skill directory</a> ·
            <a :href="url('/benchmarks.html')" class="u-c-accent2">see which ones are publicly benchmarked &rarr;</a>
          </p>
        </div>
      </section>
      <section id="community">
        <div class="section-inner">
          <div class="section-label">Community</div>
          <div class="section-title">Contribute a skill</div>
          <p class="section-sub">
            If you work with genomics, proteomics, metabolomics, imaging, or clinical data — wrap your pipeline as a
            skill.
          </p>
          <div class="u-mt-2rem-d-flex-plus2">
            <a class="btn btn-primary" href="https://clawbio.ai/join/slack/" target="_blank">💬 Join the Slack</a>
            <a
              class="btn btn-secondary"
              href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md"
              target="_blank"
              >📖 Read the contribution guide</a
            >
          </div>
        </div>
      </section>
      <section id="marketplace">
        <div class="section-inner">
          <div class="section-label">Ecosystem</div>
          <div class="section-title">2,100+ skills across 9 repositories</div>
          <p class="section-sub">Open-source biology skill repos from Stanford, Imperial, and the community.</p>
          <div class="u-ox-auto-mt-2rem">
            <table class="u-w-100pc-bc-collapse-plus1">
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
                    <a
                      href="https://github.com/FreedomIntelligence/OpenClaw-Medical-Skills"
                      target="_blank"
                      class="u-c-accent2"
                      >OpenClaw-Medical-Skills</a
                    >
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
                    <a href="https://github.com/K-Dense-AI/claude-scientific-skills" target="_blank" class="u-c-accent2"
                      >claude-scientific-skills</a
                    >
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
            </table>
          </div>
          <p class="u-mt-1p25rem-ta-center">
            <a :href="url('/marketplace.html')" class="u-c-accent2-fs-0p9rem"
              >View all 9 repos in the full marketplace &rarr;</a
            >
          </p>
        </div>
      </section>
      <section id="updates" class="u-bt-1px-solid-border">
        <div class="section-inner">
          <div class="section-label">Recent Updates</div>
          <div class="section-title">Latest from the community</div>
          <div class="updates-list u-d-grid-cols-minmax-0-1fr-plus2">
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🔗</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>feat: record what a run read as lineage-ready datasets.</strong>
                  <code class="u-fs-0p85rem">result.json</code>'s <code class="u-fs-0p85rem">datasets</code> field moves
                  from a free-form dict to a list of
                  <code class="u-fs-0p85rem">{namespace, name, version}</code> entries so a lineage reader such as
                  Marquez can draw what a run read; dnasp, snp-phewas, pubmed-summariser and just-prs-mcp move onto the
                  new shape, recording PubMed and PGS Catalog with their query date and snp-phewas's data hosts by
                  origin and release, while dnasp drops its own input file, which was never a read beyond
                  <code class="u-fs-0p85rem">--input</code>. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">
                  PRs #1059, #1061, #1062, #1063, #1064 · merged · 4 December 2026
                </div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🗺️</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>docs(github): ask new-skill PRs for a Mermaid diagram.</strong> The pull request template now
                  asks new-skill submissions for a Mermaid flowchart of inputs &rarr; steps &rarr; outputs, matching
                  what the new-skill issue template already asks for; the section is deleted on every other PR.
                  Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1058 · merged · 4 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🏷️</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>feat(audit): record each forwarded flag on the skill_run span.</strong>
                  <code class="u-fs-0p85rem">skill_run</code> trace spans now carry one
                  <code class="u-fs-0p85rem">clawbio.parameter.&lt;name&gt;</code> attribute per CLI flag a run was
                  given, so a trace viewer such as Phoenix can show and filter on what shaped the run; a flag's path or
                  ID value is redacted the same way the input file already is when
                  <code class="u-fs-0p85rem">OPENINFERENCE_HIDE_INPUTS</code> is set. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1024 · merged · 4 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🚫</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>docs(agents): ban skipping, sleeping or retrying a flaky test into passing.</strong>
                  AGENTS.md's pytest conventions now say to fix a flaky test, never hide it behind a skip, a sleep or a
                  rerun; if the cause can't be found, delete the test and say why in the PR. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1022 · merged · 3 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🗂️</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>refactor(cli): move ten skills' run facts into their SKILL.md runtime blocks.</strong>
                  phylogenetics-builder, claw-metagenomics, illumina-bridge, bioqc-mcp, sample-qc-triage, gwas-prs,
                  nutrigx, prs-applicability-gate, clinical-variant-reporter and cnv-acmg-classifier each move their
                  script path, demo args and allowed flags out of the shared
                  <code class="u-fs-0p85rem">SKILLS</code> dict in <code class="u-fs-0p85rem">clawbio/cli.py</code> and
                  into their own SKILL.md; <code class="u-fs-0p85rem">clawbio run</code> and
                  <code class="u-fs-0p85rem">clawbio list</code> behave the same. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">
                  PRs #1026, #1028, #1029, #1030, #1031, #1035, #1037, #1038, #1039, #1040 · merged · 3 December 2026
                </div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🧪</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>fix(affinity-proteomics): read semicolon-separated Olink NPX exports.</strong> Olink Explore
                  software exports NPX files with <code class="u-fs-0p85rem">;</code> rather than
                  <code class="u-fs-0p85rem">,</code>, which the parser rejected as missing columns; it now detects the
                  separator from the header and reads either, with SKILL.md's input table updated to match. Contributed
                  by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1045 · merged · 3 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">📚</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>docs(snp-phewas): move reference detail from SKILL.md to references/.</strong> snp-phewas's
                  SKILL.md was 610 lines, over AGENTS.md's 500-line limit; its methodology, replication rules,
                  maintenance notes and citations move verbatim into
                  <code class="u-fs-0p85rem">references/</code> files, with SKILL.md kept to a short summary of each and
                  no behaviour change. Contributed by @madaraviv.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1047 · merged · 3 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">📊</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>test(agent_evals): run summaries with a date-and-scope gate for result tables.</strong> Adds a
                  validator and table renderer for model-evaluation run summaries that refuses to publish a figure
                  missing its date, commit, task set or scope, ahead of the routing and agentic eval tiers that will
                  write them; ships no results yet. Contributed by @mooreneural.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1008 · merged · 3 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">⚠️</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>fix(nutrigx): use the shared ClawBio disclaimer in nutrigx_report.md.</strong> The report
                  carried its own disclaimer wording instead of the exact text AGENTS.md's Safety Boundaries require,
                  which failed the nutrigx agent eval's disclaimer check; it now pulls the shared
                  <code class="u-fs-0p85rem">clawbio.common.report.DISCLAIMER</code>, the same way pharmgx-reporter
                  does. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1010 · merged · 3 December 2026</div>
              </div>
            </div>
            <div class="u-bg-bg2-b-1px-solid-border-plus5">
              <span class="u-fs-1p5rem-fsh-0">🥛</span>
              <div>
                <div class="u-fw-600-fs-0p95rem">
                  <strong>fix(nutrigx): label the rs4988235 report row by the scored call.</strong> The Lactose
                  Tolerance table labelled rs4988235 GA as Lactase Non Persistence while that row's own score and
                  recommendation said the opposite; the effect label now follows the scored call instead of defaulting
                  to the panel's direction. Contributed by @camlloyd.
                </div>
                <div class="u-c-text-muted-fs-0p85rem-plus1-2">PR #1011 · merged · 3 December 2026</div>
              </div>
            </div>
          </div>
          <p class="u-mt-1p25rem">
            <a
              href="https://github.com/ClawBio/ClawBio/pulls?q=is%3Apr+is%3Amerged"
              target="_blank"
              class="u-c-accent2-fs-0p9rem"
              >View all merged pull requests on GitHub &rarr;</a
            >
          </p>
        </div>
      </section>
      <section id="contributors" class="u-bg-bg2-bt-1px-solid-border-plus1">
        <div class="section-inner u-ta-center">
          <div class="section-title">Built in the open by a global community</div>
          <p class="u-c-text-muted-mw-660px-plus1">
            More than {{ n.contributors }} contributors from labs around the world have shipped skills, fixes, and
            benchmarks into ClawBio. Every skill is a piece of someone's domain expertise, frozen into reproducible code
            that any agent can call.
          </p>
          <div class="contrib-grid">
            <a href="https://github.com/camlloyd" target="_blank" title="Cameron Lloyd" class="u-td-none-d-flex-plus2">
              <img
                src="https://github.com/camlloyd.png?size=128"
                alt="Cameron Lloyd"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Cameron Lloyd</span>
            </a>
            <a
              href="https://github.com/jaymoore-research"
              target="_blank"
              title="Jay Moore"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/jaymoore-research.png?size=128"
                alt="Jay Moore"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Jay Moore</span>
            </a>
            <a
              href="https://github.com/YonghaoZhao722"
              target="_blank"
              title="Yonghao Zhao"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/YonghaoZhao722.png?size=128"
                alt="Yonghao Zhao"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Yonghao Zhao</span>
            </a>
            <a href="https://github.com/smoe" target="_blank" title="Steffen Möller" class="u-td-none-d-flex-plus2">
              <img
                src="https://github.com/smoe.png?size=128"
                alt="Steffen Möller"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Steffen Möller</span>
            </a>
            <a
              href="https://github.com/danilomonge"
              target="_blank"
              title="Danilo Monge"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/danilomonge.png?size=128"
                alt="Danilo Monge"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Danilo Monge</span>
            </a>
            <a
              href="https://github.com/drdaviddelorenzo"
              target="_blank"
              title="David de Lorenzo"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/drdaviddelorenzo.png?size=128"
                alt="David de Lorenzo"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">David de Lorenzo</span>
            </a>
            <a
              href="https://github.com/dalloliogm"
              target="_blank"
              title="Giovanni Dall'Olio"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/dalloliogm.png?size=128"
                alt="Giovanni Dall'Olio"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Giovanni Dall'Olio</span>
            </a>
            <a href="https://github.com/sooraj-codes" target="_blank" title="Sooraj" class="u-td-none-d-flex-plus2">
              <img
                src="https://github.com/sooraj-codes.png?size=128"
                alt="Sooraj"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Sooraj</span>
            </a>
            <a
              href="https://github.com/Babajan-B"
              target="_blank"
              title="Babajan Banaganapalli"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/Babajan-B.png?size=128"
                alt="Babajan Banaganapalli"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Babajan Banaganapalli</span>
            </a>
            <a href="https://github.com/RezaJF" target="_blank" title="Reza Jabal" class="u-td-none-d-flex-plus2">
              <img
                src="https://github.com/RezaJF.png?size=128"
                alt="Reza Jabal"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Reza Jabal</span>
            </a>
            <a
              href="https://github.com/alexharston"
              target="_blank"
              title="Alex Harston"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/alexharston.png?size=128"
                alt="Alex Harston"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Alex Harston</span>
            </a>
            <a
              href="https://github.com/boldakov"
              target="_blank"
              title="Alexander Boldakov"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/boldakov.png?size=128"
                alt="Alexander Boldakov"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">Alexander Boldakov</span>
            </a>
            <a
              href="https://github.com/romainstuder"
              target="_blank"
              title="romainstuder"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/romainstuder.png?size=128"
                alt="romainstuder"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">romainstuder</span>
            </a>
            <a href="https://github.com/madaraviv" target="_blank" title="madaraviv" class="u-td-none-d-flex-plus2">
              <img
                src="https://github.com/madaraviv.png?size=128"
                alt="madaraviv"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">madaraviv</span>
            </a>
            <a
              href="https://github.com/clinicaerus"
              target="_blank"
              title="UNIMED Consulting"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/clinicaerus.png?size=128"
                alt="UNIMED Consulting"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">UNIMED Consulting</span>
            </a>
            <a
              href="https://github.com/familygenome"
              target="_blank"
              title="familygenome"
              class="u-td-none-d-flex-plus2"
            >
              <img
                src="https://github.com/familygenome.png?size=128"
                alt="familygenome"
                width="64"
                height="64"
                loading="lazy"
                class="u-r-50pc-b-1px-solid-border-plus1"
              />
              <span class="u-fs-0p72rem-c-text-muted-plus2">familygenome</span>
            </a>
          </div>
          <div class="hero-ctas u-mt-2p8rem">
            <a class="btn btn-secondary" href="https://github.com/ClawBio/ClawBio/graphs/contributors" target="_blank"
              >See all contributors</a
            >
            <a
              class="btn btn-primary"
              href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md"
              target="_blank"
              >🧬 Add your skill</a
            >
          </div>
        </div>
      </section>
      <section class="cta-section">
        <div class="section-inner">
          <h2>Get started in 30 seconds</h2>
          <p>
            Install with pip, conda, as a Claude Code plugin, or as Agent Skills in any editor that reads them. Every
            skill includes demo data.
          </p>
          <div class="u-bg-bg2-b-1px-solid-border-plus9">
            <span class="u-c-hex"># Option 1: pip (recommended)</span><br />
            <span class="u-c-accent2">pip install clawbio</span><br />
            <span class="u-c-accent2">clawbio run pharmgx --demo</span><br /><br />
            <span class="u-c-hex"># Option 2: conda</span><br />
            <span class="u-c-accent2">conda install -c bioconda clawbio</span><br /><br />
            <span class="u-c-hex"># Option 3: Claude Code plugin</span><br />
            <span class="u-c-accent2">/plugin marketplace add ClawBio/ClawBio</span><br />
            <span class="u-c-accent2">/plugin install clawbio</span><br /><br />
            <span class="u-c-hex"># Option 4: Agent Skills (Cursor, VS Code, Codex, Zed)</span><br />
            <span class="u-c-accent2">git clone https://github.com/ClawBio/ClawBio</span><br />
            <span class="u-c-accent2">cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/</span>
          </div>
          <div class="hero-ctas">
            <a
              class="btn btn-primary u-bg-accent2-c-hex"
              href="https://luma.com/clawbio"
              target="_blank"
              rel="noopener noreferrer"
              >📅 Follow Event Calendar</a
            >
            <a class="btn btn-primary" href="https://github.com/ClawBio/ClawBio" target="_blank">⭐ Star on GitHub</a>
            <a class="btn btn-secondary" :href="url('/docs/')">📄 Documentation</a>
          </div>
        </div>
      </section>
    </main>

    <footer>
      <div class="footer-links">
        <a href="https://github.com/ClawBio/ClawBio" target="_blank">GitHub</a>
        <a href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer">📅 Events Calendar</a>
        <a href="https://clawbio.ai/join/slack/" target="_blank">Slack</a>
        <a :href="url('/docs/')">Docs</a>
        <a :href="url('/docs/research/')">Research</a>
        <a href="https://github.com/ClawBio/ClawBio/blob/main/CONTRIBUTING.md" target="_blank">Contributing</a>
        <a href="https://github.com/ClawBio/ClawBio/blob/main/LICENSE" target="_blank">MIT License</a>
        <a href="mailto:mc@manuelcorpas.com">Contact</a>
      </div>
      <p>
        🦖 ClawBio — MIT License · Built by
        <a href="https://www.linkedin.com/in/manuelcorpas" target="_blank">Manuel Corpas</a> and the community
      </p>
    </footer>
  </div>
</template>
