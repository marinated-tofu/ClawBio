#!/usr/bin/env bash
# Sync every optional-dependency extra that can share one environment.
#
# `uv sync --all-extras` cannot be used: polars-bio pins pyarrow==24.0.0 and
# drug-repurposing-screen requires >=26.0.1, and that conflict is declared
# under [tool.uv] in pyproject.toml so both can be locked. uv rejects a sync
# that asks for both at once. This syncs everything except polars-bio, whose
# tests run in an environment of their own (see the polars-bio job in ci.yml).
#
# The list is read from pyproject.toml rather than written out here, so a new
# extra is picked up without touching this file.
set -euo pipefail

mapfile -t extras < <(
  uv run --no-project --quiet python - <<'PY'
import tomllib
with open("pyproject.toml", "rb") as fh:
    names = tomllib.load(fh)["project"]["optional-dependencies"]
for name in names:
    if name != "polars-bio":
        print(name)
PY
)

args=()
for extra in "${extras[@]}"; do args+=(--extra "$extra"); done
echo "Syncing ${#extras[@]} extras (every one but polars-bio)"
uv sync --locked "${args[@]}" "$@"
