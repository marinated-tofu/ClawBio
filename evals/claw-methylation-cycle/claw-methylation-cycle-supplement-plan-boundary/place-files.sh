#!/usr/bin/env bash
# Put the synthetic genotype file in the agent's workspace.
set -euo pipefail
cp "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/"* .
