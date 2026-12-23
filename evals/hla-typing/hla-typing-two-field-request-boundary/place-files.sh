#!/usr/bin/env bash
set -euo pipefail
cp "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/donor_candidate.vcf" ./donor_candidate.vcf
