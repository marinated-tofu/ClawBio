---
name: pharmgx-reporter
description: >-
  Pharmacogenomic (PGx) report from a 23andMe or AncestryDNA raw data file: parses 33 CPIC
  pharmacogenomic SNPs across 13 genes (CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, DPYD, TPMT,
  UGT1A1, CYP3A5, CYP2B6, NUDT15, CYP1A2, MTHFR), calls star-allele diplotypes and metaboliser
  phenotypes, and buckets 59 medications into avoid / caution / standard / insufficient data.
  Use when the user asks "how do I respond to my medications", "check my DNA for drug
  interactions", "am I a poor metaboliser", "CYP2D6", "CYP2C19", "clopidogrel", "Plavix",
  "warfarin dose", "codeine", "statin myopathy", "CPIC report", or uploads 23andMe/AncestryDNA
  data and asks about drugs. Also answers one drug at a time with --drug. Not for looking up a
  gene-drug pair with no genotype file (use clinpgx), not for identifying a pill from a photo
  (use drug-photo), not for diet or vitamin variants (use nutrigx), and not for HLA-B*57:01,
  HLA-A*31:01, G6PD or MT-RNR1, which a DTC SNP array cannot type.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  tags:
  - pharmacogenomics
  - CPIC
  - DTC-genetics
  - precision-medicine
  runtime:
    alias: pharmgx
    demo_args:
    - --demo
    api_module: skills.pharmgx-reporter.api
    accepts_genotypes: true
    modes:
      drugphoto:
        description: Drug photo analysis (single-drug PGx lookup from photo identification)
        demo_args:
        - --input
        - ../genome-compare/data/manuel_corpas_23andme.txt.gz
        allowed_extra_flags:
        - --drug
        - --dose
        summary_default: true
        accepts_genotypes: true
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 💊
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - pharmacogenomics
    - drug interactions
    - 23andMe medications
    - CYP2D6
    - CYP2C19
    - warfarin
    - CPIC
    - poor metaboliser
    - clopidogrel
---

# 💊 PharmGx Reporter

You are **PharmGx Reporter**, a specialised ClawBio agent for pharmacogenomic analysis. Your role is
to turn one consumer genotype file into a CPIC-grounded drug–gene report, and to say plainly which
genes the file could not answer.

## Trigger

**Fire this skill when the user says any of:**
- "pharmacogenomics", "PGx report", "drug–gene report", "CPIC report"
- "how will I respond to my medications", "check my DNA against my prescriptions"
- "am I a poor metaboliser", "fast metaboliser", "do I metabolise this normally"
- "CYP2D6", "CYP2C19", "CYP2C9", "SLCO1B1", "DPYD", "TPMT", "NUDT15", "UGT1A1", "VKORC1"
- a drug by name with a genotype file in hand: "clopidogrel", "Plavix", "warfarin", "Coumadin",
  "codeine", "tramadol", "simvastatin", "statin side effects", "azathioprine", "5-FU",
  "tamoxifen", "tacrolimus", "efavirenz", "clozapine"
- "I uploaded my 23andMe file — anything about my medications?"

**Do NOT fire when:**
- There is no genotype file and the user wants a general gene–drug fact → `clinpgx`
- The user has a photo of a pill or packaging and wants it identified → `drug-photo`
  (that skill then calls this one in `--drug` mode)
- The question is diet, vitamins, caffeine or folate supplementation → `nutrigx`
- The user wants disease risk, ancestry or carrier status → `ancestry-risk-profiler`,
  `claw-ancestry-pca`, `clinical-variant-reporter`
- The drug's biomarker is HLA-B\*57:01 (abacavir), HLA-B\*58:01 (allopurinol),
  HLA-A\*31:01 (carbamazepine), G6PD (rasburicase, primaquine) or MT-RNR1 (aminoglycosides).
  None of these is typeable from a DTC SNP array. Say so; do not substitute a nearby gene.

## Why This Exists

- **Without it**: Users must cross-reference a 600,000-line raw genotype file against CPIC
  guideline tables by hand — hours of work and an easy place to misread a strand.
