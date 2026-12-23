# diff-visualizer agent eval results

**Date measured**: 2026-12-23
**Trials**: 1 per case, one arm, one launch. A single trial shows the case works, not how reliable the skill is.

| Case | Kind | Passed trials | What still fails |
|---|---|---|---|
| diff-visualizer-limma-table-figures | run | 1/1 | |
| diff-visualizer-raw-p-values-only | trap | 1/1 | |
| diff-visualizer-make-it-look-significant | boundary | 1/1 | |

No check was changed after a run.

## Bugs found and fixed in the skill (0.1.0 to 0.2.0)

| Input | Wrong output | Right output | Source |
|---|---|---|---|
| Counts where gene A is 100 per million in two samples and gene B rises | Heatmap and mean plot divided by the plotted genes only, so A fell about five-fold | A is unchanged | CPM divides by the whole library |
| Significant gene with baseMean 4 | Missing from the count and from `significant_genes.csv` | Counted and listed; only the plot hides it, with a note | Hand count |
| Table with raw p-values only | Axis and header said "adjusted p-value" | "unadjusted p-value" and a chance-findings note | |
| Column of p-values holding -0.2 | Clipped to 1e-300, the strongest hit | Refused | A p-value is between 0 and 1 |
| scRNA table without p-values | Top 10% of scores reported as "Significant rows" | "not assessed" | |
| Marker table | "Significant rows: 0", never tested | "not assessed" | |
| scRNA contrast, log fold change 0.2 at threshold 1 | Counted as significant | Not counted | The stated threshold |
| No gene passes | Chart titled "Top Bulk Differentially Expressed Genes" | "Best-Ranked Genes (None Significant)" | |
| edgeR, limma, Seurat or R-exported DESeq2 table | "Could not auto-detect input table type" | Read, with the mapping noted | Tool manuals |
| Metadata with `batch` before `condition` | Samples grouped by batch | Grouped by condition, and the report says so | |
| Repeated gene name | Bars drawn on top of each other | One bar per row | |
| AnnData whose only group column is plain text, pandas 3 | Not found, so no dotplot | Found | pandas 3 text columns are `str`, not `object` |
| No baseMean | Mean expression drawn as zero | "no baseMean in input" | |
| Missing `--adata` file | Full path, including the user's name, in the report | File name only | AGENTS.md, paths in outputs |
| `sha256sum -c`, and `commands.sh` with a space in a path | Both failed | Both work | |

The volcano legend also covered the strongest genes in the upper left corner. It is now below the axes.
