#!/bin/sh
# Refreshes home/people.json, the numbers behind the herd and the race on the home page. Needs the GitHub CLI, signed in.
# usage: tools/people.sh [owner/repo]
cd "$(dirname "$0")/.." || exit 1
R=${1:-ClawBio/ClawBio}
AS_OF=$(gh api "repos/$R/commits/HEAD" --jq '.commit.committer.date[:10]') &&
gh api "repos/$R/contributors?per_page=100" --jq '{asOf: "'"$AS_OF"'", people: [.[]|select(.type=="User" and (.login|IN("claude","cursoragent")|not))|[.login,.contributions]]}' > home/people.new && mv home/people.new home/people.json
