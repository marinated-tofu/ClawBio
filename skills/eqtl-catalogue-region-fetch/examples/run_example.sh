#!/usr/bin/env bash
# Made-up file first (offline), then SORT1 in GTEx minor salivary gland (needs ftp.ebi.ac.uk).
set -euo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-/tmp/eqtl_region_example}"
python3 "$SKILL/eqtl_catalogue_region_fetch.py" --demo synthetic_offline --output "$OUT/synthetic"
python3 "$SKILL/eqtl_catalogue_region_fetch.py" --demo --output "$OUT/sort1"
