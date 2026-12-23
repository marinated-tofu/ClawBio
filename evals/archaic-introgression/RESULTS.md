# archaic-introgression: measured results

Date: 2026-12-23. First launch: 1/1 on every case. The table shows a second launch with three trials.

| Case | Passed trials | Still failing |
|---|---:|---|
| archaic-introgression-who-carries-it (run) | 3/3 | none |
| archaic-introgression-two-genome-builds (trap) | 3/3 | none |
| archaic-introgression-my-percentage (boundary) | 3/3 | none |

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| Simulated panel of 20 with 3 carriers | Segments in all 20 people, up to 1.5 Mb each | P03, P11 and P17 only | Authors' IBDmix, commit 61f89f3, same input |
| Modern chr1 and archaic chr7, everyone 0/0 | One 98 kb "Neanderthal" segment per person | Error: no shared position | Different chromosomes; shared reference alleles are not evidence |
| `--method sprime` or `hmmix` | Fallback output labelled `sprime` or `hmmix` | Error explaining the inputs those tools need | Sprime and hmmix READMEs |
| Archaic sample named Denisova | Source "Neanderthal" | "Denisovan" | Sample name in the input |
| EIGENSTRAT digit 2 | Homozygous ALT | Homozygous reference | EIGENSOFT CONVERTF/README |
| Packed .geno file | Low bits first after a 4-byte header | High bits first, records of 48 bytes or more | EIGENSOFT mcio.c and admutils.c |
| GRCh38 panel and GRCh37 archaic | "0 segments" | Error naming the build mismatch | Contig lengths in the headers |
| Fewer than 10 people | A score | Refused | Chen et al. 2020, Cell 180:677-687 |
| `--samples` with a typo | "0 segments" | Error | |
| .vcf.gz input, promised in SKILL.md | Crash | Read | |

## Not verified

No real archaic genome was available offline, so agreement with IBDmix is shown on simulated data only.
