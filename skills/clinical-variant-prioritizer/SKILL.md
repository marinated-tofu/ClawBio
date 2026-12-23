---
name: clinical-variant-prioritizer
description: >-
  Check a personal genotype file (23andMe, AncestryDNA, MyHeritage or a VCF with rsIDs) against 22
  well-known clinical variants, among them BRCA1/2 founder variants, factor V Leiden, HFE
  haemochromatosis, CFTR p.Phe508del, sickle cell and MUTYH, and rank what the person carries by what it
  means for them: affected, actionable, carrier, uncertain, benign or not carried. Lists every variant
  that could not be tested. Use when someone has raw DNA data and asks whether they carry anything
  serious, whether they are a carrier, or which of their known variants matter most. Not for classifying
  a new variant or a whole VCF (clinical-variant-reporter), drug response (pharmgx-reporter), polygenic
  risk (gwas-prs), or looking one rsID up (clinpgx, gwas-lookup). It cannot rule a disease out.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  domain: genomics
  reference: "Corpas M, Megy K, Mistry V, Metastasio A, Lehmann E. Whole Genome Interpretation for a Family of Five. Front Genet. 2021;12:535123. doi:10.3389/fgene.2021.535123"
  tags:
  - clinical-genomics
  - variant-prioritisation
  - clinvar
  - acmg
  - pathogenicity
  - carrier-screening
  inputs:
  - name: input
    type: file
    format:
    - txt
    - csv
    - vcf
    - vcf.gz
    description: Genotypes keyed by rsID; for a VCF, the first sample is read
    required: true
  - name: panel
    type: file
    format:
    - json
    description: Your own panel, in the format of reference/clinical_panel.json
    required: false
  outputs:
  - name: report
    type: file
    format: md
    description: Carried variants with reasons, what was tested, and what could not be tested
  - name: result
    type: file
    format: json
    description: Machine-readable findings and counts
  - name: findings
    type: file
    format: tsv
    description: One row per tested panel variant
  demo_data:
  - path: example_data/demo_genotypes.txt
    description: Invented person in 23andMe layout
  runtime:
    alias: variant-prioritizer
    demo_args:
    - --demo
    allowed_extra_flags:
    - --panel
    - --format
    accepts_genotypes: false
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: "🩺"
    os:
    - darwin
    - linux
    trigger_keywords:
    - clinical variants in my raw data
    - do I carry anything serious
    - carrier status
    - carrier screening
    - disease risk variants
    - prioritise my variants
    - factor V Leiden or BRCA in 23andMe
---

# Clinical Variant Prioritizer

You read a person's genotype at 22 known variants, then say what each one means for that person, and
just as clearly what could not be tested.

## Trigger

**Fire when the user**
- has a consumer DNA file and asks "do I carry anything serious?" or "am I a carrier?"
- has genotypes for several known variants and asks which matter most
- wants a quick look at the listed variants before proper testing

**Do NOT fire when**
- they want variants in a VCF classified by ACMG rules, or found: `clinical-variant-reporter`
- they ask about medicines: `pharmgx-reporter`
- they ask about risk from many small-effect variants: `gwas-prs`
- they want to rule a disease out. No genotype file can; say so and point to clinical testing.

## Why This Exists

- **Without it**: "pathogenic" in ClinVar gets reported the same way for one copy of a recessive variant,
  two copies, and a dominant variant.
- **With it**: inheritance and number of copies decide the category, with the source of each fact recorded.
- **Why ClawBio**: the panel is a fixed file, so the same genotypes give the same answer with no network.

## Core Capabilities

1. **Read genotypes** written as `CT`, `C/T`, `C|T`, `DI`, or full VCF alleles, on either strand where that can be told.
2. **Categorise** each by inheritance, number of copies and ClinVar class.
3. **Flag two hits in one recessive gene** as a possible compound heterozygote.
4. **Warn about rare variants on SNP arrays**, where most positive calls are wrong.
5. **List every untested locus** with the reason.

