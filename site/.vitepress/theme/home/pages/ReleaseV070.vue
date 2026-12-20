<script setup lang="ts">
import { url } from '../url.ts'
import '../styles/release.css'
</script>

<template>
  <div class="cb-release">
    <nav>
      <a class="nav-logo" href="https://clawbio.ai"
        ><img :src="url('/img/clawbio-logo.jpeg')" alt="ClawBio" />ClawBio</a
      >
      <div class="nav-links">
        <a href="https://clawbio.ai/#skills">Skills</a>
        <a href="https://docs.clawbio.ai">Docs</a>
        <a href="https://github.com/ClawBio/ClawBio">GitHub</a>
        <a href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0">Release notes</a>
      </div>
    </nav>

    <main id="content">
      <header class="hero">
        <div class="wrap">
          <div class="badge">Release v0.7.0 · 3 September 2026</div>
          <h1>Genomics skills, <em>in your editor</em>.<br />No bridge required.</h1>
          <p class="lede">
            Every ClawBio skill is a folder: a <strong>SKILL.md</strong> contract, the script that executes it, demo
            data and tests. Claude Code installs the library as a plugin. Cursor, VS Code, Codex and Zed now read the
            same folders directly. So the MCP server we shipped in July is retiring,
            <strong>41 pull requests</strong> of hardening ship with it, and on 25 September we are
            <a href="#meet">at the Broad</a> to build agents with you.
          </p>
          <div class="ctas">
            <a class="btn btn-primary" href="#install">Install in 30 seconds</a>
            <a class="btn btn-secondary" href="https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0"
              >Full release notes</a
            >
            <a class="btn btn-secondary" href="https://pypi.org/project/clawbio/0.7.0/">PyPI</a>
            <a class="btn btn-secondary" href="#meet">Broad Institute, 25 Sept</a>
          </div>
          <div class="hero-tile">
            <img :src="url('/img/clawbio-release-v070.png')" alt="ClawBio v0.7.0: 97 skills, 4 editors, 0 servers" />
          </div>
        </div>
      </header>

      <section id="install">
        <div class="wrap">
          <div class="label">The headline</div>
          <h2>One library, three ways in, no server in the middle</h2>
          <p>
            The skills have not changed shape. What changed is who can read them. The
            <a href="https://agentskills.io">Agent Skills</a> format ClawBio adopted at the start is now native in the
            editors people actually use, so the supported routes are these.
          </p>
          <div class="grid">
            <div class="card">
              <h3>Claude Code</h3>
              <p>
                The plugin ships the skills themselves. The manifests now track the package version, enforced by a test,
                after sitting at 0.3.0 while PyPI shipped 0.6.1.
              </p>
              <pre tabindex="0">
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio</pre>
            </div>
            <div class="card">
              <h3>Cursor, VS Code, Codex, Zed</h3>
              <p>
                All four read <code>~/.agents/skills/</code>. Copy or symlink the folders you need. Each is
                self-contained.
              </p>
              <pre tabindex="0">
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter \
        ~/.agents/skills/</pre>
            </div>
            <div class="card">
              <h3>Python, or any language</h3>
              <p>
                The CLI and the API return the same structured result and reproducibility bundle the MCP tools returned.
              </p>
              <pre tabindex="0">