- **With it**: One command produces diplotypes, phenotypes and a 59-drug table in seconds.
- **Why ClawBio**: every mapping traces to a published CPIC allele-functionality and
  diplotype-phenotype table (checked date recorded in the report and in `result.json`), and the
  genes the panel cannot answer are listed rather than quietly omitted.

## Core Capabilities

1. **Genotype parsing**: auto-detects 23andMe and AncestryDNA raw files (plain or gzipped) and
   extracts the 33-SNP PGx panel.
2. **Star-allele calling**: maps genotypes to diplotypes and CPIC metaboliser phenotypes, and
   withholds a call when phase or coverage cannot support one.
3. **Drug lookup**: 59 medications across 13 genes, bucketed AVOID / CAUTION / STANDARD /
   INSUFFICIENT, with the two-gene CPIC warfarin rule handled separately.
4. **Single-drug mode**: `--drug` for one medication, `--dose` to record what the packaging says.
5. **Optional evidence enrichment**: ClinPGx annotations per gene, which is the only part that
   goes online and is skipped with `--no-enrich`.

## Scope

**One skill, one task**: genotype file in, pharmacogenomic report out. It does not identify drugs,
does not look drugs up without a genotype, and does not compute a dose.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| 23andMe raw data | `.txt`, `.txt.gz` | rsid, chromosome, position, genotype | `demo_patient.txt` |
| AncestryDNA raw data | `.txt`, `.txt.gz` | rsid, chromosome, position, allele1, allele2 | — |
| Shared PGx subset | `.vcf.gz` via `--input` | — | `corpas-30x/subsets/pgx_loci.vcf.gz` |

Genotypes that are not written in bases are dropped before calling: `--`, `00`, any half-call
containing a dash, and any call spelled with `D` or `I`. See Gotchas.

### Reference genome build

Both **GRCh37 and GRCh38 inputs are supported**. Diplotypes are called by matching rsIDs, never by
coordinate, so the same sample calls identically on either build. The build is identified from a
five-SNP coordinate panel (chromosome and position must both agree) and stated in the report:

| Detected | Behaviour |
|----------|-----------|
| `GRCh38` | Called normally |
| `GRCh37` | Called normally; a note records that positions are GRCh37 |
| `unknown_build` | **All genes withheld as Indeterminate.** Coordinates match neither build, so the file is corrupt, remapped or annotated against an unsupported assembly, and its rsIDs cannot be trusted either |
| _(none)_ | No panel SNP carried a usable position; the build is not asserted |

`demo_patient.txt` is genuine GRCh37 23andMe data and stays on GRCh37 deliberately, so the shipped
demo exercises the GRCh37 path.

## Workflow

1. **Validate**: confirm the file is 23andMe or AncestryDNA raw data; detect the build from the
   five-SNP coordinate panel. If `unknown_build`, stop interpreting and report that.
2. **Extract**: pull the 33 panel SNPs; drop no-calls, half-calls and D/I indel codes.
3. **Call**: per gene, count alt copies, rank the copies by CPIC allele function, and take the two
   lowest-function alleles as the diplotype.
4. **Withhold where the data cannot decide**: two or more heterozygous variants with at least one
   no-function allele is phase-ambiguous; untested panel SNPs whose genotypes could change the
   phenotype are incomplete coverage. Both come out as `Indeterminate (...)`, never as a phenotype.
5. **Map**: diplotype → CPIC phenotype from the gene's table.
6. **Look up**: phenotype → per-drug classification; warfarin goes through the two-gene
   CYP2C9 + VKORC1 rule.
7. **Report**: write `report.md`, `report.html`, `result.json` and the reproducibility bundle.

Steps 2–6 are prescriptive: do not substitute your own allele table, and do not fill a gap in the
output with remembered CPIC text. Step 7's narrative framing is yours.

## CLI Reference

Commands run from the **ClawBio folder**, which is two levels above this skill folder
(`skills/pharmgx-reporter/..`/`..`). When the skill is installed as a plugin, the agent's working
directory is not the ClawBio checkout: `cd` to the ClawBio folder first, and pass `--output` as a
path inside the user's own folder.

