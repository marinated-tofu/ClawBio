#!/usr/bin/env bash
# Runs the SORT1 example (needs the EBI site). For an offline run: --demo synthetic_offline
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$DIR/../gwas_catalog_region_fetch.py" --demo --output "${1:-/tmp/gwas_catalog_demo}"
