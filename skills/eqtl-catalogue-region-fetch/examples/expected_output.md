# Expected output

## Offline, invented numbers

`--demo synthetic_offline`:

```
eqtl-catalogue-region-fetch: 33 variants -> <output>/variants.tsv
  34 rows read; 1 duplicate rsID row collapsed (1 variant carries 2 rsIDs); 33 variants returned
```

The file holds two invented genes. The demo asks for ENSG00000000001, whose top variant is 1_50000000_G_A: beta -0.9435 (SE 0.105) for A,
frequency 0.650, P = 2.257e-19. The other gene has a stronger signal and must not appear.

## SORT1 in GTEx minor salivary gland (QTD000276), from the EBI site

`--demo`, as measured on 2026-10-22: 2,833 rows read, 93 duplicate rsID rows collapsed (82 variants carry 2 to 4 rsIDs), 2,740 variants
returned. The first rows of `variants.tsv` (without the `eaf` and `rsids` columns, which were added later):

```
variant_id           chromosome  position_bp  allele_a  allele_b  beta       se        p         maf        molecular_trait_id  study_id
1_108774974_TCTAC_T  1           108774974    TCTAC     T         -0.119495  0.138769  0.390778  0.170139   ENSG00000134243     QTD000276
1_108775337_C_T      1           108775337    C         T         0.0777385  0.112256  0.489859  0.3125     ENSG00000134243     QTD000276
1_108775606_G_T      1           108775606    G         T         -0.166496  0.212651  0.435087  0.0729167  ENSG00000134243     QTD000276
```

The report should name GTEx, minor salivary gland, gene expression and 144 donors. No row should belong to another gene or lie outside
1:108774968-109774968. Rows with a missing beta, SE or P are kept with that field blank.
