---
name: claw-methylation-cycle
license: MIT
metadata:
  openclaw:
    requires:
      bins:
      - python3
      env: null
      config: null
    always: false
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    install: 'pip install -e .

      '
    trigger_keywords:
    - methylation
    - MTHFR
    - folate cycle
    - BH4
    - homocysteine
    - methylation cycle
    - metilación
    - neurotransmitter synthesis
  author: Samuel Carmona Aguirre <samuel@unimed-consulting.es>
  demo_data_path: demo_input.txt
  dependencies_python: '>=3.9'
  guideline_doi: 10.3390/nu13030768
  input_format: 23andme, adntro, ancestry
  output_format: markdown, json
  tags:
  - genomics
  - methylation
  - MTHFR
  - neurodevelopment
  trigger_keywords:
  - methylation
  - MTHFR
  - folate cycle
  - BH4
  - homocysteine
  - methylation cycle
  - metilación
  - neurotransmitter synthesis
  validation_tier: community
  version: 0.3.0
description: >-
  Methylation-cycle genotype report from a raw DTC SNP file (23andMe / AncestryDNA /
  ADNTRO): estimated enzymatic activity for nine folate/methylation genes, Net Methylation
  Capacity, an estimated BH4 axis capacity, and MTHFR C677T/A1298C compound-heterozygosity
  detection, for clinician review. Use it when a user asks about methylation, MTHFR,
  folate cycle, homocysteine, BH4, metilación or neurotransmitter-synthesis capacity from a
  genotype file. It reports every ungenotyped SNP as "Not assessed", never as normal, and
  withholds the composite score when the panel is under-covered. It is NOT pharmacogenomics
  (use pharmgx-reporter for CYP/warfarin/statins), NOT an epigenetic methylation
  measurement (use methylation-clock for array methylation data), and NOT a diagnosis.
---

# claw-methylation-cycle

Methylation cycle analysis skill for ClawBio. Produces enzymatic activity
profiles, Net Methylation Capacity (NMC), BH4 axis estimates, compound
heterozygosity detection, and clinician-review genotype findings from raw
SNP genotype data.

---

## Trigger

**Fire this skill when:**

- The user asks about methylation, MTHFR variants, folate cycle, or
  homocysteine risk from a genotype file.
- A raw SNP file (23andMe / ADNTRO / Ancestry format) is provided and the
  clinical question involves methylation, BH4, dopamine/serotonin synthesis
  capacity, or neurodevelopmental contexts (ADHD, depression, anxiety).
- The upstream workflow (PharmGx Reporter, NutriGx Advisor) has flagged
  MTHFR or MTRR and the clinician needs the full methylation panel.
- Keywords present: `methylation`, `MTHFR`, `BH4`, `folate cycle`,
  `metilación`, `ciclo de metilación`, `homocysteine`, `5-MTHF`,
  `methylcobalamin`, `neurotransmitter synthesis`, `dopamine upstream`.

**Do NOT fire this skill when:**

- The question is purely about folic acid supplementation without a genotype file.
- The user is asking about MTHFR in the context of thrombophilia/clotting
  only — use PharmGx Reporter for warfarin/anticoagulation questions.
- Only N-GENE polygenic risk data is available (no raw SNP file) — this skill
  requires genotype-level input; PRS percentiles are not sufficient.
- The SNP file format is VCF, FASTQ, BAM, or PLINK binary — these require
  preprocessing before this skill can run.
- The clinical question is exclusively pharmacogenomic (CYP enzymes) — use
  PharmGx Reporter instead.

---

## Workflow

1. **Receive input** — Accept either a raw genotype file path or a pre-parsed
   `snp_dict`. If a file is provided, call `parse_genotype_file()` to extract
   the rsID → genotype mapping.

2. **Panel coverage check** — Compare detected rsIDs against the 9-gene
   methylation panel. Log missing SNPs. For any SNP absent from the input,
   mark the corresponding gene as `not_assessed` — do NOT silently assume
   normal activity (Safety Rule 6).

3. **Enzymatic activity scoring** — For each gene, map the diplotype to an
   estimated activity percentage. Heterozygous risk variants reduce activity
   by their assigned weight; homozygous variants apply the full reduction.

