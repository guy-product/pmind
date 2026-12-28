# Tools

For whoever publishes pmind; not part of a brain (`deploy.sh` removes this folder).

| Script | Does |
| --- | --- |
| `publish.sh [plugin repo]` | Publishes pmind and then the plugin in one run: copies new local commits onto the public history (never the local history), leak scans each commit (its message, new file names and added lines), pushes, rebuilds the plugin repo with `plugin_copy.sh` and pushes it. The scan fails on any drive or home path whose first folder is not a made-up root in `example-paths.txt` (or that is not one of its exact made-up paths), on an email that is not made up, a commit author's too, and on the private terms in the files `git config pmind.leakTerms` or `PMIND_LEAK_TERMS` (files joined by `;`) name, kept outside the repo. A terms file takes the line formats of `brain/company/leak-terms.txt` (plain, `case:`, `name:`, `re:`), with words matched as written: one space between two words, a domain only as itself. It stops unless both repos are on `main` and the plugin repo holds nothing the build did not make |
| `cut_version.sh` | Run before `publish.sh`, which stops without it when the brain changed. New entries go under a "## Unreleased" heading above the newest version. The cut raises `brain/core/VERSION` by one, turns that heading in the CHANGELOG into that version with today's date, and commits both. `upgrade.py` shows an owner the entries newer than their version |
| `publish.sh --scan [--all]` | The scan alone, nothing pushed: what HEAD's commits add over public main, or with `--all` every tracked file and its name |
| `example-paths.txt` | Made-up first folders a drive path in the repo may start with (`D:\x`, `/c/repos`); never a real folder |
| `test_publish.py` | Tests both scripts in throwaway local repos |
| `plugin_copy.sh <plugin repo>` | Builds the pmind plugin repo (Cowork and the desktop app) from `brain/` as committed: the copy, the plugin files in `brain/core/installer/plugin/`, one marketplace file at the root |