## Scope

One task: look up 22 known variants and rank them. It does not find new variants, read copy-number
changes, phase alleles, add up risk, or diagnose. The genes on the panel have thousands of other
disease-causing variants that it does not check.

## Input Formats

| Format | Needs | Notes |
|---|---|---|
| 23andMe, AncestryDNA, MyHeritage | the standard export | 23andMe reports the plus strand |
| VCF, VCF.gz | rsIDs in the ID column, GT | first sample; records with a failed FILTER are ignored |
| Python | `{"rs6025": "CT"}` | `run()` in `api.py` |

A VCF with `.` in the ID column cannot be used: the run stops and says so.

## Workflow

1. **Ask what the file is** if it is not clear: a SNP array and a sequenced genome need different warnings.
2. **Run** the script from the ClawBio folder, with `--output` in the user's folder.
3. **Read `report.md`**: the headline, Read This First, Carried Variants, then Not Tested.
4. **Report in this order**: actionable and affected, possible compound heterozygotes, carriers, uncertain. Skip benign unless asked.
5. **Always give the tested count and name the important untested variants.** Example: "BRCA1 c.5266dup was not in your file."
6. **If nothing could be tested, say there is no result.** Never call it clear.

Do not add variants from the file that the panel does not hold. If the user asks about one, say it is not on the panel.

## CLI Reference

Run from the ClawBio folder, two levels above this skill folder. Write to the user's folder.

```bash
python skills/clinical-variant-prioritizer/clinical_variant_prioritizer.py \
  --input /path/to/genome.txt --output /path/to/variant_check

# When the file type is not recognised
... --format 23andme        # or ancestry, myheritage, vcf

# Your own panel
... --panel /path/to/panel.json

# Demo
python skills/clinical-variant-prioritizer/clinical_variant_prioritizer.py --demo --output /tmp/cvp_demo
```

```python
from api import run
run({"rs6025": "CT"}, options={"input_type": "array"})   # or "sequencing"; also "panel_path"
```

## Demo

`--demo` reads an invented person: 18 of 22 loci tested; factor V Leiden (one copy) is actionable, HFE
p.Cys282Tyr with p.His63Asp is a possible compound heterozygote, CTH is a carrier result, APC
p.Ile1307Lys is uncertain, BRCA2 p.Lys3326Ter is benign, and four loci could not be tested.

## Algorithm / Methodology

| Genotype and variant | Category |
|---|---|
| Benign in ClinVar, carried | `benign` |
| Conflicting or uncertain in ClinVar | `uncertain`, or `carrier` for one copy of a recessive, mostly harmless variant |
| Pathogenic, recessive or codominant, two copies | `affected` (the genotype, not a diagnosis) |
| Pathogenic, recessive or codominant, one copy | `carrier` |
| Pathogenic, dominant or risk factor, one or two copies | `actionable` |
| Not carried | `reference` |

- **Order**: category, then rarer allele first by gnomAD frequency. A possible compound heterozygote ranks with `actionable`.
- **Strand**: a genotype that only fits when complemented is read as minus strand. For A/T and C/G
  variants (HBB, HFE p.His63Asp, APC, MSH2, MLH1, BRCA2 p.Lys3326Ter), a homozygote in a file with any minus-strand call is withheld.
- **Array warning**: shown for a reportable variant with gnomAD frequency below 0.1% unless the input is a VCF.
- **Panel facts**: ClinVar, alleles and gnomAD frequency from MyVariant.info, read 2026-12-23. Inheritance
  from the ACMG SF v3.2 table, MedlinePlus Genetics or NCBI MedGen, named per entry in `inheritance_source`.
  `gnomad_af` is the higher of exomes and genomes.

The idea of filtering by gene list, ClinVar and frequency is from Corpas et al. 2021. That study screened
about 4,100 OMIM genes, 59 ACMG genes and 52 cancer genes. This panel is 22 single variants, so it is
**not** a reimplementation of that screen.

