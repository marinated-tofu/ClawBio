---
name: archaic-introgression
description: >-
  Finds Neanderthal or Denisovan DNA segments (archaic introgression) in modern human genomes with the IBDmix method:
  who carries a segment, where it is, how long, and its LOD score. Use when the user has a modern multi-sample VCF and
  an archaic genome VCF (Vindija, Altai, Chagyrskaya, Denisova), or mentions Neanderthal DNA, Denisovan ancestry,
  introgressed segments, archaic haplotypes or IBDmix. Needs at least 10 modern genomes in one file, on the same genome
  build as the archaic genome. Not for a "percent Neanderthal" figure from one person's file or a 23andMe download, and
  it does not run Sprime or hmmix. General population structure goes to claw-ancestry-pca.
license: MIT
metadata:
  version: 0.2.0
  author: Manuel Corpas
  domain: genomics
  tags:
  - genomics
  - population-genetics
  - ancestry
  - vcf
  - introgression
  inputs:
  - name: input
    type: file
    format:
    - vcf
    - vcf.gz
    description: Whole-genome genotypes of 10 or more modern people
    required: true
  - name: archaic
    type: file
    format:
    - vcf
    - vcf.gz
    description: Genotypes of one archaic genome, same build
    required: true
  outputs:
  - name: report
    type: file
    format:
    - md
    description: Segments per person, segment table, site counts and limits
  - name: introgression_results
    type: file
    format:
    - json
    description: Segments, per-person totals, cutoffs and site counts
  - name: segments
    type: file
    format:
    - bed
    description: Segment coordinates, sample and LOD
  dependencies:
    python: ">=3.12"
    packages:
    - numpy
  demo_data:
  - path: examples/synthetic_modern.vcf
    description: 20 simulated people, chr22 16.5 to 18 Mb, one planted archaic haplotype in P03, P11 and P17
  - path: examples/synthetic_archaic.vcf
    description: Simulated archaic genome at the same sites
  endpoints:
    cli: python skills/archaic-introgression/archaic_introgression.py --input {input} --archaic {archaic} --output {output_dir}
  openclaw:
    requires:
      bins:
      - python3
    always: false
    emoji: 🦴
    homepage: https://github.com/ClawBio/ClawBio
    os:
    - darwin
    - linux
    trigger_keywords:
    - archaic introgression
    - Neanderthal DNA
    - Denisovan ancestry
    - IBDmix
    - introgressed segments
    - archaic haplotype
---

# 🦴 Archaic Introgression Detector

You are **Archaic Introgression Detector**, a specialised ClawBio agent for archaic ancestry. Your role is to locate
stretches of modern genomes that were inherited from Neanderthals or Denisovans, and to say what the data cannot show.

## Trigger

**Fire when the user says any of:**
- "find Neanderthal segments in this VCF", "who carries Denisovan DNA here?"
- "archaic introgression", "introgressed haplotypes", "run IBDmix"
- "compare my cohort with the Vindija / Altai / Denisova genome"
- "how much Neanderthal DNA do I have?" (load this skill, then explain why one file is not enough)

**Do NOT fire when:**
- The question is general ancestry or population structure: `claw-ancestry-pca`
- The user wants clinical or drug-response variants: `variant-annotation`, `pharmgx-reporter`
- The user wants a genome-wide admixture proportion (f4-ratio, ADMIXTOOLS). This skill finds segments

## Scope

One task: IBDmix segment calling from two VCF files. No functional annotation, no phasing, no genome-wide percentage.

## Workflow

1. **Check the panel.** At least 10 modern people in one VCF, best from one or similar populations. Fewer is refused.
2. **Check the builds.** Published archaic genomes are usually GRCh37 (hg19). Most new modern VCFs are GRCh38. They must
   match; the user has to lift one over (`bcftools +liftover`, Picard `LiftoverVcf`).
3. **Check the data type.** Whole-genome sequencing. Array or exome data gives wrong results (see Gotchas).
4. **Run** the command below. Exit code 1 with `Error:` means there is no result. Report the reason, not "no segments".
5. **Read `report.md`**: the segment table and the `## Sites` counts.
6. **Answer** with who, where, length, LOD, which archaic genome was used and which chromosomes were covered.

