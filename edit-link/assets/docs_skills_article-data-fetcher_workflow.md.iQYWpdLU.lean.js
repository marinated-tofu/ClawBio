import{Et as e,at as t,n,nt as r,ot as i,st as a}from"./chunks/framework.D0DyH_Bl.js";var o=JSON.parse(`{"title":"article-data-fetcher — Workflow Diagram","description":"article-data-fetcher — Workflow Diagram.","frontmatter":{"title":"article-data-fetcher — Workflow Diagram","source":"skills/article-data-fetcher/WORKFLOW.md","description":"article-data-fetcher — Workflow Diagram."},"headers":[],"relativePath":"docs/skills/article-data-fetcher/workflow.md","filePath":"skills/article-data-fetcher/workflow.md"}`),s={name:`docs/skills/article-data-fetcher/workflow.md`},c={class:`diagram`},l={id:`diagram-55f1f9dd404dbd3e`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`2265px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 2264.3 3252.2`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-labelledby":`diagram-55f1f9dd404dbd3e-title`},u=n(s,[[`render`,function(n,o,s,u,d,f){return e(),t(`div`,null,[o[2]||=r(`h1`,{id:`article-data-fetcher-—-workflow-diagram`,tabindex:`-1`},[a(`article-data-fetcher — Workflow Diagram `),r(`a`,{class:`header-anchor`,href:`#article-data-fetcher-—-workflow-diagram`,"aria-label":`Permalink to “article-data-fetcher — Workflow Diagram”`},`​`)],-1),r(`figure`,c,[(e(),t(`svg`,l,[...o[0]||=[i("",5)]])),o[1]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart TD
    A([User Input]) --> B{Identifier type?}

    B -->|doi.org URL\\nor 10.xxx/...| C[resolve_doi\\nCrossref API\\n→ title, abstract, links, DOI]
    B -->|PMID or PMID:xxx| D[resolve_pmid\\nNCBI esummary\\n→ title, DOI from articleids]
    B -->|PMC123 or PMC URL| E[resolve_pmcid\\nFetch PMC HTML\\n→ title, DOI from meta tag,\\nfull page text + all hrefs]
    B -->|Repository URL\\ne.g. GEO / Zenodo| F[Pass URL text\\nthrough pattern scan]
    B -->|--demo flag| DEMO([Demo mode\\nGSE100866\\nSkip to file listing])

    C & D & E & F --> G[discover_accessions\\nScan text + links\\nfor known patterns]

    G --> H{Accessions\\nfound?}

    H -->|Yes| I[Fetch file listings]
    H -->|No| FB[Fallback: search\\nexternal repositories]

    FB --> FB1[DataCite API\\nrelatedIdentifier = DOI]
    FB --> FB2[Zenodo API\\nrelated_identifier = DOI\\nor title search]
    FB --> FB3[NCBI GEO eSearch\\nby PMID / DOI / title\\n→ GSE accessions]
    FB --> FB4[ENA portal search\\nstudy_doi or pubmed_id]
    FB --> FB5[Dryad API\\nq = DOI]

    FB1 & FB2 & FB3 & FB4 & FB5 --> FBM[Merge + deduplicate\\nall fallback files]
    FBM --> H2{Any files\\nfound?}
    H2 -->|No| STOP([⚠ Tell user to\\nprovide accession manually])
    H2 -->|Yes| SHOW

    I --> I1{Repo type?}
    I1 -->|GSE...| GEO[fetch_geo_files\\nParse GEO FTP\\nApache listing\\n→ filename + size]
    I1 -->|PRJNA / SRP / ERP| ENA[fetch_ena_files\\nENA Portal API\\n→ fastq / submitted FTP]
    I1 -->|10.5281/zenodo.NNN\\nor zenodo.org/records/NNN| ZEN[fetch_zenodo_files\\nZenodo REST API\\n→ files + sizes + checksums]
    I1 -->|zenodo.org/communities/X| ZCOM[fetch_zenodo_community_files\\nZenodo community API\\n→ all records + files]
    I1 -->|E-XXXX-NNN| AE[fetch_ena_files\\nArrayExpress via ENA]

    GEO & ENA & ZEN & ZCOM & AE --> SHOW

    SHOW[print_file_listing\\n─────────────────────────\\n# FILENAME SIZE DATA TYPE SOURCE\\nwith infer_data_type tags]

    SHOW --> SEL{User selects\\nfiles}
    SEL -->|number / range\\ne.g. 1,3,5-7| NUM[Select by index]
    SEL -->|extension\\ne.g. vcf,csv.gz| EXT[file_matches_types]
    SEL -->|all| ALL[All files]
    SEL -->|none / Enter| CANCEL([Download cancelled])

    NUM & EXT & ALL --> WARN{Total size\\n> 10 GB?}
    WARN -->|Yes| CONF{User confirms?}
    CONF -->|No| CANCEL
    CONF -->|Yes| DL
    WARN -->|No| DL

    DL[download_file\\nStream to disk\\nVerify MD5 checksum if available]
    DL --> UZ{--no-unzip\\nflag?}
    UZ -->|No = default| UNZIP[unzip_file\\nDecompress .gz\\nDelete original]
    UZ -->|Yes| KEEP[Keep compressed]

    UNZIP & KEEP --> OUT[Write outputs\\nmanifest.json\\nreport.md]
    OUT --> DONE([✅ Done])

    style DEMO fill:#e8f5e9,stroke:#388e3c
    style STOP fill:#ffebee,stroke:#c62828
    style CANCEL fill:#fff3e0,stroke:#e65100
    style DONE fill:#e8f5e9,stroke:#388e3c`)])],-1)]),o[3]||=i("",2)])}]]);export{o as __pageData,u as default};