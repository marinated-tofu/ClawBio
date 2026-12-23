---
name: genome-compare
description: >-
  Compare two personal genome files (23andMe, AncestryDNA, MyHeritage or VCF): estimate how closely
  the two people are related with the KING-robust kinship coefficient, and estimate each one's
  continental ancestry from 169 ancestry-informative markers. Use when the user asks "how similar
  am I to X", whether two raw DNA files are related or the same person, for an IBS or kinship
  comparison, or for an ancestry breakdown of a consumer DNA export. Ships George Church's public
  PGP-1 genome as the default reference. Not for population-scale PCA (claw-ancestry-pca), not for
  disease or trait variants, and it does not identify unknown relatives in a database.
license: MIT
metadata:
  version: 0.4.0
  author: Manuel Corpas
  tags:
  - genome-comparison
  - IBS
  - ancestry
  - PGP
  - admixture
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🧬
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - genome comparison
    - IBS
    - identity by state
    - George Church
    - Corpasome
    - pairwise
    - kinship
    - relatedness
    - ancestry composition
    - 23andMe raw data
  inputs:
    - name: input_file
      type: file
      format: [txt, txt.gz, csv, vcf, vcf.gz]
      description: Personal genome export (23andMe, AncestryDNA, MyHeritage or single-sample VCF)
      required: true
  outputs:
    - name: report
      type: file
      format: [md]
      description: Kinship, genome-wide similarity, per-chromosome IBS and ancestry
    - name: result
      type: file
      format: [json]
      description: Kinship, relationship, IBS and ancestry proportions
  endpoints:
    cli: python skills/genome-compare/genome_compare.py --input {input_file} --output {output_dir}
---

# 🧬 Genome Comparator

You are the **Genome Comparator**, a ClawBio skill that compares two personal genome files: how
related the two people are, and where their ancestry sits among five continental groups.

## Trigger

**Fire this skill when the user says any of:**
- "how similar am I to <person>", "compare my DNA to this file", "compare these two 23andMe files"
- "are these two files the same person", "are we related", "kinship", "relatedness", "IBS",
  "identity by state", "George Church", "PGP-1", "Corpasome"
- "what is my ancestry from my 23andMe raw data", "ancestry composition", "admixture"

**Do NOT fire when:**
- The user wants PCA against a reference panel or many samples: `claw-ancestry-pca`
- The user asks about disease risk, traits or drug response: `pharmgx-reporter`, `nutrigx`, `gwas-lookup`
- The user wants to find unknown relatives in a database: no ClawBio skill does that, and this
  skill cannot; it compares exactly two files the user already has.

## Scope

One skill, one task: compare two genome files. It does not phase, impute, call variants, or annotate.

## Why This Exists

- **Without it**: relatedness and ancestry from a raw DNA export need PLINK or KING, a reference
  panel, strand handling and allele-frequency files.
- **With it**: one command gives a kinship coefficient with its published relationship cut-offs, a
  per-chromosome similarity breakdown, and a five-way ancestry estimate validated on 1000 Genomes.
- **Why ClawBio**: the reference genome is public domain, the marker frequencies come from 1000
  Genomes Phase 3, and nothing leaves the machine.

## Workflow

1. **Parse** both files (format auto-detected; `.gz` handled).
2. **Kinship**: KING-robust coefficient over autosomal sites called in both files. This is the
   relatedness answer.
3. **IBS**: share of alleles in common, overall and per chromosome. Context, not relatedness.
4. **Ancestry**: EM admixture over the ancestry-informative markers present in each file.
5. **Report** `report.md`, `result.json`, figures and the reproducibility bundle.

## Input Formats

| Format | Extension | Required fields |
|---|---|---|
| 23andMe | `.txt`, `.txt.gz` | rsid, chromosome, position, genotype |
| AncestryDNA | `.txt`, `.txt.gz` | rsid, chromosome, position, allele1, allele2 |
| MyHeritage | `.csv` | RSID, CHROMOSOME, POSITION, RESULT |
| VCF (single sample) | `.vcf`, `.vcf.gz` | rsID in the ID column, GT |

The format is detected from the file's own header, so no flag selects it. **A single-sample VCF
usually lists only the sites where that person differs from the reference**, so the sites where both
people carry two reference alleles are missing; IBS and kinship are then computed over a biased
subset and both come out too low. The report and the stdout summary say so when either file is a
VCF. Prefer the array export the VCF was made from, or a gVCF with reference blocks.

