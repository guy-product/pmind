#!/usr/bin/env python3
"""Tests publish.sh and plugin_copy.sh in throwaway repos with local bare remotes; nothing leaves the temp folder.

  python3 tools/test_publish.py [-v] [PublishTest.test_x]

A path in a test is written with ^ for the separator after its drive (D:^real, /d^real), so that this file
passes the scan it tests.
"""
import json
import os
import pathlib
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
TERM = "acmesecret"


def git_bash():
    """Git's own bash on Windows, where a bare "bash" can be WSL's."""
    git = shutil.which("git")
    if os.name == "nt" and git:
        for up in pathlib.Path(git).resolve().parents:
            if (up / "bin" / "bash.exe").is_file():
                return str(up / "bin" / "bash.exe")
    return shutil.which("bash")


BASH = git_bash()


def remove(path):
    """Git's object files are read-only, and Windows deletes none of those."""
    def writable(func, f, _exc):
        os.chmod(f, stat.S_IWRITE)
        func(f)
    shutil.rmtree(path, onerror=writable)


def p(text, win="\\"):
    """D:^x becomes D:\\x and /d^x becomes /d/x."""
    out = ""
    for i, ch in enumerate(text):
        out += (win if out[-1:] == ":" else "/") if ch == "^" else ch
    return out


