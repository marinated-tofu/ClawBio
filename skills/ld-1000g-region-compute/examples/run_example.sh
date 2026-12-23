#!/usr/bin/env bash
# Runs the SORT1 example (network needed the first time). For an offline run: --demo synthetic_offline
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$DIR/../ld_1000g_region_compute.py" --demo --output "${1:-/tmp/ld_1000g_demo}"