## Example Queries

- "I have my 23andMe raw data. Do I carry anything serious?"
- "Am I a carrier for cystic fibrosis or sickle cell?"
- "Which of these variants should I show my doctor first?"

## Example Output

```markdown
**Actionable finding present; Possible compound heterozygote in HFE. 18 of 22 panel loci tested: 1 actionable/affected, 3 carrier, 1 uncertain, 1 benign, 12 not carried. 4 could not be tested.**

| Gene | Variant | Genotype | Category | ClinVar | gnomAD frequency |
|---|---|---|---|---|---|
| F5 | p.Arg534Gln (rs6025) | C/T het | actionable | Pathogenic; risk factor | 0.017 |

## Not Tested
| BRCA1 | p.Gln1756ProfsTer74 | rs80357906 | not in the input, or no call |
```

## Output Structure

```
variant_check/
├── report.md
├── result.json
├── tables/
│   ├── findings.tsv        # tested loci, including those not carried
│   └── not_tested.tsv
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    ├── panel.sha256        # which panel was used
    └── checksums.sha256
```

## Dependencies

Python 3.12+ and this repository. No network and no extra packages.

## Gotchas

- **"Nothing found" is easy to misread as "all clear".** It covers 22 variants. Someone with a family
  history of breast cancer and no hit here still needs a clinical BRCA test.
- **A rare positive from an array is more likely wrong than right.** In UK Biobank, 4.2% of array calls of
  pathogenic BRCA1/BRCA2 variants were confirmed (Weedon 2021). Never let anyone act on one without a clinical test.
- **"Not in the input" is not "not carried".** Many arrays give rare variants an internal `i` number with no
  rsID, and a variant-only VCF leaves out normal sites.
- **`affected` is a genotype, not an illness.** Of people with two copies of HFE p.Cys282Tyr in one cohort,
  24.4% of men and 14.0% of women had been diagnosed.
- **BRCA2 p.Lys3326Ter is a stop codon and still benign.** It is in the last exon. Do not upgrade it.
- **Two carrier results in one gene are not two harmless results.** Read the compound heterozygote text.

## Safety

- ClawBio is a research and educational tool, not a medical device, and does not provide clinical diagnoses.
- Never suggest surgery, stopping screening, or starting or stopping medicine from this output. Send
  actionable findings to a genetic counsellor or clinician, with confirmation in an accredited laboratory.
- Results may matter to relatives, and a carrier result to a partner. Say so without alarm.
- Everything stays on the machine. Do not paste the genotype file into another service.

## Agent Boundary

The script decides genotypes and categories. The agent runs it, explains and prioritises the conversation.
The agent must not change a category, add variants or frequencies from memory, or fill in an untested locus.

## Chaining Partners

- `clinical-variant-reporter`: ACMG evidence for variants in a VCF
- `pharmgx-reporter`: drug response from the same file
- `profile-report`: combine results from several skills

## Maintenance

Review the panel every six months, or when ClinVar changes the class of an entry. Update `clinvar_significance`,
`clinvar_review` and the read date in `source`, and re-run the tests, which pin the alleles. Retire an entry
if ClinVar moves it to uncertain and it is no longer useful as an example.

## Citations

- [Corpas et al. 2021](https://doi.org/10.3389/fgene.2021.535123): the screening approach
- [Weedon et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7879796): SNP arrays and rare variants
- [HFE penetrance, eMERGE](https://pmc.ncbi.nlm.nih.gov/articles/PMC4596892)
- [MedlinePlus Genetics](https://medlineplus.gov/genetics/): inheritance and risk for F5, F2, SERPINA1, CFTR, HBB
- [NCBI MedGen 66353](https://www.ncbi.nlm.nih.gov/medgen/66353): cystathioninuria
- [MyVariant.info](https://myvariant.info): ClinVar, gnomAD and alleles
