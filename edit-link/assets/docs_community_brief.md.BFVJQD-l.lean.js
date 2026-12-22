import{Et as e,at as t,n,nt as r,ot as i}from"./chunks/framework.D0DyH_Bl.js";var a=JSON.parse(`{"title":"ClawBio Brief","description":"Use this brief to explain ClawBio to collaborators, researchers, workshop organisers, and funders.","frontmatter":{"title":"ClawBio Brief","source":"docs/CLAWBIO-BRIEF.md","description":"Use this brief to explain ClawBio to collaborators, researchers, workshop organisers, and funders."},"headers":[],"relativePath":"docs/community/brief.md","filePath":"community/brief.md"}`),o={name:`docs/community/brief.md`},s={class:`diagram`},c={id:`diagram-deb32daf26524e0a`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`465px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 464.6 862`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-labelledby":`diagram-deb32daf26524e0a-title`},l=n(o,[[`render`,function(n,a,o,l,u,d){return e(),t(`div`,null,[a[2]||=i("",21),r(`figure`,s,[(e(),t(`svg`,c,[...a[0]||=[i("",5)]])),a[1]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart TD
    request["User request or input file"]
    classified["Input and intent classified"]
    selected["Suitable skill selected"]
    launched["Skill run launched"]
    analysed["Domain analysis completed"]
    artifacts["Report + tables + figures + reproducibility bundle"]

    request -->|"Bio Orchestrator detects file type, headers, and intent"| classified
    classified -->|"Bio Orchestrator selects a suitable skill from the registry"| selected
    request -->|"User names a skill directly via CLI/API"| launched
    selected -->|"clawbio.py validates the selected skill and allowed flags"| launched
    launched -->|"Specialist skill script runs its documented method"| analysed
    analysed -->|"Specialist skill writes its outputs"| artifacts`)])],-1)]),a[3]||=i("",27)])}]]);export{a as __pageData,l as default};