pip install --upgrade clawbio
clawbio run pharmgx --demo</pre>
            </div>
          </div>
        </div>
      </section>

      <section id="meet">
        <div class="wrap">
          <div class="label">Meet us</div>
          <h2>Build your own genomic agent at the Broad</h2>
          <div class="grid">
            <div class="card">
              <h3>Friday 25 September 2026 · Broad Institute, Cambridge MA</h3>
              <p>
                9am to 4pm ET at 300 Binney Street. One day, real genomic questions, agents that do useful scientific
                work, then show the room what they found. Hosted with Mo Tanha. Seats are limited.
              </p>
              <p><a class="btn btn-primary" href="https://luma.com/clawbio-broad-2026">Register on Luma</a></p>
            </div>
            <div class="card">
              <h3>The ClawBio Slack</h3>
              <p>
                Contributors, skill authors and the people running the hackathons are in one workspace. Ask a question,
                share a skill, or find a team for Cambridge.
              </p>
              <p>
                <a
                  class="btn btn-secondary"
                  href="https://join.slack.com/t/clawbioworkspace/shared_invite/zt-46i2vb0gl-k6XHMJdUWE48odbfmONGFg"
                  >Join the Slack</a
                >
              </p>
            </div>
          </div>
        </div>
      </section>

      <section>
        <div class="wrap">
          <div class="label">Why</div>
          <h2>Retiring the MCP server</h2>
          <p>
            We built it in 0.6.0 for a room in Kendall Square that ran Cursor, Zed and VS Code and had no way to use
            ClawBio. That gap has since closed from the other side: Cursor 2.4, VS Code 1.108, Codex and Zed 1.4.2 all
            load Agent Skills from <code>~/.agents/skills/</code> without any server.
          </p>
          <p>
            A remote-call shim in front of folders the editor already reads adds a process, a dependency pin
            (<code>mcp&lt;2</code>) and a second code path, for no capability the skills lack. One contract to keep
            correct is better than two. The contract is the <code>SKILL.md</code> and the script beside it.
          </p>
          <ul class="timeline">
            <li>
              <span class="v">0.6.0</span><span>29 July: MCP server ships, stdio only, demo data by default.</span>
            </li>
            <li>
              <span class="v">0.7.0</span
              ><span
                >Today: deprecated. Every existing configuration keeps working and prints a notice on start. Nothing is
                removed.</span
              >
            </li>
            <li>
              <span class="v">0.8.0</span
              ><span
                >Removed. The <a href="https://docs.clawbio.ai/reference/mcp/">migration guide</a> stays at the same
                URL.</span
              >
            </li>
          </ul>
          <div class="note">
            Skills that wrap third-party MCP servers (<code>bioqc-mcp</code>, <code>bgpt-mcp</code>,
            <code>just-prs-mcp</code>) are unaffected. This is about ClawBio's own server only.
          </div>
        </div>
      </section>

      <section>
        <div class="wrap">
          <div class="label">Also in this release</div>
          <h2>Forty-one pull requests since 0.6.1</h2>
          <div class="grid">
            <div class="card">
              <h3>Reproducibility bundles as a shared contract</h3>
              <p>
                SHA-256 helpers live in <code>clawbio.common.checksums</code>. The scaffold now generates a working
                bundle for every new skill, and <code>equity-scorer</code>, <code>nutrigx</code> and
                <code>gwas-prs</code> write one. Every analysis can be replayed without the agent that produced it.
              </p>
            </div>
            <div class="card">
              <h3>Two new skills</h3>
              <p>
                <code>deepspot-m</code>: virtual spatial transcriptomics from H&amp;E tiles. <code>just-prs-mcp</code>:
                evidence-aware polygenic scores from VCF or WGS through a pinned local just-prs server.
              </p>
            </div>
            <div class="card">
              <h3>Fixes with clinical weight</h3>
              <p>
                <code>pharmgx-reporter</code> had three GRCh37 positions in a GRCh38 table. <code>nutrigx</code> had the
                rs4988235 lactose polarity inverted. <code>clinical-variant-reporter</code> now fails closed when a VEP
                batch fails. <code>gwas-prs</code> demo panels no longer shadow real PGS Catalog scores.
                <code>rnaseq-de</code> keeps gene IDs across the nf-core handoff and checks that LFC shrinkage matches
                the requested contrast.
              </p>
            </div>
            <div class="card">
              <h3>CI that can say no</h3>
              <p>
                The tests of any skill a PR touches now run. Skills-only PRs from new contributors are approved
                automatically. The scientific audit gates on a committed benchmark baseline, so a regression fails the
                build instead of a number in a report.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section>
        <div class="wrap">
          <div class="label">By the numbers</div>
          <h2>Where the library stands today</h2>
          <div class="stats">
            <div class="stat">
              <div class="n">97</div>
              <div class="l">Skills</div>
            </div>
            <div class="stat">
              <div class="n">50</div>
              <div class="l">CLI runnable</div>
            </div>
            <div class="stat">
              <div class="n">4,629</div>
              <div class="l">Tests</div>
            </div>
            <div class="stat">
              <div class="n">8,182</div>
              <div class="l">Galaxy tools</div>
            </div>
            <div class="stat">
              <div class="n">1,124</div>
              <div class="l">GitHub stars</div>
            </div>
            <div class="stat">
              <div class="n">48</div>
              <div class="l">Contributors</div>
            </div>
          </div>
          <p class="muted u-mt-1rem-fs-0p85rem">
            Skills and Galaxy tools from <code>skills/catalog.json</code>; tests counted from
            <code>def test_</code> definitions in the repository; stars and contributors from the GitHub API on 3
            September 2026.
          </p>
        </div>
      </section>

      <section>
        <div class="wrap">
          <div class="label">Thank you</div>
          <h2>The people who shipped this cycle</h2>
          <p>
            Six external contributors landed code between 0.6.1 and 0.7.0. Reproducibility bundles, the new skills and
            most of the clinical fixes came from them.
          </p>
          <div class="people">
            <a href="https://github.com/camlloyd">@camlloyd</a>
            <a href="https://github.com/krudo-taco">@krudo-taco</a>
            <a href="https://github.com/KalinNonchev">@KalinNonchev</a>
            <a href="https://github.com/antonkulaga">@antonkulaga</a>
            <a href="https://github.com/AmirF194">@AmirF194</a>
            <a href="https://github.com/boldakov">@boldakov</a>
          </div>
        </div>
      </section>

      <section>
        <div class="wrap">
          <div class="label">Next</div>
          <h2>What 0.8.0 owes, and how to help</h2>
          <ul>
            <li>
              0.8.0 removes the MCP server, its extra and its subcommand. If you still depend on it, say so in
              <a href="https://github.com/ClawBio/ClawBio/issues">an issue</a> before then.
            </li>
            <li>
              A skill is a folder with a contract, a script, demo data and tests. The
              <a href="https://docs.clawbio.ai/tutorials/build-a-skill/">build-a-skill tutorial</a> takes about twenty
              minutes, and every skill PR gets a domain read as well as the scanner.
            </li>
            <li>
              Validation is the point. <a href="https://github.com/ClawBio/ClawBench">ClawBench</a> is where a skill
              earns its tier, and the audit now fails the build on regression.
            </li>
          </ul>
          <div class="ctas u-mt-1p5rem">
            <a class="btn btn-primary" href="https://github.com/ClawBio/ClawBio">Star on GitHub</a>
            <a class="btn btn-secondary" href="https://docs.clawbio.ai">Read the docs</a>
          </div>
        </div>
      </section>
    </main>

    <footer>
      <div class="wrap">
        <p>
          ClawBio is MIT licensed and local-first. Nothing here sends genomic data anywhere. Written by
          <a href="https://manuelcorpas.com">Manuel Corpas</a>, 3 September 2026.
          <a href="https://clawbio.ai">clawbio.ai</a> ·
          <a href="https://github.com/ClawBio/ClawBio/blob/main/CHANGELOG.md">Changelog</a>
        </p>
      </div>
    </footer>
  </div>
</template>