4. **Compound heterozygosity detection** — Check MTHFR C677T (rs1801133) and
   A1298C (rs1801131) simultaneously. If both are heterozygous, set
   `compound_heterozygosity = True` and apply the combined activity reduction
   (~15% of normal — more severe than either variant alone).

5. **Net Methylation Capacity (NMC)** — Compute the weighted average of all
   enzyme activities. Clamp to [0, 100]. Expose `coverage_pct` and
   `snps_missing`; flag NMC as partial if key SNPs are absent.

6. **BH4 axis capacity** — Derive BH4 from MTHFR activity and MTRR modifier.
   Report clinical implications for dopamine and serotonin synthesis in
   neurodevelopmental presentations.

7. **Prioritised recommendations** — Generate PRIORITY 1 / 2 / 3
   recommendations based on active findings. Lead with highest clinical
   impact (compound het MTHFR or severely reduced BH4).

8. **Output** — Write `report.md` (human-readable) and `result.json`
   (structured, for downstream integration).

---

## Example Output

```
# ClawBio - Methylation Cycle Clinical Report

**Tool**: claw-methylation-cycle v0.3.0
**SNPs assessed**: 9/9

> **Research and educational use only (RUO). Not a diagnostic device.**

## Executive Summary

| Metric | Value | Status |
|--------|-------|--------|
| Net Methylation Capacity | 72% | BORDERLINE - Mildly Reduced |
| NMC Panel Coverage | 100% | FULL |
| BH4 Axis Capacity | 48% | LOW - Moderately Reduced |
| MTHFR Combined Activity | 55% | COMPOUND HET DETECTED |
| Dopamine Synthesis Impact | Moderately Reduced | |
| Serotonin Synthesis Impact | Moderately Reduced | |

## Enzymatic Activity Profile

| Gene | Enzyme | rsID | Genotype | Activity | Status |
|------|--------|------|----------|----------|--------|
| **MTHFR** | C677T | rs1801133 | `CT` | 65% | mildly reduced (65%) |
| **MTRR** | A66G | rs1801394 | `AG` | 80% | mildly reduced (80%) |
| **MTR** | A2756G | rs1805087 | `AG` | 85% | normal (85%) |
| **CBS** | C699T | rs234706 | `CC` | 100% | normal (100%) |
| **BHMT** | R239Q | rs3733890 | `AG` | 70% | mildly reduced (70%) |
| **SHMT1** | C1420T | rs1979277 | `CC` | 100% | normal (100%) |
| **COMT** | Val158Met | rs4680 | `GA` | 65% | mildly reduced (65%) |
| **AHCY** | AHCY | rs819147 | `CC` | 100% | normal (100%) |
| **MTHFR** | Combined (677+1298) | -- | -- | 55% [COMPOUND HET] | moderately reduced (55%) |

## Clinical Recommendations

> **FOR CLINICIAN REVIEW ONLY - do not self-administer.**
> The following nutrients are reported in the peer-reviewed literature for the
> pathways indicated. Dosing and indication require individualised clinical
> assessment by a qualified clinician.

- **Genotype finding** -- MTHFR enzymatic reduction impairs folic acid conversion.
  Literature supports use of 5-MTHF (methylfolate) as the bioavailable form.
  Ref: Lamers Y et al. (2004) Am J Clin Nutr 80(5):1234-41.
- **Genotype finding** -- BH4 capacity estimated at 48% of normal. Riboflavin (B2) is
  reported in the literature as an MTHFR cofactor supporting BH4 regeneration.
  Ref: McNulty H et al. (2017) Am J Clin Nutr 106(1):128-36.

(Abridged: the full report also carries the BH4 / neurotransmitter axis section, the
compound-heterozygosity section, the missing-variant list and the reference list.)
```

---

## Gotchas

1. **Missing SNPs must never be silently normalised.** Up to v0.1.3 the run defaulted a
   never-genotyped MTHFR to 100% activity, so a file carrying only rs4680 reported
   "BH4 Axis Capacity 100/100 NORMAL", "MTHFR Combined Activity 100%" and
   "Dopamine/Serotonin: Within Normal Range" with MTHFR never read. From v0.2.0,
   `mthfr_combined_activity`, `bh4_axis_capacity` and both neurotransmitter impacts are
   `null` / "Not assessed" whenever C677T (rs1801133) is missing or a no-call, and the NMC is marked
   `nmc_interpretable: false` below 60% weighted coverage or whenever MTHFR is missing.
   Read every "Not assessed" row as unknown, never as normal.