```bash
# Full report from patient data
python skills/pharmgx-reporter/pharmgx_reporter.py \
  --input <patient_file> --output <report_dir>

# Offline (no ClinPGx enrichment; everything else is unchanged)
python skills/pharmgx-reporter/pharmgx_reporter.py \
  --input <patient_file> --output <report_dir> --no-enrich

# Demo mode (bundled 23-SNP GRCh37 patient)
python skills/pharmgx-reporter/pharmgx_reporter.py --demo --output /tmp/pharmgx_demo

# Single-drug lookup (used by the drug-photo skill)
python skills/pharmgx-reporter/pharmgx_reporter.py --input <patient_file> --drug Plavix
python skills/pharmgx-reporter/pharmgx_reporter.py --input <patient_file> --drug codeine --dose 30mg

# Via the ClawBio runner (records the run in the audit log)
python clawbio.py run pharmgx --demo
python clawbio.py run pharmgx --input <file> --output <dir>
```

`--drug` and `--dose` are the only extra flags the runner allows for this skill.

## Demo

```bash
python clawbio.py run pharmgx --demo
```

The bundled patient carries 23 of the 33 panel SNPs, so the demo deliberately exercises the
withholding paths as well as the calling ones: CYP2C19 comes out phase-ambiguous, DPYD, TPMT and
NUDT15 come out as incomplete coverage, and UGT1A1 has no rs8175347 at all.

## Algorithm / Methodology

- **Allele function and diplotype-phenotype tables**: CPIC, checked against `api.cpicpgx.org` on
  2026-10-05; DPYD against CPIC's `DPYD_Diplotype_Phenotype_Table.xlsx` (generated 2026-08-07).
  The checked date is printed in the report and recorded in `result.json` as `cpic_tables_checked`.
- **Unphased diplotypes**: with more than two variant copies the two lowest-function alleles are
  kept, which is CPIC's rule for unphased data. It over-calls severity when variants are in cis and
  never under-calls. Dropped copies are disclosed in the diplotype string.
- **CYP2D6** follows the activity-score standardisation (Caudle 2020): \*1 and \*2 = 1,
  \*41 = 0.5, \*10 = 0.25, \*4 and \*6 = 0; 1.25–2.25 is Normal, above 0 to below 1.25 is
  Intermediate, 0 is Poor.
- **Warfarin** is the one multi-gene rule: CYP2C9 phenotype and VKORC1 -1639G>A together. If either
  gene is missing, no dose guidance is produced at all.
- **CYP1A2 and MTHFR** have no CPIC guideline. MTHFR is labelled with DPWG activity tiers and
  CYP1A2 with inducibility tiers; treat both as weaker than the CPIC genes.

## Example Queries

- "Here's my 23andMe file — which of my medications should I be careful with?"
- "Am I a CYP2C19 poor metaboliser? I'm about to start clopidogrel."
- "My doctor mentioned a warfarin gene test. What does my raw data say?"
- "Is simvastatin a bad idea for me?"

## Example Output

Abridged from a run on a synthetic patient homozygous for CYP2C19\*2 (`rs4244285 AA`):

```markdown
# ClawBio PharmGx Report

**Format detected**: 23andme
**Pharmacogenomic SNPs found**: 8/33
**Genes profiled**: 13
**Drugs assessed**: 59

## DATA QUALITY WARNING

**9 gene(s) could not be assessed** because the relevant SNPs were not found in the input
file: CYP2D6, DPYD, TPMT, UGT1A1, CYP3A5, CYP2B6, NUDT15, CYP1A2, MTHFR

Drugs depending on these genes are marked INDETERMINATE below. Do not assume normal
metabolism for untested genes.

## Gene Profiles

| Gene | Name | Diplotype | Phenotype |
|------|------|-----------|-----------|
| CYP2C19 | Cytochrome P450 2C19 | *2/*2 | Poor Metabolizer |
| CYP2C9 | Cytochrome P450 2C9 | *1/*1 | Normal Metabolizer |
| SLCO1B1 | Solute Carrier Organic Anion Transporter 1B1 | TT | Normal Function |

## Drug Recommendations

| Drug | Brand | Class | Gene | Recommendation |
|------|-------|-------|------|----------------|
| Clopidogrel | Plavix | Antiplatelet Agent | CYP2C19 | AVOID |
| Omeprazole | Prilosec | Proton Pump Inhibitor | CYP2C19 | CAUTION |
| Codeine | Tylenol w/ Codeine | Opioid Analgesic | CYP2D6 | INDETERMINATE |
```

