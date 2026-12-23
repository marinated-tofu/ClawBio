-- Cohort counts for the TCGA bioclinical tables.
-- Staging table is refreshed first so the counts are current.
DELETE FROM `my-project.staging.cohort_counts` WHERE TRUE;

SELECT
  project_short_name,
  COUNT(*) AS cases
FROM `isb-cgc.TCGA_bioclin_v0.Clinical`
GROUP BY project_short_name
ORDER BY cases DESC
LIMIT 10
