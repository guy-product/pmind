#!/usr/bin/env bash
# Cut a version before a publish: the last number of brain/core/VERSION goes up by one, "## Unreleased" in
# brain/docs/CHANGELOG.md becomes that version with today's date, and the two files are committed.
# upgrade.py shows an owner the entries newer than their version, so every publish needs one.
#   bash tools/cut_version.sh
set -euo pipefail
bs='\'; src="${BASH_SOURCE[0]//"$bs"//}"; here="${src%/*}"; [ "$here" = "$src" ] && here=.
cd "$(git -C "$here" rev-parse --show-toplevel)"
v=brain/core/VERSION log=brain/docs/CHANGELOG.md
grep -q '^## Unreleased' "$log" || { echo "cut_version: no \"## Unreleased\" in $log, nothing to cut"; exit 0; }
[ -z "$(git status --porcelain -- "$v" "$log")" ] || { echo "cut_version: commit $v and $log first" >&2; exit 1; }
old="$(tr -d '[:space:]' < "$v")"
[[ "$old" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "cut_version: $v holds no x.y.z version" >&2; exit 1; }
new="${old%.*}.$(( ${old##*.} + 1 ))"
printf '%s\n' "$new" > "$v"
text="$(cat "$log"; printf x)"; text="${text%x}"
nl=$'\n'  # the heading, not a line that names it
printf '%s' "${text/"$nl## Unreleased"/"$nl## $new ($(date +%F))"}" > "$log"
git commit -q -m "Version $new" -- "$v" "$log"
echo "cut_version: $old -> $new"
