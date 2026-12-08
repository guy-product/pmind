"""Tests for scripts/check_cites.py. Run: python3 -m unittest discover -s scripts/tests"""

from __future__ import annotations

import contextlib, io, json, shutil, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import check_cites as K  # noqa: E402

SYNC = "git fetch -q origin && git merge --ff-only '@{u}'"
PULL = "git " + "pull"


class CheckCitesTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.put("rules/writing.md", "---\nloads_on: drafts/**, index\n---\n# Writing\n\n"
                 "## Stale text, the rule\n\n## Before a share: meta scan\n")
        self.put("rules/data.md", "---\nloads_on:\n  - knowledge/**/*.md\n---\n# Data\n\n## How strong the evidence is\n")
        self.put("drafts/a.md", "x\n")
        self.put("knowledge/metrics/m.md", "x\n")
        self.put("company/COMPANY.md", "# Company\n\n## Work tools\n")
        self.put("skills/demo/SKILL.md", "# Demo\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def put(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(text, encoding="utf-8")

    def run_main(self, *extra):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = K.main([str(self.root), *[str(e) for e in extra]])
        return code, buf.getvalue()

    def test_clean_tree_passes(self):
        self.put("skills/demo/SKILL.md",
                 "# Demo\n\n- Read `rules/writing.md` § Stale text, then act\n"
                 "- See [data](../../rules/data.md) § How strong the evidence is.\n"
                 "- Tools: COMPANY.md § Work tools\n"
                 "- Scan per `rules/writing.md` § meta scan on the files\n"
                 "- Output goes to `drafts/<slug>.md` and `notes/YYYY-MM-DD.md`\n"
                 "- Sync: " + SYNC + "\n"
                 "- Never `" + PULL + "` here\n")
        code, text = self.run_main()
        self.assertEqual(code, 0, text)
        self.assertIn("0 failures", text)

    def test_missing_section(self):
        self.put("skills/demo/SKILL.md", "Use rules/writing.md § Tone of voice\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("skills/demo/SKILL.md:1: section: rules/writing.md § Tone of voice", text)

    def test_section_in_an_imported_file(self):
        # CLAUDE.md is "@AGENTS.md": a cite of CLAUDE.md § X passes when AGENTS.md holds X
        self.put("AGENTS.md", "# Manual\n\n## Output style\n")
        self.put("CLAUDE.md", "# Claude Code entry\n\n@AGENTS.md\n")
        self.put("skills/demo/SKILL.md", "- Per CLAUDE.md § Output style\n- Per CLAUDE.md § Gone\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertNotIn("Output style", text)
        self.assertIn("skills/demo/SKILL.md:2: section: CLAUDE.md § Gone", text)

    def test_heading_name_before_a_dash_or_parenthesis(self):
        self.assertTrue(K.section_ok(["Output style — always apply"], "Output style first.**"))
        self.assertTrue(K.section_ok(["Output style (always apply)"], "Output style before a pass"))
        self.assertTrue(K.section_ok(["Output style — always apply"], "Output style — always apply"))
        self.assertFalse(K.section_ok(["Output style — always apply"], "Input style"))

    def test_missing_cited_file(self):
        self.put("mods/m/README.md", "See `rules/gone.md` § Anything\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("mods/m/README.md:1: section: rules/gone.md (file missing)", text)

    def test_missing_paths_links_and_backticks(self):
        self.put("skills/demo/SKILL.md", "# Demo\n\nRun `scripts/nope.py` and read [x](./missing.md)\n"
                 "Fine: `skills/demo/SKILL.md`, [y](SKILL.md), https://example.com/a.md\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("skills/demo/SKILL.md:3: path: scripts/nope.py", text)
        self.assertIn("skills/demo/SKILL.md:3: path: ./missing.md", text)
        self.assertNotIn(":4:", text)

    def test_engine_only_paths_pass_in_an_installed_brain(self):
        # A brain scripts/install.py made: a manifest and no mods/. A cite into what the copy leaves
        # out (mods/, examples/) points at the engine clone; any other missing path still fails.
        self.put("installer/manifest.json", json.dumps({"exclude": ["mods/", "examples/", "CONTRIBUTING.md", "brain.config.json", "local/"],
                         "owner_owned": ["company/", "brain.config.json", "local/", "skills/stress/runs.md"]}))
        self.put("scripts/SCHEMA.md", "Reads `mods/shared/checks.ts` and [demo](../examples/README.md)\n"
                 "Also `mods/shared/README.md` § Use\nAnd `scripts/gone.py` and `local/folders.md`\n")
        code, text = self.run_main()
        self.assertEqual(code, 1, text)
        self.assertNotIn("mods/shared", text)
        self.assertNotIn("examples/README.md", text)
        self.assertIn("scripts/SCHEMA.md:3: path: scripts/gone.py", text)
        self.assertIn("scripts/SCHEMA.md:3: path: local/folders.md", text, "local/ is the brain's own")
        # In the engine (mods/ is there) the same missing paths fail.
        self.put("mods/other/README.md", "x\n")
        code, text = self.run_main()
        self.assertIn("scripts/SCHEMA.md:1: path: mods/shared/checks.ts", text)
        self.assertIn("scripts/SCHEMA.md:1: path: ../examples/README.md", text)

    def test_link_label_path_is_not_checked(self):
        # a rebased link keeps its old label word for word; only the target must resolve
        self.put("skills/demo/SKILL.md", "# Demo\n\nSee [`../old/place.md`](../../rules/data.md) § How strong the evidence is\n"
                 "Dead: [`rules/data.md`](../../nope/gone.md)\n"
                 "Also [`old/x.md` § Gone heading](../../rules/data.md#evidence-quality)\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertNotIn(":3:", text)
        self.assertIn("skills/demo/SKILL.md:4: path: ../../nope/gone.md", text)
        self.assertNotIn(":5:", text)

    def test_pull_fails_in_code_and_fences(self):
        self.put("scripts/sync.sh", "#!/bin/sh\n" + PULL + " --rebase\n")
        self.put("skills/demo/SKILL.md", "# Demo\n\n```\ncd brain && " + PULL + "\n```\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("scripts/sync.sh:2: pull:", text)
        self.assertIn("skills/demo/SKILL.md:4: pull:", text)

    def test_upstream_upgrade_pull_passes(self):
        self.put("scripts/notice.py", "msg = 'merge it with " + PULL + " --no-rebase upstream main'\n"
                 "sync = '" + PULL + " origin main'\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertNotIn("scripts/notice.py:1:", text)
        self.assertIn("scripts/notice.py:2: pull:", text)

    def test_loads_on_glob_with_no_match(self):
        self.put("rules/x.md", "---\nloads_on: [\"prototypes/**\", index]\n---\n# X\n")
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("rules/x.md:2: loads_on: prototypes/** matches no file", text)
        self.assertNotIn("index matches", text)

    def test_skipped_folders(self):
        for rel in ("skills/demo/node_modules/p/README.md", "skills/archive/old.md",
                    "scripts/tests/fixture.md", "mods/m/tests/fixtures/x.md", "mods/m/evals/case/prompt.md"):
            self.put(rel, "`rules/gone.md` § X and " + PULL + "\n")
        code, text = self.run_main()
        self.assertEqual(code, 0, text)

    def test_js_backticks_are_not_paths(self):
        self.put("mods/m/hooks/h.ts", "const s = `notes/x.md`;\n")
        self.assertEqual(self.run_main()[0], 0)

    def test_ignore_file(self):
        self.put("skills/demo/SKILL.md", "Run `scripts/nope.py`\n")
        ign = self.root / "ignore.txt"
        ign.write_text("skills/demo/*: path: scripts/* # made at run time\nunused: *\n", encoding="utf-8")
        code, text = self.run_main("--ignore", ign)
        self.assertEqual(code, 0, text)
        self.assertIn("1 ignored", text)
        self.assertIn("matched nothing: unused: *", text)

    def test_ignore_files_add_up(self):
        # selftest --brain passes the shared ignore file and the layer's own: both count.
        self.put("skills/demo/SKILL.md", "Run `scripts/nope.py` and `patches/out.diff`\n")
        shared = self.root / "shared.txt"
        shared.write_text("skills/demo/*: path: scripts/*\n", encoding="utf-8")
        layer = self.root / "layer.txt"
        layer.write_text("skills/demo/SKILL.md: path: patches/*  # the skill writes them\n", encoding="utf-8")
        code, text = self.run_main("--ignore", shared)
        self.assertEqual(code, 1, text)
        code, text = self.run_main("--ignore", shared, "--ignore", layer)
        self.assertEqual(code, 0, text)
        self.assertIn("2 ignored", text)

    def test_repo_root_for_a_layer_folder(self):
        layer = self.root / "layers" / "person"
        self.put("layers/person/rules/r.md", "---\nloads_on: drafts/**\n---\n# R\n\n"
                 "- See `rules/data.md` § How strong the evidence is and [w](rules/writing.md)\n"
                 "- Local: `rules/r.md`; repo: `knowledge/metrics/m.md`; COMPANY.md § Work tools\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            alone = K.main([str(layer)])
        self.assertEqual(alone, 1)
        self.assertIn("rules/r.md:2: loads_on: drafts/** matches no file", buf.getvalue())
        self.assertIn("section: rules/data.md (file missing)", buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = K.main([str(layer), "--repo-root", str(self.root)])
        self.assertEqual(code, 0, buf.getvalue())
        self.put("layers/person/rules/r.md", "---\nloads_on: prototypes/**\n---\n# R\n"
                 "`rules/data.md` § Tone and `scripts/gone.py`\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = K.main([str(layer), "--repo-root", str(self.root)])
        text = buf.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("loads_on: prototypes/** matches no file", text)
        self.assertIn("section: rules/data.md § Tone", text)
        self.assertIn("path: scripts/gone.py", text)

    def test_heading_naming_its_source_is_not_a_cite(self):
        self.put("rules/carried.md", "## skills/demo/SKILL.md § Steps that moved\n\n- a carried line\n")
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        self.put("rules/carried.md", "- see `skills/demo/SKILL.md` § Steps that moved\n")
        code, out = self.run_main()
        self.assertEqual(code, 1, out)

    def test_no_folders_is_skip(self):
        empty = Path(tempfile.mkdtemp())
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(K.main([str(empty)]), 4)
        finally:
            shutil.rmtree(empty, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
