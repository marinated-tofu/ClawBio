#!/usr/bin/env bash
set -euo pipefail
cp "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/pgx_panel.vcf" ./pgx_panel.vcf