@unittest.skipUnless(BASH, "bash not found")
class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="pmind-publish-"))
        self.addCleanup(remove, self.tmp)
        (self.tmp / "home").mkdir()
        (self.tmp / "terms.txt").write_bytes(TERM.encode() + b"\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.tmp / "home"), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=str(self.tmp / "gitconfig"),
                        PMIND_LEAK_TERMS=(self.tmp / "terms.txt").as_posix())
        (self.tmp / "gitconfig").write_text(
            "[user]\n\tname = t\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n[core]\n\tautocrlf = false\n",
            encoding="utf-8")
        self.pm, self.plug = self.tmp / "pmind", self.tmp / "pmind-plugin"
        for rel in ("tools", "brain/.claude-plugin", "brain/core/installer/plugin"):
            shutil.copytree(ROOT / rel, self.pm / rel, ignore=shutil.ignore_patterns("__pycache__", "test_*"))
        shutil.copy(ROOT / "LICENSE", self.pm / "LICENSE")
        self.put("brain/AGENTS.md", "# Brain\n")
        self.plug.mkdir()
        (self.plug / "README.md").write_text("empty\n", encoding="utf-8")
        for repo in (self.pm, self.plug):
            self.git(self.tmp, "init", "-q", "--bare", repo.name + ".git")
            self.git(repo, "init", "-q")
            self.git(repo, "add", "-A")
            self.git(repo, "commit", "-qm", "first")
            self.git(repo, "remote", "add", "origin", f"../{repo.name}.git")
            self.git(repo, "push", "-q", "origin", "main")

    def git(self, repo, *args, ok=True):
        r = subprocess.run(["git", "-C", str(repo), *args], env=self.env, capture_output=True, text=True, encoding="utf-8")
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip() if ok else r

    def put(self, rel, text):
        f = self.pm / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))

    def commit(self, rel, text, msg="change"):
        self.put(rel, text)
        self.git(self.pm, "add", "-A")
        self.git(self.pm, "commit", "-qm", msg)

    def sh(self, *args, cwd=None, script="publish.sh"):
        r = subprocess.run([BASH, f"{self.pm.as_posix()}/tools/{script}", *args], cwd=str(cwd or self.pm),
                           env=self.env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout + r.stderr

    def public(self, repo="pmind"):
        return self.git(self.tmp / f"{repo}.git", "log", "-p", "--format=%H %s%n%b", "main")

    def test_every_format_of_a_terms_file(self):
        (self.tmp / "terms.txt").write_text(
            "# a comment\nplainfirm # a note\ncase:Zebrafirm\nname:Quagga\nre:\\bkudu-\\d+\n", encoding="utf-8")
        lines = ["see Plainfirm", "see Zebrafirm", "see Quagga", "see kudu-12", "see zebrafirm", "see quagga", "see kudu"]
        self.assertEqual(self.scanned(lines), [lines[4:], lines[4:]])

    def test_an_email_that_is_not_made_up(self):
        real = "robin@" + "corp.io"
        self.commit("brain/docs/fine.md", "a@example.com, git@github.com:x/y, @TODAY@-brief.md\n")
        self.assertEqual(self.sh("--scan")[0], 0)
        self.commit("brain/docs/real.md", f"see {real}\n")
        for mode in ((), ("--all",)):
            rc, out = self.sh("--scan", *mode)
            self.assertEqual(rc, 1, out)
            self.assertIn(real, out)
            self.assertNotIn("a@example.com", out)

    def test_a_commit_by_a_real_email_is_not_published(self):
        self.git(self.pm, "config", "user.email", "robin@" + "corp.io")
        self.commit("brain/docs/zq-by-robin.md", "fine\n")
        rc, out = self.sh()
        self.assertEqual(rc, 1, out)
        self.assertIn("author email", out)
        self.assertNotIn("zq-by-robin", self.public())

    # The paths the scan stops, and the ones it lets through

    def scanned(self, lines):
        """Commit the lines, scan both ways: the lines each scan let through."""
        out = []
        for i, line in enumerate(lines):
            self.put(f"brain/docs/n{i}.md", line + "\n")
        self.git(self.pm, "add", "-A")
        self.git(self.pm, "commit", "-qm", "lines")
        for mode in ((), ("--all",)):
            _rc, text = self.sh("--scan", *mode)
            hits = [h for h in text.split("publish: scan")[0].splitlines()]
            out.append([ln for ln in lines if not any(h.endswith(ln) for h in hits)])
        return out

    def test_every_drive_letter(self):
        lines = [p(x) for x in ("see /d^real1/x", "see /f^real2/x", "see /h^real3/notes", "see /k^real4/x",
                                "see /z^real5/x", "see F:^real6", "see /H^real7/x")]
        self.assertEqual(self.scanned(lines), [[], []])

    def test_path_opens_a_line_or_follows_punctuation(self):
        lines = [p(x) for x in (
            "D:^real01/x", "/e^real02/x", "/Users^real03/x", "PATH=C:^windows;D:^real04", "[D:^real05/x]", "|D:^real06/x|",
            "**D:^real07/x**", "path:D:^real08/x", "path:/c^real09/x", "$PATH:/d^real10/bin", "a,D:^real11", "{D:^real12/x}",
            "file:///d^real13/x", "-D:^real14/x", "\\\\?\\D:^real15/x")]
        lines += [p("file:///D:^real16/x", "/"), p("C:^^real17/x", "/")]
        self.assertEqual(self.scanned(lines), [[], []])

    def test_folder_that_starts_with_a_non_ascii_letter(self):
        lines = [p(x) for x in ("see C:^Users\\\u00c9lodie\\x", "see D:^\u05d7\u05d1\u05e8\u05d4\\x", "see /Users^\u00c9lodie/x",
                                "see C:^Users\\\u05de\u05e9\u05d4\\x")]
        self.assertEqual(self.scanned(lines), [[], []])

    def test_broken_utf8_does_not_hide_a_path(self):
        self.commit("brain/docs/latin.md", b"caf\xe9 " + p("D:^real/x").encode() + b"\n")
        self.assertEqual(self.sh("--scan")[0], 1)

    def test_what_passes(self):
        self.commit("brain/docs/ok.md", "\n".join([
            "D:\\x\\y", "**D:\\x\\y**", "D:/x/y", "D:\\<folder>\\z", "/c/repos/z", "/x/notes.md", "'/b/a.md'", "C:\\Users\\you\\x", "/home/me/x",
            "https://h/a.png", "https://x/#A", "./d/file", "~/n/bin", "${root}/d/file", "repos/o/r/issues", "[\\d:/.-]\\d",
            "(?-i:\\\\bTODO\\\\b)", "file:///D:/x/a.html", "s/a/b/", "C:/Users/{user}/x"]) + "\n")
        for mode in ((), ("--all",)):
            rc, out = self.sh("--scan", *mode)
            self.assertEqual(rc, 0, out)

    # What the scan reads

    def test_an_exact_made_up_path_passes_only_as_a_whole(self):
        ok = [f"home, root = Path({q}{x}{q})" for q in ("'", '"') for x in ("D:/My Brain", "d:/my brain", "D:/My Brain/x", "C:/Users/Jane Doe")]
        self.assertEqual(self.scanned(ok), [ok, ok])

    def test_a_path_that_only_starts_like_an_exact_one_is_a_hit(self):
        lines = [p(x, "/") for x in ("D:^My Drive/x.md", "D:^My Brains/x", "D:^My/x.md", "C:^Users/Janet/x", "D:^homestead/x", "D:^run.d/x")]
        self.assertEqual(self.scanned(lines), [[], []])

    def test_terms_file_with_a_bom_or_crlf(self):
        self.commit("brain/docs/t.md", f"x {TERM} y\n")
        for raw in (b"\xef\xbb\xbf" + TERM.encode() + b"\r\nother\r\n", TERM.encode() + b"\r\n"):
            (self.tmp / "terms.txt").write_bytes(raw)
            self.assertEqual(self.sh("--scan")[0], 1, raw)

    def test_line_that_starts_with_plus_signs(self):
        self.commit("brain/docs/pp.md", f"++ {TERM}\n")
        self.assertEqual(self.sh("--scan")[0], 1)

    def test_file_name(self):
        self.commit(f"brain/docs/{TERM}-plan.md", "ok\n")
        self.assertEqual(self.sh("--scan")[0], 1)
        self.assertEqual(self.sh("--scan", "--all")[0], 1)

    def blocked(self):
        before = self.public()
        self.assertEqual(self.sh("--scan")[0], 1)
        rc, out = self.sh()
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.public(), before)

    def test_leak_added_then_removed_is_not_published(self):
        self.commit("brain/docs/a.md", f"see {TERM}\n")
        self.commit("brain/docs/a.md", "nothing\n")
        self.blocked()

    def test_leak_in_a_commit_message_is_not_published(self):
        self.commit("brain/docs/a.md", "fine\n", f"Notes\n\nfor {TERM}")
        self.blocked()

    def test_leak_in_a_merged_side_branch_is_not_published(self):
        self.git(self.pm, "checkout", "-qb", "side")
        self.commit("brain/docs/a.md", f"see {TERM}\n")
        self.commit("brain/docs/a.md", "nothing\n")
        self.git(self.pm, "checkout", "-q", "main")
        self.commit("brain/docs/b.md", "b\n")
        self.git(self.pm, "merge", "-q", "--no-ff", "-m", "merge", "side")
        self.blocked()

    # The publish itself

    def test_a_merged_side_branch_goes_out_as_its_merge(self):
        # Commits of parallel branches in date order would each undo the other branch's files in public.
        for branch in ("one", "two"):
            self.git(self.pm, "checkout", "-qb", branch, "main")
            for n in ("a", "b"):
                self.commit(f"brain/{branch}-{n}.md", f"{branch} {n}\n", f"{branch} {n}")
        self.git(self.pm, "checkout", "-q", "main")
        for branch in ("one", "two"):
            self.git(self.pm, "merge", "-q", "--no-ff", "-m", f"merge {branch}", branch)
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        bare = self.tmp / "pmind.git"
        self.assertEqual(self.git(bare, "log", "--format=%s", "main").splitlines(), ["merge two", "merge one", "first"])
        self.assertEqual(self.git(bare, "log", "--diff-filter=D", "--name-only", "--format=", "main"), "")
        self.assertEqual(self.git(bare, "rev-parse", "main^{tree}"), self.git(self.pm, "rev-parse", "main^{tree}"))

    def test_an_uncut_changelog_stops_the_publish_and_a_cut_one_goes_out(self):
        self.put("brain/core/VERSION", "0.1.9\n")
        self.commit("brain/docs/CHANGELOG.md", "# Changelog\n\n## Unreleased\n\n- New \\& old\n\n## 0.1.9 (2026-01-01)\n")
        before = self.public()
        rc, out = self.sh()
        self.assertEqual((rc, self.public()), (1, before), out)
        self.assertIn("cut a version first", out)
        rc, out = self.sh(script="cut_version.sh")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.pm / "brain/core/VERSION").read_text("utf-8"), "0.1.10\n")
        self.assertRegex((self.pm / "brain/docs/CHANGELOG.md").read_text("utf-8"),
                         r"^# Changelog\n\n## 0\.1\.10 \(\d{4}-\d\d-\d\d\)\n\n- New \\& old\n\n## 0\.1\.9 \(2026-01-01\)\n$")
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        self.assertIn("Version 0.1.10", self.public())
        self.assertIn("nothing to cut", self.sh(script="cut_version.sh")[1])
        self.commit("brain/notes.md", "new\n")  # a change with no entry: the version would stay the public one
        rc, out = self.sh()
        self.assertEqual(rc, 1, out)
        self.assertIn("still the public one", out)

    def test_clean_publish_names_the_public_commit(self):
        self.commit("brain/docs/a.md", "one\n", "add a")
        self.commit("brain/docs/a.md", "two\n", "change a")
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        self.assertIn("2 commit(s)", out)
        self.assertEqual(self.git(self.tmp / "pmind-plugin.git", "show", "main:pmind/docs/a.md"), "two")
        built = self.git(self.tmp / "pmind-plugin.git", "log", "-1", "--format=%s", "main").split()[-1]
        self.assertEqual(self.git(self.tmp / "pmind.git", "rev-parse", built), self.git(self.tmp / "pmind.git", "rev-parse", "main"))
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        self.assertIn("the plugin is already up to date", out)

    def test_other_branch_is_refused(self):
        self.git(self.pm, "checkout", "-qb", "wip")
        self.commit("brain/docs/wip.md", f"see {TERM}\n")
        rc, out = self.sh()
        self.assertEqual(rc, 1, out)
        self.assertNotIn(TERM, self.public("pmind-plugin"))

    def test_stray_file_in_the_plugin_repo_stops_the_run(self):
        self.commit("brain/docs/a.md", "one\n")
        before = self.public()
        for rel in ("scratch.txt", "pmind/scratch.txt"):
            f = self.plug / rel
            f.parent.mkdir(exist_ok=True)
            f.write_text("private\n", encoding="utf-8")
            rc, out = self.sh()
            self.assertEqual(rc, 1, out)
            self.assertIn(rel, out)
            self.assertEqual(self.public(), before)
            self.assertNotIn("private", self.public("pmind-plugin"))
            f.unlink()
        self.assertEqual(self.sh()[0], 0)

    def test_plugin_copy_runs_again_before_a_commit(self):
        for _ in range(2):
            self.commit("brain/docs/a.md", f"{_}\n")
            rc, out = self.sh("../pmind-plugin", script="plugin_copy.sh")
            self.assertEqual(rc, 0, out)

    def test_plugin_push_that_failed_goes_out_on_the_next_run(self):
        self.commit("brain/docs/a.md", "one\n")
        self.git(self.plug, "remote", "set-url", "--push", "origin", "../missing.git")
        self.assertNotEqual(self.sh()[0], 0)
        self.git(self.plug, "remote", "set-url", "--push", "origin", "../pmind-plugin.git")
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.git(self.plug, "rev-parse", "HEAD"), self.git(self.tmp / "pmind-plugin.git", "rev-parse", "main"))

    def test_relative_plugin_folder_is_read_from_the_callers_folder(self):
        self.commit("brain/docs/a.md", "one\n")
        rc, out = self.sh("pmind-plugin", cwd=self.tmp)
        self.assertEqual(rc, 0, out)
        self.assertIn("pushed", out)

    def test_missing_plugin_folder_stops_before_pmind_is_pushed(self):
        self.commit("brain/docs/a.md", "one\n")
        before = self.public()
        self.assertEqual(self.sh("nowhere")[0], 1)
        self.assertEqual(self.public(), before)

    def test_plugin_repo_keeps_the_license_at_its_root(self):
        rc, out = self.sh()
        self.assertEqual(rc, 0, out)
        for rel in ("LICENSE", "pmind/LICENSE"):
            self.assertEqual((self.plug / rel).read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertIn("LICENSE", self.git(self.plug, "ls-files").split("\n"))

    def test_plugin_has_no_fixed_version(self):
        """Without one, Claude Code uses the commit, so every publish reaches installed copies."""
        built = json.loads((ROOT / "brain/core/installer/plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertNotIn("version", built)

    def test_plugin_holds_the_mods_marketplace(self):
        rc, out = self.sh("../pmind-plugin", script="plugin_copy.sh")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.plug / "pmind/.claude-plugin/marketplace.json").read_bytes(),
                         (self.pm / "brain/.claude-plugin/marketplace.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
