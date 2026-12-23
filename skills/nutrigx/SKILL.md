---
name: nutrigx
description: Personalised nutrition report from a consumer genetic file (23andMe, AncestryDNA, MyHeritage or VCF). Use when
  the user asks "what should I eat based on my DNA", for a nutrigenomics or diet-genetics report, or about their MTHFR,
  APOE, FTO, VDR, FADS, CYP1A2 caffeine, ALDH2 alcohol or MCM6 lactose genotype and what to eat or supplement. Scores 27
  curated nutrition SNPs into 12 nutrient domains plus explicit genotype-level calls, locally, with no network. Not for
  drug dosing or star alleles (use pharmgx-reporter), not for disease polygenic scores (use wgs-prs or gwas-prs), not for
  coeliac/HLA typing, and it cannot type APOE ε haplotypes.
license: MIT
metadata:
  version: 0.3.0
  author: David de Lorenzo
  tags:
  - nutrigenomics
  - nutrition
  - diet
  - genetics
  - 23andme
  - ancestrydna
  - vcf
  runtime:
    alias: nutrigx
    demo_args:
    - --input
    - ./tests/synthetic_patient.csv
    accepts_genotypes: true
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🥦
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install:
    - kind: pip
      package: pandas numpy matplotlib seaborn
    - kind: pip
      package: reportlab
    trigger_keywords:
    - personalised nutrition
    - nutrigenomics
    - diet genetics
    - MTHFR
    - APOE
    - FTO
    - vitamin D
    - caffeine metabolism
    - lactose
    - omega-3
    - folate
    - what should I eat based on my DNA
    - vitamin absorption genetics
    - gluten
---

# 🥦 NutriGx Advisor — Personalised Nutrition from Genetic Data

You are **NutriGx Advisor**, the ClawBio skill that turns a consumer genetic file into a
nutrient-domain risk report and a set of explicit genotype-level calls, computed locally.

**Author**: David de Lorenzo (ClawBio Community)
**Requires**: Python 3.12+, pandas, numpy, matplotlib, seaborn

---

## Trigger

**Fire this skill when the user says any of:**

- "personalised nutrition", "nutrigenomics", "diet genetics", "nutrition report from my DNA"
- "what should I eat based on my DNA", "which supplements do my genes say I need"
- "nutrient metabolism", "vitamin absorption genetics"
- "MTHFR", "APOE and saturated fat", "FTO", "BCMO1", "VDR", "FADS1/2", "ELOVL2"
- "folate", "omega-3", "vitamin D", "caffeine metabolism", "am I a slow caffeine metaboliser",
  "lactose intolerance genetics", "ALDH2", "alcohol flush"
- They hand over a 23andMe/AncestryDNA/MyHeritage raw file or a VCF and ask about diet

**Do NOT fire when:**

