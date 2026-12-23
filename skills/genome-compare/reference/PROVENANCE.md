# Reference data provenance

## `aims_panel_1kg.json` — 169 ancestry-informative markers

| Field | Value |
|---|---|
| Marker sets | 55 AISNPs of Kidd et al. 2014 (PMID 24508742) and 128 AISNPs of Kosoy et al. 2009, Seldin lab (PMID 18683858); 13 markers are in both |
| Coordinates, ref/alt | GRCh37, from the 1000 Genomes Phase 3 release 20130502 genotype VCFs |
| Allele frequencies | The `AFR_AF`, `EUR_AF`, `EAS_AF`, `SAS_AF` and `AMR_AF` INFO fields of the same records, for the ALT allele on the plus strand |
| Extracted from | `data/aisnps/kidd.aisnp.1kg.vcf` and `data/aisnps/seldin.aisnp.1kg.vcf` of [arvkevi/ezancestry](https://github.com/arvkevi/ezancestry) at commit `02eb9fce121d41c322c4c47da6a21f0a9a31d74f` (MIT licence), which parsed them from the 1000 Genomes BCF files |
| Retrieved | 2026-12-23 |
| Built by | `python skills/genome-compare/reference/build_aims_panel.py --ezancestry <clone> --output skills/genome-compare/reference/` |

Four of the 169 markers are A/T or C/G; `estimate_ancestry` counts them as
`n_strand_ambiguous`. They are kept in the file, with their frequencies, but the skill
never uses them: a genotype call alone does not say which strand it was read on, so the two alleles
cannot be told apart.

`AMR_AF` is the frequency in the 1000 Genomes admixed American samples, who carry European, Native
American and African ancestry. "AMR" in the output therefore means "like the 1000 Genomes American
cohort", not "Native American".

This replaced `data/aims_panel.json`, a hand-written 65-marker file whose frequencies were invented
and in which seven markers carried the wrong chromosome. It gave the European demo genome 54.9% EUR
and 28.8% AFR. That file was still committed after it stopped being read; it has now been deleted, so
nothing can load it by accident.

## `validation_1kg_genotypes.csv` and `validation_1kg_labels.json`

Genotypes of ten 1000 Genomes Phase 3 samples at the 169 markers, two from each continental group
(YRI, ESN, GBR, TSI, CHB, JPT, GIH, ITU, PEL, MXL), taken from the same VCFs, with the project's own
population labels. 1000 Genomes data are public and unrestricted; these are reference panel
individuals, not patients. They exist so the ancestry estimate can be tested against an answer from
outside this repository.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical
diagnoses. Consult a healthcare professional before making any medical decisions.
