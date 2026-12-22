import{Et as e,at as t,n,nt as r,ot as i}from"./chunks/framework.DquY53n-.js";var a=JSON.parse(`{"title":"ClawBio Architecture","description":"ClawBio is a collection of modular AI agent skills for bioinformatics, designed around three principles: local-first execution, reproducible analysis, and…","frontmatter":{"title":"ClawBio Architecture","source":"docs/architecture.md","description":"ClawBio is a collection of modular AI agent skills for bioinformatics, designed around three principles: local-first execution, reproducible analysis, and…"},"headers":[],"relativePath":"docs/guide/concepts/architecture.md","filePath":"guide/concepts/architecture.md"}`),o={name:`docs/guide/concepts/architecture.md`},s={class:`diagram`},c={id:`diagram-9976e4142a91d23e`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`1670px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 1669.2 1484.4`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-describedby":`chart-desc-diagram-9976e4142a91d23e`,"aria-labelledby":`chart-title-diagram-9976e4142a91d23e`},l={class:`diagram`},u={id:`diagram-bd68b06fc0c39ecb`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`268px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 267.4 1001.2`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-describedby":`chart-desc-diagram-bd68b06fc0c39ecb`,"aria-labelledby":`chart-title-diagram-bd68b06fc0c39ecb`},d={class:`diagram`},f={id:`diagram-25b09ff2ee7d8216`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`797px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 796.2 1013.1`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-describedby":`chart-desc-diagram-25b09ff2ee7d8216`,"aria-labelledby":`chart-title-diagram-25b09ff2ee7d8216`},p=n(o,[[`render`,function(n,a,o,p,m,h){return e(),t(`div`,null,[a[6]||=i("",7),r(`figure`,s,[(e(),t(`svg`,c,[...a[0]||=[i("",6)]])),a[1]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart TD
  accTitle: How a ClawBio request runs
  accDescr: A request arrives from the clawbio CLI, the Python API or an agent host. The Bio Orchestrator or the caller picks a skill. clawbio/cli.py run_skill validates the skill and its flags, records an audit span and runs the skill script as a subprocess, optionally inside the srt sandbox. The script writes report.md, result.json, tables, figures and reproducibility files to the output folder, and the runner returns a structured result, sealed from the model when --sealed is set.

  subgraph IN["Interfaces"]
    direction LR
    CLI["clawbio CLI<br/>python clawbio.py"]
    API["Python API<br/>clawbio.run_skill()"]
    AG["Agent hosts<br/>Claude Code, OpenClaw,<br/>Hermes, Telegram"]
  end
  ORC["skills/bio-orchestrator<br/>file type, header, keywords"]
  INT["clawbio/skill_intents.py<br/>INTENTS.json descriptors"]
  subgraph RUN["Runner: clawbio/cli.py run_skill()"]
    REG["SKILLS registry<br/>+ folder skills"]
    GATE["flag allow-list,<br/>output folder"]
    AUD["audit span<br/>clawbio/common/audit.py"]
    SBX["optional srt sandbox<br/>--sandbox, no network"]
  end
  subgraph SK["skills/#lt;name#gt;/"]
    direction LR
    MD["SKILL.md<br/>contract"]
    PY["script.py<br/>+ clawbio/common helpers"]
  end
  subgraph OUT["Output folder"]
    direction LR
    REP["report.md,<br/>figures/, tables/"]
    RES["result.json"]
    RPR["reproducibility/<br/>commands.sh, checksums"]
  end
  SEAL["clawbio/privacy.py<br/>--sealed result"]
  RET["Back to the caller<br/>summary, next steps"]

  AG -->|"free text or file"| ORC
  INT -.->|"intent descriptors"| ORC
  ORC -->|"chosen skill"| REG
  CLI --> REG
  API --> REG
  REG --> GATE --> AUD --> SBX -->|"subprocess"| PY
  MD -.->|"describes"| PY
  PY --> REP
  PY --> RES
  PY --> RPR
  RES --> SEAL --> RET`)])],-1)]),a[7]||=i("",13),r(`figure`,l,[(e(),t(`svg`,u,[...a[2]||=[i("",6)]])),a[3]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart TD
  accTitle: Data flow inside one skill run
  accDescr: Input files are validated, processed, turned into results and figures, written as result.json and preferred artifacts, assembled into a Markdown report and, for skills that use the shared helpers, exported with replay commands, an environment file and checksums.

  A["Input File(s)"] --> B["Validation (file type, format, size checks)"]
  B --> C["Processing (skill-specific computation)"]
  C --> D["Results (tables, metrics, intermediate files)"]
  D --> E["Visualisation (matplotlib/seaborn figures)"]
  E --> F["Structured Output (result.json + preferred artifacts)"]
  F --> G["Report Assembly (markdown + embedded figures)"]
  G -.->|"where supported"| H["Optional Reproducibility Export (helper-backed commands, environment, checksums)"]`)])],-1)]),a[8]||=i("",21),r(`figure`,d,[(e(),t(`svg`,f,[...a[4]||=[i("",6)]])),a[5]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart TD
  accTitle: How the skill catalog and the docs site are built and deployed
  accDescr: scripts/generate_catalog.py reads every SKILL.md and the SKILLS registry in clawbio/cli.py and writes skills/catalog.json. The docs generator site/.vitepress/scripts/generate.mts turns the repository's Markdown and the catalog into VitePress pages, and VitePress builds them. The Docs site workflow builds and checks every pull request. On main, the Deploy site workflow waits for a green Docs site run, builds clawbio.ai's root pages and docs in one VitePress build (live numbers from build-time data loaders) and publishes clawbio.ai with the docs at /docs/ to GitHub Pages. Forks publish a preview to their own gh-pages branch.

  subgraph SRC["Sources"]
    direction LR
    SKMD["skills/*/SKILL.md"]
    REGY["clawbio/cli.py<br/>SKILLS registry"]
    MDS["docs/*.md, README.md,<br/>CONTRIBUTING.md, ..."]
  end
  GEN["scripts/generate_catalog.py"]
  CAT["skills/catalog.json"]
  SGEN["site/.vitepress/scripts/<br/>generate.mts"]
  VP["vitepress build<br/>site/.vitepress/dist"]
  subgraph CI["GitHub Actions"]
    direction LR
    DOCS["docs.yml: build, axe,<br/>Lighthouse, visual, guard"]
    PAGES["pages.yml on main:<br/>root pages + /docs/"]
    PREV["preview.yml on forks:<br/>gh-pages preview"]
  end
  LIVE["clawbio.ai<br/>GitHub Pages"]

  SKMD --> GEN
  REGY --> GEN
  GEN --> CAT
  CAT --> SGEN
  SKMD --> SGEN
  MDS --> SGEN
  SGEN --> VP --> DOCS
  DOCS -->|"green run required"| PAGES --> LIVE
  VP --> PREV`)])],-1)]),a[9]||=i("",8)])}]]);export{a as __pageData,p as default};