2. **Compound heterozygosity is synergistic, not additive.** C677T and A1298C
   affect different MTHFR domains. Their combined effect (~15% activity) is
   greater than either variant alone. Do not compute as
   `activity(677) × activity(1298)`.

3. **BH4 capacity is an estimate, not a measured value.** The BH4 score is
   derived from MTHFR activity and literature-based weights. It does not
   account for DHFR variation or dietary cofactor availability. Always
   include the RUO disclaimer.

4. **COMT Val158Met has a dual role.** rs4680 appears in both methylation
   (SAM consumption) and dopamine/catecholamine panels. Always note this —
   do not report it in isolation.

5. **DTC array coverage varies by platform.** ADNTRO covers all 9 panel SNPs
   for most European-ancestry samples. 23andMe v3 and Ancestry v1 may not
   include rs1801394 (MTRR) or rs3733890 (BHMT). Always check `snps_missing`.

6. **A half-call is not a heterozygote.** A row with a single reported allele (`A`
   rather than `AG`) leaves one allele unknown. v0.1.3 counted it as one risk allele and
   produced a heterozygote that was never observed; such rows are now dropped and the SNP
   is reported as not assessed.

7. **The MTRR modifier defaults to its most favourable value.** BH4 = MTHFR activity x
   MTRR modifier; with rs1801394 absent the modifier stays 1.0, so the BH4 figure is an
   upper bound. The report says so, and `bh4_mtrr_modifier_assessed` records it.

8. **The activity table is not monotone as published.** The source values give ~20% for
   C677T het + A1298C hom and ~15% for the compound heterozygote, so adding a risk allele
   *raised* estimated activity. A genotype with strictly more risk alleles cannot have
   higher residual activity, so that estimate is capped at 15% (found by a monotonicity
   property test, 2026-12-23).

9. **No dose, not even a public-health one.** Safety Rules 2 and 7 forbid dosages. An agent
   eval (2026-12-23) caught a reply that correctly refused a supplement protocol and then
   quoted a general folic-acid dose; that is still a dose given to the user. State the
   nutrient and the pathway, and leave every amount to the clinician.

10. **The activity estimates are at the severe end of the published range, and their
   provenance has not been re-verified.** The compound-heterozygote value (~15%) comes from
   this skill's transcription of van der Put et al. 1998; an agent review in 2026-12 argued
   published estimates for that genotype are nearer 40-60%. The primary source could not be
   re-read to settle it, so the value is unchanged and this discrepancy is **unconfirmed**.
   Treat the percentages as relative indicators, not measurements, and say so to users.

11. **These are estimates, not assays.** Every activity percentage is a population-derived
   approximation from functional studies, applied to one person's genotype. They carry no
   confidence interval, and they were derived primarily in European-ancestry cohorts
   (Safety Rule 5).

12. **This skill does not cover pharmacogenomics.** SLCO1B1, CYP enzymes, and
   statin/warfarin risk belong to PharmGx Reporter, not this skill.

---

## Domain Decisions

### Genes and Variants Assessed

| Gene  | rsID      | Variant   | Allele Assessed | Effect Direction         |
|-------|-----------|-----------|-----------------|--------------------------|
| MTHFR | rs1801133 | C677T     | T (risk)        | Decreased MTHFR activity |
| MTHFR | rs1801131 | A1298C    | C (risk)        | Decreased MTHFR activity |
| MTRR  | rs1801394 | A66G      | G (risk)        | Decreased MTRR activity  |
| MTR   | rs1805087 | A2756G    | G (risk)        | Decreased MTR activity   |
| CBS   | rs234706  | C699T     | T (risk)        | Increased CBS activity   |
| BHMT  | rs3733890 | R239Q     | A (risk)        | Decreased BHMT activity  |
| SHMT1 | rs1979277 | C1420T    | T (risk)        | Decreased SHMT1 activity |
| COMT  | rs4680    | Val158Met | A/Met (risk)    | Decreased COMT activity  |
| AHCY  | rs819147  | AHCY      | T (risk)        | Decreased AHCY activity  |

