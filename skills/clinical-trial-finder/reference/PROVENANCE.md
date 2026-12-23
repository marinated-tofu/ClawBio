# Saved reference responses

## `ctgov_brca1_breast_cancer_response.json`

- Source: ClinicalTrials.gov API v2, `https://clinicaltrials.gov/api/v2/studies`
- Query: `query.cond=BRCA1 breast cancer`, `pageSize=8`, `format=json`,
  `fields=` the skill's `CT_FIELDS` (see `constants.py`)
- Retrieved: 2026-12-23
- Contents: the first page of 8 studies, verbatim, plus the API's `nextPageToken`.
- Used by: `tests/test_clinical_trial_finder_known_answers.py`, so the normalisation,
  status/phase mapping and FHIR conversion are pinned against a real API response rather
  than against a fixture written from the code's own output.

The records are public registry entries, not patient data. They are a point-in-time copy:
statuses and phases on ClinicalTrials.gov change, so these values are the answer for *this
snapshot*, which is what the tests assert.
