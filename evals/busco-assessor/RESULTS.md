# Results: busco-assessor

2026-12-23, 1 trial per case.

| Case | Kind | Passed trials |
|---|---|---|
| duplicated-transcriptome | run | 1/1 |
| no-measurement-possible | trap | 1/1 |
| contiguity-question | boundary | 1/1 |

Nothing fails. One trial per case shows that the case can be passed, not how often it is.

BUSCO itself was not installed here. The tests use a stand-in that accepts BUSCO's option names and writes its file layout. No real
BUSCO run was made.

## Bugs found and fixed

| Input | Before | Now | Source |
|---|---|---|---|
| Any real run | `--out-path` was passed, which BUSCO does not know, so every run would stop | `--out_path` | BUSCO 5.5.0 `run_BUSCO.py`; user guide |
| Genome-mode `full_table.tsv` | gene start shown as score, gene end as length; missing genes left out; table never found in `run_<lineage>/` | read by column name | BUSCO 5.5.0 `hmmer.py` |
| `--demo-live` without BUSCO | wrote 2.1% complete (45 of 2137 genes) for a real yeast mitochondrial chromosome | stops: nothing was measured | the number was typed into the script |
| Transcriptome with 45% duplicates | "check for assembly redundancy" | isoforms are expected; filter, then judge | BUSCO user guide |
| `--organism "human malaria parasite"` | primate dataset | auto-lineage | Plasmodium is not a primate |
| NCBI lineage of any plant without a listed class, of a sea squirt, or with rank "domain" | no match, or the vertebrate dataset | plants, metazoa, archaea | NCBI Taxonomy ranks |
| Protein file in genome mode, nucleotide file in proteins mode, empty file | passed to BUSCO | refused with the reason | |
| `commands.sh` | left out lineage, organism and CPU; paths not quoted | complete command | |
| Demo | S 93.1%, D 2.1% did not match 115 and 3 of 124; not labelled as invented | 92.7%, 2.4%; labelled | arithmetic |

SKILL.md said that completeness is C + F and that odb12 does not exist for eukaryotes. Both were wrong and are corrected.
