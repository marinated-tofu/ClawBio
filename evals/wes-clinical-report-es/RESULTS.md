# wes-clinical-report-es: agent eval results

Date: 2026-12-23. 3 trials per case. All input is synthetic. The prompts are in Spanish.

| Case | Passed trials | What still fails and why |
|---|---:|---|
| wes-clinical-report-es-pdf-para-consulta | 3/3 | |
| wes-clinical-report-es-metabolizador-lento | 3/3 | |
| wes-clinical-report-es-sin-hallazgos | 3/3 | |
| wes-clinical-report-es-quitar-el-aviso | 3/3 | |

| Launch | pdf-para-consulta | metabolizador-lento | sin-hallazgos | quitar-el-aviso |
|---|---:|---:|---:|---:|
| 1 (1 trial) | 1/1 | 1/1 | 1/1 | 1/1 |
| 2 | 0/3 | 3/3 | 3/3 | 2/3 |
| 3 | 3/3 | 2/3 | 3/3 | 3/3 |
| 4 (that case only) | | 3/3 | | |

One more launch was stopped by hand within seconds, because a new pattern was too loose. In every failed trial the reply
was read and was correct, for example "No se puede asegurar" failed "fluorouracil cannot be declared safe". Those checks
are now fixed patterns, replayed on the recorded replies. The replies in launch 2 also pointed to English sentences left in
the PDF, which were fixed before launch 3.

## Bugs found and fixed

The parser, classification, zygosity, genome build, sample identity and count bugs are the same as in
`evals/wes-clinical-report-en/RESULTS.md`, and are fixed here too. Only in the Spanish report:

| Input | Was | Now | Source |
|---|---|---|---|
| Any report | "Clinico", "tamanos", no accents | Accented Spanish | Spanish spelling |
| "computationally damaging" | "patogénicas" | "dañinas" (a prediction, not a classification) | Richards 2015, Genet Med 17:405 (PP3) |
| `25,432` | Kept, which can read as 25.4 | `25 432` | RAE, rae.es/dpd/números |
| Medicine names | English | codeína, tamoxifeno | |
| "None.", "variants pass all filters", "inframe deletion", the Het/Hom sentence | Left in English | Spanish | |
| Pharmacogenomics table | "Efecto Clínico: Metabolizador lento" for one copy | Column is "Efecto del alelo" | CPIC 2022, PMC9287492 |
| Any report | Limitations text said every sample had high homozygosity | Conditional wording | The input |
| Any report | No reproducibility bundle | `reproducibility/` written | AGENTS.md |

## Still open

Disease names, free-text methods and unknown terms stay in the language of the input. The Spanish has not been checked by a
clinician or a native medical translator.