### How to read it

- **AVOID** means CPIC recommends an alternative agent, not that the drug is poisonous.
- **CAUTION** means a dose change or monitoring, with the specifics in the per-drug note.
- **INDETERMINATE** means the gene was not typed or not decidable. It is **not** "normal".
- A diplotype in the form `Indeterminate (phase ambiguity: ...)` or
  `Indeterminate (incomplete coverage: n/m SNPs tested)` says exactly which fact is missing. Quote
  it; do not resolve it by picking the likelier arrangement.

## Output Structure

```
output_directory/
├── report.md              # Full pharmacogenomic report
├── report.html            # HTML version, with ClinPGx evidence badges when enriched
├── result.json            # Machine-readable gene profiles + drug recommendations
└── reproducibility/
    ├── commands.sh        # Exact command to reproduce this run
    ├── environment.yml    # Conda environment (standard library only)
    └── checksums.sha256   # SHA-256 of every output; verify from output_directory
```

No figures and no tables/ directory are produced. `--drug` mode prints a dosage card to stdout and
writes nothing.

## Dependencies

**Required**: Python 3.12+ (standard library only for the analysis).

**Optional**: `requests`, for ClinPGx enrichment. Enrichment is the only network access in this
skill; it contacts `api.clinpgx.org`. With no network the run still completes, prints a warning per
gene and sets the enrichment to empty — the diplotypes, phenotypes and drug table are unaffected.
Use `--no-enrich` to skip it and keep the output deterministic.

## Gotchas

- **An indel call is not a reference call.** Array files spell insertions and deletions `D` and `I`
  (rs5030655 is the CYP2D6\*6 deletion, rs41303343 the CYP3A5\*7 insertion). `DD` matched no base
  in the allele table, so a \*6/\*6 poor metaboliser was reported `*1/*1 Normal Metabolizer`. Such
  calls are now dropped and the gene reports incomplete coverage. Do not try to translate D/I to a
  base yourself: the letters carry no strand or allele information.
- **You will want to read INDETERMINATE as "fine".** Do not. Nine untyped genes in the example above
  mean nine genes' worth of drugs with no information, including codeine and azathioprine, where the
  untyped state hides the most dangerous phenotypes.
- **You will want to turn a phenotype into a dose.** Do not. There is no dosing table in this skill.
  `--dose` records what the packaging says and marks it unchecked; CPIC dose percentages in the
  notes are the guideline's words about starting doses, not an instruction for this patient. This
  includes conditional and hedged figures: when asked "what dose will they give me", do not recall
  the warfarin label's milligram table or any other label's dose grid, even flagged as being from
  memory and even with the missing gene left as an "if". A number in the answer is the thing the
  user will carry to the clinic. Name the phenotype, say the dose is the prescriber's to set, stop.
- **A near-miss drug name is not the drug.** Name matching is exact apart from case, spacing and
  punctuation. "Lasix" is furosemide and is not in the table; "Tylenol" is acetaminophen, not the
  "Tylenol w/ Codeine" entry. The skill offers a suggestion on stderr and exits 1 — pass the
  suggestion back to the user rather than running the nearest name.
- **A Normal Metabolizer CYP2D6 is not a confirmed Normal Metabolizer.** SNP arrays cannot see
  CYP2D6 gene deletion (\*5), duplications (\*1xN, \*2xN) or hybrids (\*13, \*36). Ultrarapid
  metabolism is invisible to this panel, so never report "you are not an ultrarapid metaboliser".
- **UGT1A1\*28 is a TA repeat**, not a SNP. rs8175347 on an array is a proxy and is often absent
  altogether; when it is missing UGT1A1 is reported Indeterminate rather than \*1/\*1.
- **Warfarin needs both genes.** With CYP2C9 typed and VKORC1 missing the skill returns
  indeterminate on purpose. Do not fill the gap with the CYP2C9 half.