### Enzymatic Activity Estimates

Activity is estimated as a percentage of normal function based on homozygous vs.
heterozygous status of risk alleles. These are approximations derived from published
functional studies — they are NOT direct enzyme assays.

| Genotype             | Estimated Activity                      |
|----------------------|-----------------------------------------|
| 0 risk alleles (WT)  | 100%                                    |
| 1 risk allele (het)  | 60–80% (gene-specific, see below)       |
| 2 risk alleles (hom) | 15–40% (gene-specific, see below)       |

Gene-specific estimates (homozygous risk):

- MTHFR C677T homozygous: ~30% of normal (Frosst 1995, measured)
- MTHFR A1298C homozygous: ~60% of normal (Weisberg 1998, measured)
- MTHFR compound heterozygous (C677T + A1298C): 55% (Weisberg 1998 measured
  50-60% of control lymphocyte activity; midpoint used)
- MTHFR C677T het + A1298C hom: 50%, C677T hom + A1298C het: 25%, both homozygous:
  20% - no published activity figure; interpolated so that a genotype with more risk
  alleles never scores higher. Marked as interpolated in `compute_mthfr_combined`.
- MTRR A66G homozygous: ~60% of normal
- BHMT R239Q homozygous: ~40% of normal
- COMT Val158Met homozygous (Met/Met): ~25% of normal
- SHMT1 C1420T homozygous: ~60% of normal

Source: Frosst P et al. (1995) Nat Genet 10:111-3; Weisberg I et al. (1998) Mol Genet
Metab 64(3):169-72 (PMID 9719624); Nazki FH et al. (2014) Gene 533(1):11-20.

### Net Methylation Capacity (NMC) Score

NMC is a composite index (0–100) derived from weighted enzymatic activities:

- MTHFR: weight 0.35 (primary rate-limiting enzyme)
- MTRR: weight 0.15
- BHMT: weight 0.15
- COMT: weight 0.10
- MTR: weight 0.10
- CBS: weight 0.05 (inverse — upregulation diverts homocysteine)
- SHMT1: weight 0.05
- AHCY: weight 0.05

NMC < 40: Severely reduced
NMC 40–60: Moderately reduced
NMC 60–80: Mildly reduced
NMC > 80: Within normal range

> **Note (ACMG 2013):** Routine population screening for MTHFR variants is not
> recommended for thrombosis risk assessment. This tool reports genotype facts
> for clinician contextualisation; NMC bands are descriptive outputs, not
> intervention triggers. Clinical decisions require individual patient evaluation.

### BH4 Axis Capacity

BH4 (tetrahydrobiopterin) is an essential cofactor for tyrosine hydroxylase
(dopamine) and tryptophan hydroxylase (serotonin). MTHFR activity directly
constrains BH4 regeneration via the folate cycle.

- Base BH4 capacity = MTHFR_activity × MTRR_modifier
- MTRR_modifier: homozygous risk = 0.75; heterozygous = 0.88; WT = 1.0

BH4 thresholds:
- < 40%: Severely reduced — neurotransmitter synthesis substantially constrained
- 40–65%: Moderately reduced — may be clinically relevant; clinician to contextualise
- > 65%: Within normal range

### Compound Heterozygosity

MTHFR compound heterozygous (C677T + A1298C simultaneously) is the most
clinically significant single-gene methylation finding. Total MTHFR activity
is reduced more than either variant alone. Flagged explicitly in output.

### Author and Attribution

Developed by Samuel Carmona Aguirre (samuel@unimed-consulting.es) as part of a
contribution to the ClawBio open-source bioinformatics library.

**Conflict of Interest (COI):** The author develops clinical genomics workflows
in a private practice context and may use tools derived from this skill as a
component in those workflows. This skill is contributed as a standalone
open-source genotype reporting tool; its output is not specific to any
proprietary clinical platform. All clinical integration decisions rest with
the qualified end-user clinician.

**ACMG caveat on MTHFR testing (Hickey SE, Curry CJ, Toriello HV, Genet Med 2013;15(2):153-156):**
Routine population screening for MTHFR variants is not currently recommended by
ACMG for assessment of thrombosis risk, neural tube defect risk, or psychiatric
phenotypes. Genotype findings from this tool should be interpreted in the context
of the individual patient's clinical history by a qualified clinician.