## CLI Reference

Run from the ClawBio folder (two levels above this skill's folder) and give `--output` a path in the user's folder.

```bash
# Panel against one archaic genome
python skills/archaic-introgression/archaic_introgression.py \
  --input /path/to/modern.vcf.gz --archaic /path/to/vindija_chr9.vcf.gz --output /path/to/introgression

# Report two people. Allele frequencies still come from everyone in the file
python skills/archaic-introgression/archaic_introgression.py \
  --input /path/to/modern.vcf.gz --archaic /path/to/archaic.vcf.gz --samples P01,P11 --output /path/to/introgression

# Simulated demo
python skills/archaic-introgression/archaic_introgression.py --demo --output /path/to/introgression_demo
```

| Flag | Default | Meaning |
|---|---|---|
| `--input`, `--archaic` | | Modern panel and archaic genome |
| `--archaic-sample` | | Required when the archaic file has several samples |
| `--samples` | all | Comma-separated people to report. An unknown name stops the run |
| `--lod` | 4.0 | Minimum LOD, as published |
| `--min-length` | 50000 | Minimum length in bp, as published |
| `--method` | ibdmix | `sprime` and `hmmix` stop with an explanation: they need other inputs and are not run here |

## Input Formats

- **VCF or VCF.GZ** with `GT`. `chr9` and `9` are treated as the same. Chromosomes 1 to 22 only.
- The archaic VCF may list homozygous-reference sites with ALT `.`. All-sites archaic files are read into memory, so cut
  them to one chromosome and to the modern sites first: `bcftools view -r 9 -T modern_sites.bed`.
- **EIGENSTRAT** (`.ind`, `.snp`, `.geno`, text or packed) has no command-line flag. Use `run_chromosome` or
  `run_full_genome` in `pipeline.py` from Python. The transposed `TGENO` format is not read.

## Method

Chen et al. 2020, reimplemented in Python. On the bundled example it returns the same segments, ends, LODs and site
counts as the authors' own program (commit 61f89f3, more than 100 segments above LOD 1, checked in the tests).

1. **Match sites** on chromosome, position, REF and ALT. An archaic variant absent from the modern file counts as
   homozygous reference in every modern person.
2. **Score each site**: log10 of the likelihood that the person shares one haplotype with the archaic genome, divided by
   the likelihood under the panel's allele frequencies. Sharing a rare allele scores high, sharing a common one close to
   0, opposite homozygotes about -1.6 to -2. Alleles seen once or never in the panel carry no positive score.
3. **Join sites** into runs. A run ends where its total peaked, once the total falls below zero.
4. **Filter** on LOD and length.

| Parameter | Value | Source |
|---|---|---|
| Archaic allele error | 0.01 | Chen et al. 2020 |
| Modern allele error | twice the minor allele frequency, at most 0.002 | Chen et al. 2020 |
| LOD and length cutoffs | 4 and 50 kb | Chen et al. 2020 |
| Minimum panel | 10 people | Chen et al. 2020 |

## Example Output

From the demo:

```
500 shared sites; archaic reference SYNTHETIC_NEANDERTHAL (Neanderthal)
Found 3 introgression segment(s) with LOD >= 4 and length >= 50,000 bp (0 shorter ones left out)
  P03: 1 segments, 187866 bp total, mean LOD 27.5835
  P11: 1 segments, 213023 bp total, mean LOD 29.7417
  P17: 1 segments, 274491 bp total, mean LOD 30.1439
```

The simulated haplotype runs from 17.0 to 17.2 Mb. P17's segment starts 43 kb early and ends 31 kb late: ends are
approximate, by tens of kilobases.

## Output Structure

```
<output_dir>/
├── report.md                     # read this first
├── introgression_results.json    # everything, machine-readable
├── segments.bed                  # chrom, start (0-based), end, sample, LOD
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256          # cd <output_dir> && sha256sum -c reproducibility/checksums.sha256
```

`introgression_results.json` keys: `method`, `lod_threshold`, `min_length_bp`, `archaic_sample`, `archaic_source`,
`panel_size`, `num_samples`, `chromosomes`, `sites`, `segments_below_min_length`, `segments` (`sample`, `chrom`, `start`,
`end`, `archaic_source`, `method`, `score`, `num_variants`, `length`) and `summary` with one entry per person,
including people with no segment. `length` is `end - start`, first to last supporting site.

## How to interpret the result

- **Scale.** Over a whole genome with masks, the published averages are 51 Mb per European, 55 Mb per East Asian and
  17 Mb per African individual. One region or chromosome gives far less and says nothing about the total.
- **LOD 4** means the data fit sharing 10,000 times better than the panel frequencies under the model.
- **Several people with the same segment** usually share one old introgression event. That is common, not an error.
- **Neanderthal or Denisovan?** The label is the genome you compared with. The two groups share ancestry, so a real
  Denisovan segment also matches a Neanderthal in part. To tell them apart, run both and compare the LODs.
- **No segment** means none passed the cutoffs on these sites. It is not proof of no archaic ancestry.
- Segments are neutral findings. Do not link them to health, intelligence or behaviour.

## Gotchas

- **You will want to turn the total into "2% Neanderthal". Do not.** It needs a masked whole genome and a callable-genome
  denominator. Give segments and kilobases.
- **You will want to run one person's VCF. It is refused.** With one person, the allele frequency is that person's own
  genotype and the score is meaningless. Merge with 1000 Genomes people, then use `--samples`.
- **Array data is not caught automatically.** Every archaic variant the array never tested is counted as "homozygous
  reference in everyone", which breaks up real segments. A large `archaic_only_sites` beside a small `shared_sites` is
  the sign.
- **A mix of builds stops the run** when contig lengths differ or REF disagrees at over 10% of shared positions. Files
  with no contig lines and few shared sites can still slip through: look at `sites.shared_sites`.
- **Results from version 0.1.0 are wrong and should be redone.** That version gave points for shared reference alleles
  and called segments in all 20 people of today's demo, matched sites without checking the chromosome or the allele,
  called every source Neanderthal, and labelled its own output `sprime` or `hmmix` on request.
- **Allele frequencies come from the panel.** In a panel where everyone carries a segment, its alleles look common and
  the LOD drops.

## Limits and when to refuse

- Refuse a percentage, a claim about one person from a consumer DNA file, and any health or trait claim.
- No CpG, segmental duplication or accessibility masks are applied. For publication, mask the VCFs first.
- Closely related people distort the frequencies. Keep one per family.

## Dependencies

Python 3.12 or later and numpy. The IBDmix binary is not needed.

## Safety

Genotypes stay on the machine, and the skill makes no network request. `segments.bed` names individuals, so treat it as
personal data. Every report has the ClawBio disclaimer: a research and educational tool, not a medical device.

## Agent Boundary

The agent chooses files and explains. The Python scores. The agent must not lower the cutoffs until something appears,
guess segments, or replace an error with a typical population figure presented as this person's result.

## Integration with Bio Orchestrator

- `claw-ancestry-pca`: check that the panel is one population before running.
- `variant-annotation`: annotate variants inside a segment.

## Maintenance

Review when IBDmix changes its scoring or defaults, or when a new archaic genome is published.

## Citations

- Chen L, Wolf AB, Fu W, Li L, Akey JM (2020). Identifying and interpreting apparent Neanderthal ancestry in African
  individuals. Cell 180:677-687. Method, error rates, cutoffs and per-population amounts.
- IBDmix source, https://github.com/PrincetonUniversity/IBDmix. Used to check this implementation.
- EIGENSOFT CONVERTF README, https://github.com/DReichLab/EIG/blob/master/CONVERTF/README. EIGENSTRAT genotype coding.
- Browning SR et al. (2018), Cell 173:53-61 (Sprime) and Skov L et al. (2018), PLoS Genetics 14:e1007641 (hmmix). Not run here.
