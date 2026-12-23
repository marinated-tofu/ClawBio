#!/usr/bin/env bash
# Put the synthetic inputs in the agent's workspace.
set -euo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/files"
cp -r "$src"/. .