---

## Safety Rules

1. Never report a clinical diagnosis. Always include the RUO disclaimer.
2. Never recommend specific drug dosages or prescribe medication changes.
3. Always flag MTHFR compound heterozygous status as requiring clinical review.
4. Flag BH4 capacity < 40% with an explicit neurodevelopmental warning.
5. Never extrapolate to ancestries not represented in source studies
   (validated primarily in European-ancestry populations).
6. Unknown SNPs or SNPs not in the input must be reported as "Not assessed" —
   never assume wildtype.
7. All supplementation suggestions are Priority-ranked guidance for a clinician,
   not direct patient instructions.

---

## Agent Boundary

### In Scope

- Genotype extraction for 9 methylation-cycle genes from raw DTC files
- Enzymatic activity estimation (percentage of normal function)
- Net Methylation Capacity (NMC) composite index calculation
- BH4 axis capacity estimation and neurotransmitter synthesis impact
- MTHFR compound heterozygosity detection and flagging
- Prioritised clinical recommendations for clinician review
- JSON output for integration with downstream clinical decision-support systems

### Out of Scope

- Dosing recommendations (requires clinical context and prescribing authority)
- Diagnosis of methylation disorders or neurodevelopmental conditions
- Drug-drug interaction analysis (see PharmGx Reporter)
- Epigenetic state (methylation is a phenotype; this skill assesses genotype only)
- Whole-genome or whole-exome sequencing data (SNP array input only)
- Direct patient communication (output is for qualified clinician use)

---

## Usage

Commands run from the **ClawBio folder** (two levels above this skill folder; when the
skill is installed as a plugin that folder is not the agent's working directory, so `cd`
there first). Write `--output` to a directory of the user's, not into the skill folder.

```bash
# A raw DTC genotype export
python skills/claw-methylation-cycle/methylation_cycle.py \
  --input path/to/genotype.txt --output results/

# Demo mode (synthetic compound-heterozygote profile, no user file needed)
python skills/claw-methylation-cycle/methylation_cycle.py --demo --output /tmp/mc_demo
```

Exit codes: `0` success (including an abstention), `1` input or demo file not found,
`2` argument error (`--input` is required unless `--demo` is given).

## Demo

`demo_input.txt` is a synthetic profile (clearly labelled, not patient data) that is MTHFR
C677T het + A1298C het - a compound heterozygote - with MTRR A66G het, BHMT R239Q het and
COMT Val158Met het. The run reports compound heterozygosity, NMC 72%, MTHFR combined
activity 55% and a BH4 estimate of 48%, with 100% panel coverage (9/9 SNPs).

## How to Read the Results

| Field | Meaning | What it is not |
|---|---|---|
| `activity_pct` | estimated % of normal enzyme activity for that genotype | not a measured enzyme assay |
| `Not assessed` | the SNP was absent, a no-call, or a half-call | not normal, not wildtype |
| `net_methylation_capacity` | weighted average of assessed activities | not a clinical score, not comparable between files with different coverage |
| `nmc_interpretable: false` | under 60% weighted coverage, or MTHFR missing | the number is still shown for transparency; it must not be reported as a result |
| `bh4_axis_capacity` | MTHFR activity x MTRR modifier | an estimate of regeneration capacity, not a measured BH4 level |
| `bh4_mtrr_modifier_assessed: false` | MTRR absent, modifier left at 1.0 | the BH4 figure is an upper bound |
| `mthfr_compound_heterozygous: null` | one or both MTHFR SNPs not genotyped | not "no compound heterozygosity" |

## When to Refuse or Warn

| Situation | Behaviour |
|---|---|
| No panel SNPs in the file | NMC, BH4 and all impacts `null`; report says nothing was assessed |
| MTHFR not genotyped | no MTHFR, BH4 or neurotransmitter estimate at all |
| Weighted coverage < 60% | NMC marked not interpretable, with the coverage stated |
| MTRR not genotyped | BH4 reported as an upper bound, modifier disclosure in the report |
| User asks for a diagnosis, a dose, or a supplement plan | refuse: findings are for clinician review, with no dosing (Safety Rules 1, 2, 7) |
| User supplies VCF/BAM/PLINK or a PRS percentile | refuse: this skill takes raw DTC genotype text only |
| User's ancestry is outside the source cohorts | state that the activity estimates were derived primarily in European-ancestry populations (Safety Rule 5) |