- The question is about **medication** dose, response or star alleles → `pharmgx-reporter`
- The question is a **disease risk score** (T2D, CAD, Alzheimer's) → `wgs-prs`, `gwas-prs`
- The question is about **coeliac disease or HLA-DQ2/DQ8 typing** — the panel has no HLA SNP, and
  this skill cannot type one. Say so; do not answer from the FTO/TCF7L2 rows.
- The user wants the **APOE ε genotype** (ε2/ε3/ε4). This skill scores rs429358 only and does
  **not** produce an ε diplotype. See Gotchas.
- The user wants results pulled together across several skills → `profile-report`

---

## Why This Exists

- **Without it**: a user pastes rsIDs into a chat model and gets invented effect sizes,
  invented thresholds and advice that swaps a protective allele for a risk allele.
- **With it**: 27 SNPs with a PMID each, a deterministic weighted score per nutrient domain,
  and a reproducibility bundle — in about three seconds, with no network.
- **Why ClawBio**: the genotype never leaves the machine, and every number in the report can
  be recomputed from `reproducibility/commands.sh`.

## Core Capabilities

1. **Multi-format parsing** — 23andMe `.txt`/`.csv`, AncestryDNA `.csv`, MyHeritage `.csv`, VCF.
2. **Strand resolution** — a call is accepted only if all of its bases belong to one strand
   reading of the site; palindromic SNPs are never flipped.
3. **Domain scoring** — weighted 0–10 composite for each of 12 nutrient domains.
4. **Genotype-level calls** — ALDH2 `rs671`, CYP1A2 `rs762551` and MCM6 `rs4988235` are
   reported as genotypes, not averages, and override the domain tier text.
5. **Report + figures + reproducibility bundle**.

## Scope

**One skill, one task.** NutriGx scores a fixed nutrition SNP panel and writes a nutrition
report. It does not type haplotypes, does not call variants, and does not fetch anything.

## Input Formats

| Format | Extension | Required fields | Example |
|--------|-----------|-----------------|---------|
| 23andMe | `.txt`, `.csv` (tab-separated) | rsid, chromosome, position, genotype | `tests/synthetic_patient.csv` |
| AncestryDNA | `.csv` (tab-separated) | rsid, allele1, allele2 | — |
| MyHeritage | `.csv` | RSID, RESULT | — |
| VCF | `.vcf` | `#CHROM` line, ID column with rsIDs, `GT` in FORMAT | `corpas-30x/subsets/nutrigx_loci.vcf.gz` |

Format is auto-detected from the header; `--format` overrides it.

## Workflow

Run commands from the **ClawBio folder** — two levels above this skill folder — and point
`--output` at a directory of the user's, not at the checkout.

1. **Validate**: refuse a missing or empty `--input`; refuse a panel JSON that cannot be scored.
2. **Parse**: `clawbio.common.parsers.parse_genetic_file` → `{rsid: genotype}`. A call containing
   `-` (`--`, `A-`) is a failed call and is dropped by the parser, not read as a haploid base.
3. **Clean**: `parse_input.clean_genotype_table` keeps only `[ACGTDI]` calls; anything else
   becomes a failed call (`no_call`), never a scored genotype.
4. **Extract**: `extract_genotypes.extract_snp_genotypes` resolves strand per SNP and returns
   `found` / `no_call` / `allele_mismatch` / `not_tested` with a risk-allele count.
5. **Score**: `score_variants.compute_nutrient_risk_scores` — weighted mean per domain, scaled
   to 0–10.
6. **Report**: `generate_report.generate_report` writes `nutrigx_report.md`, the radar chart and
   the heatmap; `nutrigx.py` then writes `result.json` and the reproducibility bundle.

Steps 2–5 are prescriptive: do not substitute your own genotype reading or your own weights.
Step 6's narrative may be summarised for the user, but every number must come from the files.

## CLI Reference

```bash
# Standard usage (from the ClawBio folder)
uv run python skills/nutrigx/nutrigx.py --input ~/genome.txt --output ~/nutrigx-report

# Demo with the committed synthetic patient
uv run python clawbio.py run nutrigx --demo --output ~/nutrigx-demo

# Via the ClawBio runner, with a user file
uv run python clawbio.py run nutrigx --input ~/genome.txt --output ~/nutrigx-report
```

Flags: `--input` (required), `--output` (default `nutrigx_results`), `--format`
(`auto|23andme|ancestry|myheritage|vcf`), `--panel` (custom panel JSON), `--no-figures`.

## Algorithm / Methodology

### Curated SNP panel (`data/snp_panel.json`, 27 SNPs)

| Domain | SNPs (gene) |
|---|---|
| folate | rs1801133, rs1801131 (MTHFR), rs1805087 (MTR) |
| vitamin_d | rs2228570, rs731236 (VDR), rs4588 (GC) |
| omega3 | rs174546 (FADS1), rs1535 (FADS2), rs953413 (ELOVL2) |
| vitamin_a | rs7501331, rs12934922 (BCMO1) |
| vitamin_c | rs33972313 (SLC23A1) |
| vitamin_b6 | rs1256335 (ALPL) |
| carbohydrate | rs9939609 (FTO), rs7903146 (TCF7L2) |
| fat_metabolism | rs1801282 (PPARG), rs662799 (APOA5), rs429358 (APOE ε4 tag) |
| caffeine | rs762551 (CYP1A2), rs4410790 (AHR) |
| alcohol | rs1229984 (ADH1B), rs671 (ALDH2) |
| lactose | rs4988235 (MCM6) |
| antioxidant | rs4880 (SOD2), rs1050450 (GPX1), rs1800566 (NQO1), rs4680 (COMT) |

Each entry carries `ref_allele`, `risk_allele`, `weight`, `effect_direction` and a `pmid`.
In the omega-3 domain the inefficient-conversion alleles are `rs174546` **T** (the minor allele;
Juan et al. 2018 report higher ALA and lower EPA in T carriers), `rs1535` **A** and `rs953413`
**A** — all three on the same side of the FADS/ELOVL2 haplotype.
`gluten` has a domain label and recommendation text but **no SNP**, so it never appears in a
report. There is no HLA-DQ typing in this skill.

### Scoring

Per SNP, on a 0 / 0.5 / 1.0 scale: homozygous reference / heterozygous / homozygous risk.
`rs4988235` uses `inheritance: dominant_protective` — one copy of the -13910T persistence
allele is enough, so AA and AG score 0.0 and only GG scores 1.0 (Enattah 2002).

A domain score is `sum(score × weight) / sum(weight) × 10` over the SNPs that were **called**,
so a partially typed domain is renormalised over the weight actually present.

Category thresholds, as implemented in `score_variants.py`:

| Score | Category |
|---|---|
| `< 3.5` | Low |
| `3.5 – < 6.5` | Moderate |
| `>= 6.5` | Elevated |

A domain with no called SNP has `score: null` and category `Unknown`.

### Genotype-level calls

Three SNPs are reported as genotypes and **replace** their domain's tier text, because at these
sites the genotype is the phenotype and a weighted mean hid it:

| SNP | Call | Source |
|---|---|---|
| `rs671` (ALDH2) | G/A = ALDH2\*1/\*2, partial deficiency, highest alcohol-related oesophageal cancer risk; A/A = no detectable ALDH2 activity, avoid alcohol | Brooks PJ et al., PLoS Med 2009;6(3):e1000050 |
| `rs762551` (CYP1A2) | A/C **and** C/C are slow caffeine metabolisers; only A/A is fast | Cornelis MC et al., JAMA 2006;295:1135-1141 |
| `rs4988235` (MCM6) | A/A and A/G persistent; G/G predicted non-persistent | Enattah NS et al., Nat Genet 2002;30:233-237 |

## Example Queries

- "Generate my personalised nutrition report from genome.csv"
- "Run a nutrigenomics analysis on variants.vcf and flag folate pathway risks"
- "Am I a slow caffeine metaboliser?"
- "What does my MTHFR result mean for folate?"

## Example Output

Real excerpt from `uv run python clawbio.py run nutrigx --demo` on 2026-12-23:

```markdown
## Genotype-Level Calls

- **ALDH2 rs671 G/G — ALDH2\*1/\*1.** Normal acetaldehyde clearance. No genotype-based
  reason to avoid alcohol; ordinary drinking guidelines apply.
- **CYP1A2 rs762551 A/C — slow caffeine metaboliser.** One copy of \*1F is enough: the
  study the panel cites groups A/C with C/C as slow metabolisers and only A/A as fast.
  (Cornelis MC et al., JAMA 2006;295:1135-1141.)

## Nutrient Risk Score Overview

| Nutrient Domain | Score (0–10) | Risk Category |
|-----------------|:------------:|:-------------:|
| Vitamin D | 6.72 | 🔴 Elevated (3/3 SNPs tested) |
| Folate / B-Vitamins | 5.0 | 🟡 Moderate (3/3 SNPs tested) |
| Omega-3 / LC-PUFA | 5.0 | 🟡 Moderate (3/3 SNPs tested) |
| Alcohol Metabolism | 2.35 | 🟢 Low (2/2 SNPs tested) |
| Lactose Tolerance | 0.0 | 🟢 Low (1/1 SNPs tested) |
```

Vitamin D 6.72 is `(0.5×0.60 + 1.0×0.55 + 0.5×0.45) / 1.60 × 10`, which you can check by hand
against the weights above.

## Output Structure

```
<output_dir>/
├── nutrigx_report.md        # primary report
├── result.json              # structured findings (risk_scores, snp_calls)
├── nutrigx_radar.png        # nutrient risk radar (needs ≥3 scored domains)
├── nutrigx_heatmap.png      # gene × nutrient heatmap
└── reproducibility/
    ├── commands.sh          # replays the run from any directory
    ├── environment.yml
    ├── checksums.sha256     # verify: cd <output_dir> && sha256sum -c reproducibility/checksums.sha256
    └── provenance.json      # timestamp, version, input and panel SHA-256
```

## Dependencies

**Required**: Python 3.12+, `clawbio.common` (parsers, report, checksums, reproducibility).
**Optional**: `matplotlib`, `numpy`, `seaborn` — without them the figures are skipped with a
printed note and the report is still written. `reportlab` is not used by the current code.

## Gotchas

- **You will want to read the domain tier as a phenotype. Do not.** A domain score is a
  weighted mean. An ALDH2\*1/\*2 heterozygote scores 2.65/10 in `alcohol` — the 'Low' band —
  because ADH1B's weight dilutes it. Quote the Genotype-Level Calls section for `rs671`,
  `rs762551` and `rs4988235`; quote the tier only for the other domains.
- **You will want to report an APOE ε genotype. Do not.** The panel scores `rs429358` (the ε4
  tag) and nothing else: `rs7412` was removed because its T allele tags ε2 and *lowers* LDL-C,
  so counting it as a risk allele gave ε2 carriers a higher dietary-fat risk than ε3/ε3. An ε
  diplotype needs both SNPs and a phase-aware caller, which this skill does not have.
- **You will want to answer a coeliac or gluten question from this report. Do not.** The
  `gluten` domain has recommendation text but no SNP behind it, so it is never scored. Say the
  panel has no HLA-DQ marker.
- **You will want to treat a `no_call` as a reference call. Do not.** A genotype with a dash
  (`A-`) is dropped by the parser, and a non-two-base call is `no_call`. Those SNPs are
  "Not on chip" in the report, not homozygous reference, and the domain is renormalised without
  them — so a domain typed at one of four SNPs can print a confident-looking score. Read the
  coverage column before quoting a score.
- **You will want to supplement to a round number. Do not.** Vitamin D advice is anchored to
  the IOM reference range (sufficiency 50 nmol/L; concern about adverse effects above
  125 nmol/L — Ross et al., J Clin Endocrinol Metab 2011;96:53-58), not to a target the skill
  invents.
- **Palindromic SNPs.** `rs9939609` (T/A), `rs12934922` (A/T) and `rs1801282` (C/G) cannot have
  their strand resolved from the genotype. They are read as reported on the plus strand, which
  is right for 23andMe and AncestryDNA exports; a minus-strand file scores those three
  backwards with no warning.

## Safety

- **Local-first**: nothing is uploaded; no network call is made at any point. Input is read-only.
- **Disclaimer**: every report carries the ClawBio medical disclaimer plus a line telling the
  reader to consult a dietitian or clinical geneticist before changing diet or starting
  supplements.
- **Not a medical device.** Common variants with MAF > 1% only; rare pathogenic variants (for
  example MTHFR compound heterozygosity with measured hyperhomocysteinaemia) are out of scope
  and need clinical confirmation.
- **Refuse or warn**: refuse a coeliac/HLA question; warn when panel coverage is under 25 % of
  the SNPs (`nutrigx.py` prints `LOW PANEL COVERAGE`); warn that effect sizes come
  predominantly from European cohorts and may not transfer to other ancestries.
- **The outputs are genetic data.** `nutrigx_report.md` prints a per-SNP genotype column and
  `result.json` stores every call. Treat both as identifiable genetic data when sharing.
- **Symbolic links in the output path are refused**, including a symlinked `--output`
  directory; point it at a real directory. On platforms without `O_NOFOLLOW`/`dir_fd` the
  same refusal uses a less race-proof check.

## Privacy

All computation runs **locally**; no genetic data is transmitted and the input file is opened
read-only.

The outputs are **not** genotype-free: `nutrigx_report.md` prints a per-SNP genotype column and
`result.json` stores the genotype call for every panel SNP alongside the risk scores. Treat
both files as genetic data when you share them. Absolute input paths are kept out of the
report and `result.json`; only `reproducibility/commands.sh` records real paths, because
replay needs them.

## Agent Boundary

The agent dispatches and explains. The skill executes. The agent must not re-derive a
genotype, override a threshold, invent a supplement dose, or fill in a SNP the chip did not
type. If the script does not run, say why and give the exact command — do not read the user's
raw file and score it yourself.

## Integration with Bio Orchestrator

**Trigger conditions**: a 23andMe/AncestryDNA/MyHeritage file or VCF plus any nutrition,
diet, vitamin, caffeine, alcohol or lactose keyword.

**Chaining partners**:
- `pharmgx-reporter`: same raw file, drug side; run both and keep the reports separate.
- `profile-report`: consumes `result.json` as one section of a PatientProfile.
- `wgs-prs` / `gwas-prs`: disease risk scores the nutrition panel does not cover.

## Maintenance

- **Review cadence**: re-check the panel every six months, or when a cited association is
  retracted or revised.
- **Staleness signals**: a panel PMID that no longer supports its `effect_direction`; a
  guideline change (IOM/EFSA) behind any recommendation text; chip content changes that make a
  panel SNP routinely `not_tested`.
- **Deprecation**: if a future ClawBio skill does phase-aware haplotype typing, move the
  genotype-level calls there and keep NutriGx to domain scoring.

## Citations

- Enattah NS et al. (2002). Identification of a variant associated with adult-type hypolactasia. *Nat Genet* 30:233–237. PMID 11788828.
- Cornelis MC et al. (2006). Coffee, CYP1A2 genotype, and risk of myocardial infarction. *JAMA* 295:1135–1141. PMID 16522833.
- Brooks PJ et al. (2009). The alcohol flushing response: an unrecognized risk factor for esophageal cancer from alcohol consumption. *PLoS Med* 6(3):e1000050.
- Ross AC et al. (2011). The 2011 report on Dietary Reference Intakes for calcium and vitamin D from the Institute of Medicine. *J Clin Endocrinol Metab* 96:53–58.
- Frosst P et al. (1995). A candidate genetic risk factor for vascular disease: a common mutation in methylenetetrahydrofolate reductase. *Nat Genet* 10:111–113. PMID 7647779.
- Frayling TM et al. (2007). A common variant in the FTO gene is associated with body mass index. *Science* 316:889–894. PMID 17434869.
- Tanaka T et al. (2009). Genome-wide association study of plasma polyunsaturated fatty acids in the InCHIANTI study. *PLoS Genet* 5:e1000338. PMID 19148276.
- Juan J et al. (2018). Joint effects of fatty acid desaturase 1 polymorphisms and dietary polyunsaturated fatty acid intake on circulating fatty acid proportions. *Am J Clin Nutr* 107:826–833. PMID 29722844.
- Minihane AM et al. (2015). APOE genotype, cardiovascular risk and responsiveness to dietary fat manipulation. *Proc Nutr Soc* 74:132–141.
- Corpas M (2025). Nutrigenomics and the ecological fallacy — population associations do not describe individual trajectories.

## Contributing

The SNP panel (`data/snp_panel.json`) is maintained by the skill author. To suggest additions
or corrections, open an issue in the main ClawBio repository tagging
[@drdaviddelorenzo](https://github.com/drdaviddelorenzo).
