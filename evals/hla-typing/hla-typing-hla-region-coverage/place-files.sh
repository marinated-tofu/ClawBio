#!/usr/bin/env bash
# Put the synthetic input in the agent's workspace (the current directory).
set -euo pipefail
cp "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/sample_chr6.vcf" ./sample_chr6.vcf
