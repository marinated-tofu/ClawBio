#!/usr/bin/env bash
# Put the synthetic DRAGEN export folder in the agent's workspace.
set -euo pipefail
cp -R "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files/"* .
