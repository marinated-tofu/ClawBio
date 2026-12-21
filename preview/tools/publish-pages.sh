#!/bin/sh
# Puts the site itself (home, docs, skills) on the live GitHub Pages site, next to the published docs.
# The preview's own frame, with its design pages and Figma pictures, is for the team and never goes live.
# It adds preview/ and leaves every other published file as it is.
# usage: sh preview/tools/publish-pages.sh [--dry-run]   (commit your changes first)
# Set FRONT=1 to also make the first page of the site (index.html) open the preview.
set -eu
cd "$(git rev-parse --show-toplevel)"
git fetch origin gh-pages
base=$(git rev-parse FETCH_HEAD)
GIT_INDEX_FILE=$(mktemp -u); export GIT_INDEX_FILE
trap 'rm -f "$GIT_INDEX_FILE"' EXIT
git read-tree "$base"
git rm -rq --cached --ignore-unmatch preview
git read-tree --prefix=preview/ HEAD:preview
git rm -rq --cached preview/tools preview/README.md preview/figma preview/index.html preview/preview.css preview/preview.js preview/views.js
git update-index --add --cacheinfo "100644,$(git rev-parse HEAD:preview/tools/pages-preview-index.html),preview/index.html"
[ "${FRONT:-}" != 1 ] || git update-index --add --cacheinfo "100644,$(git rev-parse HEAD:preview/tools/pages-index.html),index.html"
tree=$(git write-tree)
[ "$tree" != "$(git rev-parse "$base^{tree}")" ] || { echo "Nothing new to put on the site."; exit 0; }
commit=$(git commit-tree "$tree" -p "$base" -m "Site at $(git rev-parse --short HEAD)" -m "$(git log -1 --format="%(trailers:only)")")
git diff --stat "$base" "$commit" | tail -1
echo "outside preview/:"; git diff --name-status "$base" "$commit" -- . ':!preview'
echo "commit $commit"
[ "${1:-}" = --dry-run ] || git push origin "$commit:refs/heads/gh-pages"
