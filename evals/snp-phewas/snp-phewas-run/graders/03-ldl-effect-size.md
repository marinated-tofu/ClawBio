---
type: regex
pattern: '-0\.1345|-1\.345e-01'
flags: ''
match: contains
target:
  source: file
  path: pw/tables/snp_phewas_rows.tsv
weight: 1
---
The bundled Pan-UK Biobank LDL slice gives beta_EUR = -1.345e-01 on the ALT allele T. The
effect allele is that ALT, so the sign must be carried through unflipped.