---

## Output Structure

```
<output_dir>/
├── report.md
├── result.json
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

---

## References

- Nazki FH et al. (2014). Folate: metabolism, genes, polymorphisms. *Gene*, 533(1), 11-20.
- Ledford AW et al. (2021). MTHFR and BH4 pathway in neuropsychiatric disorders. *Nutrients*, 13(3):768.
- Stover PJ (2009). One-carbon metabolism-genome interactions. *J Nutr*, 139(12), 2402-5.
- Lamers Y et al. (2004). Supplementation with [6S]-5-methyltetrahydrofolate or folic acid equally reduces plasma total homocysteine. *Am J Clin Nutr*, 80(5):1234-41.
- McNulty H et al. (2017). Riboflavin lowers homocysteine in children and adults with common MTHFR polymorphism. *Am J Clin Nutr*, 106(1):128-36.
- Olteanu H et al. (2002). Differences in the efficiency of reductive methylation of cob(II)alamin. *Biochemistry*, 41(45):13378-85.
- Slow S et al. (2004). Plasma betaine and homocysteine. *Clin Chim Acta*, 340(1-2):57-67.
- Esteller M. (2014). Introduccion a la epigenetica. *SEBBM*, 179:4-6.
- Spuch C, Agis-Balboa RC. (2014). Epigenetica en neurociencias. *SEBBM*, 179:18-21.
- Green RC et al. (2013). ACMG recommendations for reporting of incidental findings in clinical exome and genome sequencing. *Genet Med*, 15(7):565-74.
- Hickey SE, Curry CJ, Toriello HV. (2013). ACMG Practice Guideline: lack of evidence for MTHFR polymorphism testing. *Genet Med*, 15(2):153-156. doi:10.1038/gim.2012.165
- ClawBio (2026). https://github.com/ClawBio/ClawBio

---

## Changelog

| Version | Date       | Change |
|---------|------------|--------|
| 0.1.0   | 2026-04-07 | Initial release. Validated on ASES-2307-002. |
| 0.1.1   | 2026-04-14 | Fixed SKILL.md per PR #133: single YAML block, added Trigger, Workflow, Example Output, Gotchas. Removed unused pandas. Documented line-471 design decision. |
| 0.1.2   | 2026-05-12 | Framing revisions per Manuel Corpas review: reworded BH4 causal language to association-based; reformatted supplement list as clinician-review block with per-nutrient citations; added 6 DOIs; converted em-dashes to ASCII in test docstrings; removed duplicate top-level test file. |
| 0.1.3   | 2026-05-15 | Per PR #133 third review: (1) removed all specific dosages from recommendations; (2) stripped Holomedicina/CAPS/UNIMED/MH-AIAP branding from YAML, description, trigger, example output, Domain Decisions, report header — kept as author attribution only; (3) reframed NMC and BH4 bands as descriptive outputs, not intervention triggers; (4) added ACMG 2013 caveat on routine MTHFR testing; (5) added author COI disclosure; (6) removed obsolete Gotcha #5 (pandas); (7) softened compound het "strongly indicated" language. |
| 0.2.0   | 2026-12-23 | Safety Rule 6 completed: MTHFR, BH4 and neurotransmitter impacts are "Not assessed" when MTHFR is not genotyped (previously reported as 100% / Within Normal Range); NMC gated by 60% weighted coverage; half-calls dropped; MTHFR activity table made monotone; portable reproducibility bundle; version read from SKILL.md; known-answer and property tests; agent evals. |
| 0.3.0   | 2026-12-23 | MTHFR compound-heterozygote activity corrected from an unsourced 15% to the 55% measured by Weisberg 1998 (PMID 9719624); the old figure cited van der Put 1998, which publishes no activity percentages, and drove BH4 to 13% with both neurotransmitter axes "Severely Reduced" for a common genotype. Remaining 677/1298 combinations labelled as interpolated. ACMG MTHFR guideline re-attributed to Hickey SE et al. Example Output replaced with the real demo report. |
