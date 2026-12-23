#!/usr/bin/env bash
# The skill's cache is valid for 24 hours, so stamp the saved responses with the current time.
set -euo pipefail
cp -R "$(dirname "${BASH_SOURCE[0]}")/files/." .
sed -i.bak "s/\"_cached_at\": 0/\"_cached_at\": $(date +%s)/" clinpgx_cache/*.json
rm -f clinpgx_cache/*.bak