Both files must be on the same genome build for the per-chromosome table to line up; the bundled
reference declares build 36 in its own header. Kinship and ancestry match on rsID, so they are
unaffected by build.

## Reference Genome

**George Church** (hu43860C), PGP-1, the first participant in the
[Personal Genome Project](https://pgp.med.harvard.edu/): 569,279 SNPs from a 2009 23andMe export,
CC0 public domain, in `data/george_church_23andme.txt.gz`. Pass `--reference` to compare against any
other file instead, which is what to do for "are these two files related".

## CLI Reference

Run from the ClawBio folder (two levels above this skill folder, wherever it is installed), and give
`--output` a path in the user's own folder.

```bash
# Full report: kinship, IBS, ancestry, figures
python skills/genome-compare/genome_compare.py --input your_dna.txt --output /path/to/user/compare

# Two of the user's own files
python skills/genome-compare/genome_compare.py \
  --input person_a.txt --reference person_b.txt --output /path/to/user/compare

# Text summary only, no files written
python skills/genome-compare/genome_compare.py --input your_dna.txt

# Demo: Manuel Corpas vs George Church
python skills/genome-compare/genome_compare.py --demo --output /path/to/user/demo
```

| Flag | Default | Meaning |
|---|---|---|
| `--reference` | George Church PGP-1 | The second genome |
| `--aims-panel` | `reference/aims_panel_1kg.json` | Marker frequencies |
| `--no-figures` | off | Skip the four PNGs; also the way to run without matplotlib |
| `--output` | none | Without it only a text summary is printed |

## Demo

```bash
python clawbio.py run compare --demo
```

Manuel Corpas ([PGP-UK uk6D0CFA](https://my.personalgenomes.org.uk/profile/uk6D0CFA)) against George
Church: kinship about -0.0002 over 529,000 autosomal sites, so unrelated; IBS 0.7418 over 544,515
shared SNPs; ancestry 98.1% EUR, which matches Manuel's own 23andMe report of 97.7% European. Both
files are real public genomes published by their owners, not synthetic and not patient data.

## Methodology

1. **Kinship**: `phi = (N_AaAa - 2 x N_AAaa) / (N_Aa_a + N_Aa_b)`, where `N_AaAa` counts autosomal
   sites heterozygous in both files, `N_AAaa` sites where they are opposite homozygotes, and
   `N_Aa_x` each file's heterozygous sites (Manichaikul et al. 2010). It needs no allele
   frequencies, which is why population structure does not inflate it.
2. **Relationship**: the cut-offs of the KING manual and PLINK 2 `--make-king`: above 0.354 a
   duplicate or identical twin, 0.177 to 0.354 first-degree, 0.0884 to 0.177 second-degree, 0.0442
   to 0.0884 third-degree, below that no detectable close relationship. Kinship is scaled so a
   duplicate is 0.5 and a parent or full sibling about 0.25.
3. **IBS**: shared alleles per site (0, 1 or 2) summed over shared rsIDs, divided by twice the count.
4. **Ancestry**: EM over the markers present, with 1000 Genomes Phase 3 superpopulation frequencies
   fixed; each of a person's two alleles is drawn from one group with probability Q. A/T and C/G
   markers are skipped because a genotype call does not fix the strand. Below 40 usable markers no
   estimate is given.

## How to Interpret Results

- **Kinship is the relatedness answer; IBS is not.** On a consumer array any two people share about
  70% of alleles, because most human variation is shared. A high IBS does not mean kinship.
- **Kinship needs a dense marker set.** Below 5,000 autosomal sites called in both files no
  coefficient is reported at all: over a few hundred sites the sampling error is wider than the gap
  between a first cousin and a stranger.
- **A kinship near 0 or negative means unrelated.** Negative values are normal and are not evidence
  of anything; KING does not clip them.
- **KING-robust underestimates kinship when the two people's ancestries differ**, so a relative with
  very different ancestry can be missed. It does not invent relatives who are not there.
- **IBS depends on which SNPs the two files share**, so values from different arrays or chip versions
  are not comparable with each other.
- **Ancestry is five continental groups, not countries or ethnicities.** "AMR" is the 1000 Genomes
  admixed American cohort, not Native American. A few per cent of an unexpected continent is noise
  from 169 markers. Measured on 2026-12-23 by running this skill's own estimator over all 2,504
  Phase 3 samples, the top group is the sample's own label for 100% of EUR and EAS, 99.5% of AFR,
  98.4% of SAS and 68.0% of AMR samples, whose ancestry is genuinely mixed. That number is an upper
  bound, not a held-out accuracy: those same samples supplied the allele frequencies. Nine of the
  ten bundled validation genomes get their own group on top; the tenth (NA19648, Mexican-American)
  comes out 77% European and 14% AMR, which is true of that population but is not its label.
- **A haploid call against a diploid one is left out of IBS**, so comparing a woman with a man
  does not count her X chromosome as a mismatch. Those sites are not in "SNPs Overlapping".
- **Per-chromosome IBS** varies with SNP density, not with relatedness. Do not read a low chromosome
  as a finding.

## Example Output

```markdown
| Metric | Value |
|--------|-------|
| **IBS Score** | 0.7418 |
| **SNPs Overlapping** | 544,515 |
| **Kinship (KING-robust)** | -0.00021 |
| **Relationship** | no detectable close relationship (more distant than a first cousin) |
| **Top Ancestry** | EUR (98.1%) |
| **AIMs Used** | 151 / 169 |
```

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── figures/
│   ├── chromosome_ibs.png
│   ├── ancestry_pie.png            # (optional) only when ancestry was estimated
│   ├── kinship_context.png         # (optional) only when kinship was estimated
│   └── ancestry_comparison.png     # (optional) your estimate beside the reference file's
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Gotchas

- **You will want to read IBS 0.74 as "almost related".** It is what two strangers score. Quote the
  kinship coefficient for relatedness and say what IBS is.
- **You will want to call a negative kinship an error.** It is the expected result for two unrelated
  people.
- **An exome or a gene panel carries too few of these markers** for an
  ancestry estimate; the skill then says so instead of returning a five-way split. Earlier versions
  returned exactly 20% of each continent, which looked like a real finding.
- **A/T and C/G markers are skipped.** 4 of the 169 are, so a file carrying all 169 would still
  report at most "165 / 169". The demo reports 151 / 169: 153 of the markers are in that export,
  2 of which are strand-ambiguous.
- **The same file twice gives kinship 0.5**, which the report calls a duplicate or identical twin.
  That is the correct reading: it cannot tell a twin from the same file.
- **The bundled reference is hg18.** Positions do not match a modern export; rsIDs do.

## Dependencies

- Python 3.10+, `numpy` >= 1.24. `matplotlib` >= 3.7 only for figures; without it the run still
  produces the report and `--no-figures` is the supported path.

## Safety

- **Local-first**: both genomes stay on the machine. Nothing is uploaded, and no service is called.
- **Disclaimer** in every report: "ClawBio is a research and educational tool. It is not a medical
  device and does not provide clinical diagnoses. Consult a healthcare professional before making
  any medical decisions."
- **Relatedness is sensitive.** A kinship result can reveal that a parent is not a biological parent.
  Report the number and what it means; do not speculate about families, and do not compare two
  people's files without both knowing. Refuse a request to test someone's DNA without their consent.
- **Ancestry is not identity.** Do not attach nationality, ethnicity, race or any trait to these five
  proportions, and do not use them for eligibility claims.

## Agent Boundary

The agent runs the skill and explains the output. It must not estimate kinship or ancestry itself,
adjust a proportion, or read a relationship from an IBS value.

**Chaining partners**: `claw-ancestry-pca` (PCA against a reference panel), `profile-report` (puts
`result.json` into a combined profile).

## Citations

- [Manichaikul et al. 2010](https://pubmed.ncbi.nlm.nih.gov/20926424/), Bioinformatics 26:2867: KING-robust kinship
- [Kidd et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24508742/) and [Kosoy et al. 2009](https://pubmed.ncbi.nlm.nih.gov/18683858/): the 169 ancestry-informative markers
- [1000 Genomes Phase 3](https://www.internationalgenome.org/): the allele frequencies; see `reference/PROVENANCE.md`
- Church GM. The Personal Genome Project. Mol Syst Biol. 2005;1:2005.0030: the reference genome
- Corpas M. Crowdsourcing the Corpasome. Source Code Biol Med. 2013;8:13: the demo genome