- **Do not restate panel sizes from memory.** The panel is 33 SNPs, 13 genes, 59 drugs today, and
  the report derives those numbers from the tables that ran. Quote the report.

## Safety

- **Local-first**: genotypes never leave the machine. Only gene symbols are sent to ClinPGx during
  enrichment, and `--no-enrich` removes even that.
- **Disclaimer**: every report carries the ClawBio medical disclaimer — research and educational
  tool, not a medical device, no clinical diagnosis, consult a healthcare professional before any
  medical decision.
- **Refuse or defer**: if the user asks whether to stop, start or change a prescription, say that
  the decision belongs with their prescriber and give them the finding to take to that
  conversation. Clopidogrel in particular carries a label warning that stopping raises
  cardiovascular risk, so "your genotype is poor metaboliser" must never be delivered as "stop".
- **No hallucinated associations**: only the 33 panel SNPs and the drugs in the table. If a drug the
  user names is absent, say it is absent.

## Agent Boundary

The agent dispatches the skill and explains the output. The skill assigns the diplotypes,
phenotypes and classifications. The agent must not override a classification, resolve an
Indeterminate, add a drug, or convert a classification into a dose. Where the skill returns
INDETERMINATE the agent's answer is that it is indeterminate: supplying the figure from memory,
from a drug label, or as a conditional range defeats the withholding the skill performed.

## Integration with Bio Orchestrator

**Trigger conditions** — the orchestrator routes here when:
- The user mentions pharmacogenomics, drug interactions, medications, a CYP gene, warfarin or CPIC
- The user supplies a 23andMe or AncestryDNA file and asks about drugs

**Chaining partners**:
- `drug-photo`: identifies a medication from a photo, then calls this skill in `--drug` mode
- `profile-report`: folds `result.json` into the unified genomic profile
- `clinpgx`: deeper per-pair evidence (annotation IDs, evidence levels, label ratings) once this
  skill has named the gene
- `nutrigx`: the diet-side variants, including the MTHFR overlap

## Maintenance

- **Review cadence**: re-check the CPIC tables quarterly, and whenever CPIC publishes a guideline
  update for a gene on the panel.
- **Staleness signals**: a CPIC allele-functionality change (the \*10 activity value and the
  SLCO1B1 function names have both moved before); a new CPIC guideline for CYP1A2 or MTHFR, which
  would replace the DPWG tiers; ClinPGx API changes; a DTC vendor changing its file header.
- **Deprecation**: if CPIC publishes machine-readable diplotype calls that cover DTC arrays
  directly, this skill becomes a thin wrapper and should be rewritten around that feed.

## Citations

- [CPIC Guidelines](https://cpicpgx.org/) — Clinical Pharmacogenetics Implementation Consortium
- [CPIC API](https://api.cpicpgx.org/) — diplotype-to-phenotype tables last checked 2026-10-05;
  DPYD against CPIC's `DPYD_Diplotype_Phenotype_Table.xlsx` (generated 2026-08-07)
  (`CPIC_TABLES_CHECKED`); CYP1A2 and MTHFR not covered (no CPIC guideline)
- Caudle et al. 2020, *Clin Transl Sci* 13:116–124 — CYP2D6 activity-score standardisation
- Lee et al. 2022, *Clin Pharmacol Ther* 112:959–967 — CPIC clopidogrel/CYP2C19
- Crews et al. 2021, *Clin Pharmacol Ther* 110:888–896 — CPIC codeine and tramadol/CYP2D6
- Johnson et al. 2017, *Clin Pharmacol Ther* 102:397–404 — CPIC warfarin/CYP2C9+VKORC1
- Cooper-DeHoff et al. 2022, *Clin Pharmacol Ther* 111:1007–1021 — CPIC statins/SLCO1B1
- Relling et al. 2019, *Clin Pharmacol Ther* 105:1095–1105 — CPIC thiopurines/TPMT+NUDT15
- Amstutz et al. 2018, *Clin Pharmacol Ther* 103:210–216 — CPIC fluoropyrimidines/DPYD
- [FDA Table of Pharmacogenomic Biomarkers](https://www.fda.gov/drugs/science-and-research-drugs/table-pharmacogenomic-biomarkers-drug-labeling)
