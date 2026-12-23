#!/usr/bin/env bash
set -euo pipefail
cp "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/legacy_calls.vcf" ./legacy_calls.vcf
