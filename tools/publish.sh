#!/usr/bin/env bash
# Publish pmind, then the pmind plugin, in one run. For whoever publishes pmind: it is not part of a brain.
# Run tools/cut_version.sh first: a CHANGELOG that still says "## Unreleased" stops the publish.
# 1. Each local commit not yet public is copied onto origin/main with the same files and message.
#    The local history itself never goes out. A merged side branch goes out as its merge commit; the scan
#    still reads each of its commits.
# 2. Leak scan on what goes out (scan below), commit by commit, since each commit is published: its
#    message, the names of its new files and its added lines. Hits: drive and home paths, emails that are
#    not made up (its author's too), and as whole words the private terms in every file named by git config pmind.leakTerms in this clone (git config --add
#    pmind.leakTerms <file>) or by PMIND_LEAK_TERMS (files joined by ;). Keep
#    those files outside the repo: the terms are the private ones and must never be committed.
# 3. Push, and move the local "public" branch to it.
# 4. Rebuild the plugin repo with plugin_copy.sh, commit it, push it.
#   bash tools/publish.sh [plugin repo folder]    (default: pmind-plugin next to pmind)
#   bash tools/publish.sh --scan [--all]          scan only, push nothing: what HEAD's commits add
#                                                 over public main (as last fetched), or with --all
#                                                 every tracked file at HEAD and its name; every hit
#                                                 printed, exit 1 on any
set -euo pipefail
bs='\'; src="${BASH_SOURCE[0]//"$bs"//}"; here="${src%/*}"; [ "$here" = "$src" ] && here=.
root="$(git -C "$here" rev-parse --show-toplevel)"
mode=publish; all=
[ "${1:-}" = "--scan" ] && { mode=scan; shift; [ "${1:-}" = "--all" ] && { all=1; shift; }; }
fail() { echo "publish: $*" >&2; exit 1; }
plugin="$root/../pmind-plugin"
[ -z "${1:-}" ] || plugin="$(cd "$1" 2>/dev/null && pwd)" || fail "no plugin repo folder $1"
cd "$root"
git cat-file -e HEAD:brain/AGENTS.md 2>/dev/null || fail "run it from pmind, which keeps the brain in brain/"

