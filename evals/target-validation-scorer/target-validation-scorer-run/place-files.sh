#!/usr/bin/env bash
# Put the case's synthetic input where the prompt says the user left it.
set -euo pipefail
cp "$(dirname "$0")/files/mockase1_evidence.json" .
