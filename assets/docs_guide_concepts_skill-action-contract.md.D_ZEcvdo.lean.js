import{Tt as e,at as t,n,nt as r,ot as i}from"./chunks/framework.Bs5pgnZD.js";var a=JSON.parse(`{"title":"Skill action contract","description":"ClawBio skills usually end by writing a report. The structured action contract lets a skill also say what can sensibly happen next.","frontmatter":{"title":"Skill action contract","source":"docs/skill-action-contract.md","description":"ClawBio skills usually end by writing a report. The structured action contract lets a skill also say what can sensibly happen next."},"headers":[],"relativePath":"docs/guide/concepts/skill-action-contract.md","filePath":"guide/concepts/skill-action-contract.md"}`),o={name:`docs/guide/concepts/skill-action-contract.md`},s={class:`diagram`},c={id:`diagram-da99e76b908fb2dc`,width:`100%`,xmlns:`http://www.w3.org/2000/svg`,style:{"max-width":`1993px`,height:`auto`,"font-family":`var(--cb-font)`,"font-size":`16px`},viewBox:`0 0 1992.7 248.8`,role:`img`,"aria-roledescription":`flowchart-v2`,"aria-labelledby":`diagram-da99e76b908fb2dc-title`},l=n(o,[[`render`,function(n,a,o,l,u,d){return e(),t(`div`,null,[a[2]||=i("",103),r(`figure`,s,[(e(),t(`svg`,c,[...a[0]||=[i("",5)]])),a[1]||=r(`details`,null,[r(`summary`,null,`Diagram source (Mermaid)`),r(`pre`,null,[r(`code`,null,`flowchart LR
    A["Skill run"] --> B["result.json"]
    B --> C["workflow_state"]
    B --> D["suggested_actions[]"]
    D --> E["Chat menu"]
    E --> F["User selects action"]
    F --> G["Stored nested request via clawbio.py run --input"]
    G --> H{"Skill validates state_id"}
    H -->|valid| I["Follow-up result"]
    H -->|stale or mismatched| J["Expired result"]`)])],-1)]),a[3]||=i("",10)])}]]);export{a as __pageData,l as default};