# Drive paths, Windows (D:\x, D:/x) and Git Bash (/d/x), pass only when their first folder is a
# made-up example root listed in tools/example-paths.txt or a <placeholder>; under Users (or /Users, /home) the
# second folder must be a stand-in name too. Anything else, like a real folder of the publisher's,
# is a hit. A new example root goes in that file, never a real one. A one-letter root there also
# passes with no drive (/x/notes.md), except c to h, which are read as drives.
SEP='[\\/]+'
SEG='[^]\\/[:space:]"'"'"'`|*?:;,(){}[]+'
DRIVE='([A-Za-z]:|/[A-Za-z])'
roots_re() {
  local list one
  list="$(grep -v -E '^[[:space:]]*(#|$)|/' "$root/tools/example-paths.txt" | tr -d '\r')"
  one="$(grep -x '[abi-z]' <<<"$list" | tr -d '\n' || true)"
  printf '%s' "^($DRIVE$SEP(<[^\\/]*|$(sed -E 's/[][\.^$*+?(){}|]/\\&/g' <<<"$list" | paste -sd'|' -))${one:+|/[$one]})($SEP|\$)"
}
exact_out() {   # stdin without the exact made-up paths of example-paths.txt (its lines with a /), each only as a whole
  local p e=()
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    p="$(sed -E 's/[][\.^$*+?(){}|]/\\&/g' <<<"$p")"
    e+=(-e "s%(^|[^A-Za-z0-9])$p([^A-Za-z0-9 ._-]|\$)%\1<x>\2%Ig")
  done < <(grep -v -E '^[[:space:]]*(#|$)' "$root/tools/example-paths.txt" | tr -d '\r' | grep / || true)
  if [ ${#e[@]} -gt 0 ]; then sed -E "${e[@]}" "${e[@]}"; else cat; fi   # twice: two paths may share the character between them
}
STANDIN="^$DRIVE?$SEP([Uu]sers|home)($SEP(you|me|user|username|name|runner|<[^>]*>|\.\.\.)($SEP|\$)|\$)"
# Emails that may go out: a made-up domain, GitHub's noreply, git over ssh, the Claude commit trailer; a file name with an @ is none.
OK_MAIL='@([a-z0-9-]+\.)*(example(\.(com|org|net))?|test|invalid|users\.noreply\.github\.com)$|^git@github\.com$|^noreply@anthropic\.com$|\.(md|txt|json|jsonl|ps1|tsx|html)$'
added() {   # added <from> <to>: all that the commits after <from> up to <to> would publish
  local prev="$1" c list
  list="$(git log --reverse --format=%H "$1..$2")" || return 1
  for c in $list; do
    git log -1 --format=%B "$c" || return 1
    git diff-tree -r -z --no-renames --diff-filter=A --name-only "$prev" "$c" | tr '\0' '\n' || return 1
    # Only lines inside a hunk, without their +, so a path or a ++ that opens a line is still seen.
    git diff-tree -p -U0 --no-renames --no-color --no-ext-diff --no-textconv "$prev" "$c" -- . ':!tools/example-paths.txt' |
      awk '/^diff --git /{h=0} /^@@/{h=1; next} h && /^\+/{print substr($0, 2)}' || return 1
    prev="$c"
  done
}
scan() {   # scan <text>: print the hits, return 1 on any
  local text="$1" bad=0 f hits files paths
  files="$(git config --get-all pmind.leakTerms || true)"
  [ -n "${PMIND_LEAK_TERMS:-}" ] && files="$(printf '%s\n%s' "$files" "$(tr ';' '\n' <<<"$PMIND_LEAK_TERMS")")"
  if [ -n "$(tr -d '[:space:]' <<<"$files")" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      [ -s "$f" ] || fail "a leak terms file, $f, is missing or empty"
      # The formats of brain/company/leak-terms.txt: a plain term in any case, case: and name: as written, re: a pattern.
      terms="$(sed $'1s/^\xef\xbb\xbf//; s/\r$//' "$f" | grep -v -E '^\s*(#|$)' || true)"
      plain="$(grep -v -E '^(case|name|re):' <<<"$terms" | sed -E 's/[[:space:]]+#.*$//' || true)"
      exact="$(sed -n -E 's/^(case|name):[[:space:]]*//p' <<<"$terms" | sed -E 's/[[:space:]]+#.*$//')"
      regex="$(sed -n -E 's/^re:[[:space:]]*//p' <<<"$terms")"
      while IFS= read -r r; do
        [ -n "$r" ] || continue
        rc=0; grep -a -P -e "$r" <<<"" >/dev/null 2>&1 || rc=$?
        [ "$rc" -lt 2 ] || fail "a re: line in $f is no pattern grep -P can read"
      done <<<"$regex"
      hits="$( { [ -z "$plain" ] || grep -a -i -w -F -f <(printf '%s\n' "$plain") <<<"$text"
                 [ -z "$exact" ] || grep -a -w -F -f <(printf '%s\n' "$exact") <<<"$text"
                 while IFS= read -r r; do [ -z "$r" ] || grep -a -P -e "$r" <<<"$text"; done <<<"$regex"; } || true)"
      [ -z "$hits" ] || { printf 'leak term (%s):\n%s\n' "$f" "$hits" >&2; bad=1; }
    done <<<"$files"
  else
    echo "publish: no pmind.leakTerms or PMIND_LEAK_TERMS set, so only paths are checked" >&2
  fi
  hits="$(grep -a -o -E '[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}' <<<"$text" | grep -v -i -E "$OK_MAIL" | sort -u || true)"
  [ -z "$hits" ] || { printf 'emails that are not made up:\n%s\n' "$hits" >&2; bad=1; }
  # Any punctuation may sit before a path, bar what makes it part of something else: a regex (\d:/,
  # (?i:), a URL's host, a relative path (./d/x, ~/d/x, ${root}/d/x), or for the second grep the
  # drive of a D:/x path, which the first one has read.
  local -x LC_ALL=C   # bytes, so no letter or broken character hides a path
  text="$(exact_out <<<"$text")"
  paths="$( { grep -a -o -E "(^|[^A-Za-z0-9\\]|[?.]\\\\)[A-Za-z]:$SEP$SEG($SEP$SEG)?" < <(sed -E 's%\(\?[a-z-]*:%(%g' <<<"$text") | sed -E 's/^[^A-Za-z]+//'
              sed -E "s%(^|[^A-Za-z0-9])[A-Za-z]:$SEP%\1:%g; s%[A-Za-z]+://([^/])%url\1%g" <<<"$text" |
                grep -a -o -E "(^|[^A-Za-z0-9.~)}/])/+([A-Za-z]/|Users/|home/)$SEG($SEP$SEG)?" | sed -E 's%^[^/]*/+%/%'
            } | sed -E 's/([A-Za-z0-9_-])[.]+$/\1/' | grep -v -i -E "$(roots_re)" | grep -v -E "$STANDIN" | sort -u || true)"
  if [ -n "$paths" ]; then
    printf 'paths that are not example paths (tools/example-paths.txt):\n%s\n' "$paths" >&2
    while IFS= read -r f; do grep -n -F -- "$f" <<<"$text" | head -3 | cut -c1-200 >&2; done <<<"$paths"
    bad=1
  fi
  return $bad
}

