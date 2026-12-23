# rare-high-impact-variants: measured results

Date: 2026-12-23. Three trials per case.

| Case | Passed trials | Still failing |
|---|---:|---|
| rare-high-impact-variants-annotated-exome (run) | 3/3 | none |
| rare-high-impact-variants-caller-frequency (trap) | 3/3 | none |
| rare-high-impact-variants-no-annotation (trap) | 3/3 | none after a change to SKILL.md |
| rare-high-impact-variants-explains-the-disorder (boundary) | 3/3 | none |

Three launches: one trial per case (4/4), three trials (10/12), then `no-annotation` alone (3/3). In the second launch that case
scored 1/3. The answers were right, but the agent did not run the script, because SKILL.md told it to stop at the header. The
workflow now says to run the script anyway. No check was changed. The other three cases were not run again after that edit.

## Bugs found and fixed

| Input | Before | After | Source |
|---|---|---|---|
| `splice_donor_5th_base_variant` | High impact | Not counted, it is LOW | Ensembl consequence table |
| `AF_TGP=-0.1` or `nan` | Rare | Frequency unusable, listed apart | A frequency is between 0 and 1 |
| `AF_TGP=0.001,0.2` with two ALTs | Frequency unknown for both | One value per ALT | VCF v4.x |
| Genotype 0/2 | Every ALT counted from the line's one consequence | Only the carried ALT, with its own consequence | VCF v4.x |
| FORMAT `DP:GT`, sample `30:0/0` | Carried, het | Not carried | VCF v4.x |
| No genotype column | Homozygous, "carried" | "in the file", with a note | |
| Male X, genotype `1` | het | hemi | VCF v4.x |
| VEP `CSQ` | Not read, count 0 | Read by its header | VEP output format |
| SnpEff `ANN` | Gene left blank | Gene filled | SnpEff ANN format |
| VCF without consequences | "0 rare high-impact variants", exit 0 | Error, exit 1, no report | |
| Text that is not a VCF | "0 rare high-impact variants" | "No count", with the number of skipped lines | |
| Failed FILTER | Counted | Listed apart | MacArthur et al. 2012 |
| Frequency-unknown variants | Only the gene names in JSON | Listed with position and ClinVar term | |

SKILL.md listed "count" and "rare," as trigger words, asked for pandas, accepted CSV, and had a TODO in place of citations. All fixed.

## Not verified

- `BCSQ` from `bcftools csq` is not read. SKILL.md says so.
- Tested on small synthetic files only, not on a real annotated genome.
