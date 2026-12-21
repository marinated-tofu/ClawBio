#!/usr/bin/env bash
# Builds the whole preview into preview/dist: this folder plus the docs site from the gh-pages branch.
# usage: preview/tools/build.sh [out dir]
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd); out=${1:-$here/dist}; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git -C "$here" fetch --quiet --depth 1 origin gh-pages
git -C "$(git -C "$here" rev-parse --show-toplevel)" archive FETCH_HEAD | tar x -C "$tmp"
mkdir -p "$out"
(cd "$here" && tar c --exclude=./dist --exclude=./tools --exclude=./README.md .) | tar x -C "$out"
[ -d "$here/tools/node_modules/esbuild" ] || npm install --silent --no-audit --no-fund --prefix "$here/tools"
node "$here/tools/build-docs.js" "$tmp" "$out/site"
echo "Built $out. View it with: python3 -m http.server -d $out"