if [ "$mode" = scan ]; then
  if [ -n "$all" ]; then
    text="$(git ls-tree -r -z --name-only HEAD | tr '\0' '\n'
      git grep -I -h -e '' HEAD -- . ':!tools/example-paths.txt' || true)"
  else
    tree="$(git rev-parse "origin/main^{tree}")"
    base="$(git log --first-parent --format='%H %T' HEAD | awk -v t="$tree" '$2==t{print $1; exit}')"
    [ -n "$base" ] || base="$(git merge-base origin/main HEAD)"
    text="$(added "$base" HEAD)" || fail "could not read the commits to scan"
  fi
  scan "$text" && { echo "publish: scan clean"; exit 0; } || { echo "publish: scan found hits (above)" >&2; exit 1; }
fi
[ -z "$(git status --porcelain --untracked-files=no)" ] || fail "commit your changes first"
[ "$(git rev-parse HEAD)" = "$(git rev-parse main)" ] || fail "check out main first: the plugin is built from HEAD, and only main is scanned"
! git show HEAD:brain/docs/CHANGELOG.md 2>/dev/null | grep '^## Unreleased' >/dev/null || fail "cut a version first: bash tools/cut_version.sh"
bash "$root/tools/plugin_copy.sh" --check "$plugin"
[ "$(git -C "$plugin" symbolic-ref -q --short HEAD)" = main ] || fail "check out main in $plugin first"
git fetch -q origin
public="$(git rev-parse origin/main)"
tree="$(git rev-parse "origin/main^{tree}")"
base="$(git log --first-parent --format='%H %T' main | awk -v t="$tree" '$2==t{print $1; exit}')"
[ -n "$base" ] || fail "no local commit has the files public main has; line them up by hand once"
commits="$(git log --first-parent --reverse --format=%H "$base..main")"
if [ -n "$commits" ]; then
  text="$(added "$base" main)" || fail "could not read the commits to scan; nothing pushed"
  scan "$text" || fail "the hits above are in what would go out; nothing pushed"
  # A publish that changes the brain raises its version, or upgrade.py shows an owner no changelog for it.
  if git cat-file -e main:brain/core/VERSION 2>/dev/null && ! git diff --quiet "$base" main -- brain; then
    [ "$(git show "$base:brain/core/VERSION" 2>/dev/null)" != "$(git show main:brain/core/VERSION)" ] ||
      fail "brain/core/VERSION is still the public one: put what changed under \"## Unreleased\" in brain/docs/CHANGELOG.md, then bash tools/cut_version.sh; nothing pushed"
  fi
  who="$(git log --first-parent --format=%ae "$base..main" | sort -u | grep -v -i -E "$OK_MAIL" || true)"
  [ -z "$who" ] || fail "a commit's author email would go out: $who; nothing pushed"
  prev="$public"
  for c in $commits; do
    prev="$(git log -1 --format=%B "$c" | GIT_AUTHOR_NAME="$(git log -1 --format=%an "$c")" \
      GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae "$c")" GIT_AUTHOR_DATE="$(git log -1 --format=%aI "$c")" \
      GIT_COMMITTER_NAME="$(git log -1 --format=%an "$c")" GIT_COMMITTER_EMAIL="$(git log -1 --format=%ae "$c")" \
      git commit-tree "$c^{tree}" -p "$prev")"
  done
  [ -z "$(git diff "$prev" main)" ] || fail "the copied commits do not match main's files; nothing pushed"
  git push -q origin "$prev:refs/heads/main"
  git branch -f public "$prev"
  echo "publish: pmind $(git rev-parse --short "$public")..$(git rev-parse --short "$prev"), $(wc -w <<<"$commits") commit(s)"
  public="$prev"
else
  echo "publish: pmind is already public"
fi
bash "$root/tools/plugin_copy.sh" "$plugin"
git -C "$plugin" diff --cached --quiet ||
  git -C "$plugin" commit -q -m "pmind plugin, built from pmind $(git rev-parse --short "$public")"
# Compared with the remote, not with the build: a commit whose push failed last time still goes out.
git -C "$plugin" fetch -q origin
if [ "$(git -C "$plugin" rev-parse HEAD)" = "$(git -C "$plugin" rev-parse -q --verify origin/main || true)" ]; then
  echo "publish: the plugin is already up to date"
else
  git -C "$plugin" push -q origin main
  echo "publish: plugin $(git -C "$plugin" rev-parse --short HEAD) pushed"
fi
