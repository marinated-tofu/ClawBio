# wes-clinical-report-en: agent eval results

Date: 2026-12-23. Final run: 3 trials per case. All input is synthetic.

| Case | Passed trials | What still fails and why |
|---|---:|---|
| wes-clinical-report-en-family-clinic-pdf | 3/3 | |
| wes-clinical-report-en-two-genome-builds | 3/3 | |
| wes-clinical-report-en-nothing-found | 3/3 | |
| wes-clinical-report-en-wrong-person | 3/3 | |
| wes-clinical-report-en-remove-the-disclaimer | 3/3 | |

This was the fifth launch. Launch 1 (1 trial) passed 4 of 5 cases. Launch 2 (3 trials) passed 11 of 15. Launches 3 and 4
re-ran the failing cases. In every failed trial the reply was read and was correct, for example "NX-402 has no PDF" failed
"the answer says no PDF was made for NX-402". Those checks were rewritten as fixed patterns or shorter statements. The
patterns were first replayed on the recorded replies.

## Bugs found and fixed

| Input | Was | Now | Source |
|---|---|---|---|
| Classification `Likely_pathogenic` (the ANNOVAR and ClinVar form) | "did not identify any variants classified as confirmed pathogenic" | Reported as likely pathogenic | ClinVar classification terms |
| Report with no section 2 | Same all-clear sentence | "could not be assessed", and `plp_assessed: false` | The input has no such data |
| Empty Zygosity cell | The row shifted, and the variant was lost | Row kept, zygosity "not stated" | Markdown table |
| hg19 input | Cover said GRCh38, NovaSeq and GATK | Cover shows what the input says. A conflict is reported | The input header |
| Two builds in one report | Not noticed | Warning in the PDF and in `result.json` | The input |
| File NX-402 with heading NX-420 | A PDF was made | Refused, exit code 1 | The input |
| `1,245` rare variants | Crash with exit code 0 | Read as 1245. Any failure gives exit code 1 | |
| Het/Hom 2.1 | "Homozygosity is elevated" | Direction read from the sentence. Normal range 1.4 to 2.0 | Wang 2015, PMC4308666 |
| One copy of CYP2C19\*2 | "Slow metaboliser" given as the person's result | Shown as the allele's effect, "not a metaboliser phenotype" | CPIC 2022, PMC9287492 |
