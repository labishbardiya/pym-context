import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adaptive import route
from agent_setup import AGENTS, manage
from context_check import compact
from meter import source
from selection_state import SelectionState
from source_files import python_files


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_agents_roundtrip(self):
        self.assertEqual(len(AGENTS), 11)
        with contextlib.redirect_stdout(io.StringIO()):
            for agent, file in AGENTS.items():
                path = self.root / file
                path.parent.mkdir(exist_ok=True, parents=True)
                for data in [None, b"", b"project rules", b"rules\r\n", b"rules\n"]:
                    if data is not None:
                        path.write_bytes(data)
                    manage(self.root, agent, "setup", True)
                    self.assertEqual(path.exists(), data is not None)
                    manage(self.root, agent, "setup")
                    managed = path.read_bytes()
                    manage(self.root, agent, "setup")
                    self.assertEqual(managed, path.read_bytes())
                    self.assertTrue(manage(self.root, agent, "doctor"))
                    manage(self.root, agent, "remove")
                    self.assertEqual(path.read_bytes() if path.exists() else None, data)
                    path.unlink(missing_ok=True)

    def test_preflight_and_refusal(self):
        path = self.root / "AGENTS.md"
        with contextlib.redirect_stdout(io.StringIO()):
            manage(self.root, "all", "setup")
            self.assertEqual(path.read_text().count("pym-context:begin"), 1)
            before = path.read_bytes()
            claude = self.root / "CLAUDE.md"
            claude.write_text(
                claude.read_text().replace("Check callers", "Review callers")
            )
            with self.assertRaises(ValueError):
                manage(self.root, "all", "remove")
            self.assertEqual(path.read_bytes(), before)
            path.unlink()
            path.symlink_to(claude)
            with self.assertRaises(ValueError):
                manage(self.root, "codex", "setup")

    def test_method_dependencies_and_cycle(self):
        text = "class Thing:\n    def first(self): return self.second()\n    def second(self): return self.first()\n    def unused(self): pass\n"
        result = source(text, ["Thing.first"])
        self.assertEqual(result.count("def first"), 1)
        self.assertIn("def second", result)
        self.assertNotIn("unused", result)

    def test_source_change_invalidates_repeat(self):
        state = SelectionState(self.root, "chat", cache=self.root)
        self.addCleanup(state.close)
        text = "test" * 100
        state.record([state.render("a", text, source="old")[1]])
        self.assertIn("unchanged", state.render("a", text, source="old")[0])
        self.assertEqual(text, state.render("a", text, source="new")[0])
        self.assertEqual(text, state.render("b", text, source="old")[0])

    def test_prune_and_single_read(self):
        for folder in [".git", "venv", "node_modules", "build", "dist"]:
            (self.root / folder).mkdir()
            (self.root / folder / "ignore.py").write_text("raise SystemExit")
        for name in ["a", "b", "c"]:
            (self.root / f"{name}.py").write_text("def check_name(): pass")
        if hasattr(os, "mkfifo"):
            os.mkfifo(self.root / "pipe.py")
        self.assertEqual(len(python_files(self.root)), 3)
        original = Path.read_text
        with (
            patch.object(
                Path, "read_text", autospec=True, side_effect=original
            ) as reader,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertIn(
                "Multiple definitions", route(self.root, "check_name", limit=2)
            )
            self.assertEqual(reader.call_count, 3)

    def test_outline(self):
        path = self.root / "mod.py"
        path.write_text("@staticmethod\ndef first(): pass\nclass Second: pass\n")
        self.assertIn("1-2 first", route(path, "", show_outline=True))
        self.assertIn("omitted", route(path, "", budget=3, show_outline=True))

    @unittest.skipUnless(
        importlib.util.find_spec("ast_grep_py"), "optional syntax extra"
    )
    def test_languages(self):
        for suffix, text in {
            ".ts": "export const runTask = (x: number) => x;",
            ".tsx": "export const runTask = () => <div/>;",
            ".jsx": "export function runTask(){ return <span/>; }",
            ".js": "export function runTask(){ return 1; }",
            ".go": "func runTask() {}",
            ".rs": "pub fn runTask() {}",
        }.items():
            with self.subTest(suffix=suffix):
                path = self.root / ("file" + suffix)
                path.write_text(
                    ("package main\n" if suffix == ".go" else "")
                    + text
                    + "\n"
                    + "// filler\n" * 100
                )
                result = route(path, "runTask")
                self.assertIn(text, result)
                self.assertNotIn("filler", result)
                with self.assertRaises(ValueError):
                    route(path, "other")

    def test_keep_failures(self):
        log = b"test_name (x.X) ... ok\nERROR details\nRan 1 test in 0.1s\nOK\n"
        self.assertEqual(compact(log, 0), log)
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "context_check",
                sys.executable,
                "-c",
                "import sys;sys.stdout.buffer.write(b'bad\\xff');sys.exit(7)",
            ],
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout, b"bad\xff")

    @unittest.skipUnless(
        importlib.util.find_spec("ast_grep_py"), "optional syntax extra"
    )
    def test_malformed_typescript(self):
        path = self.root / "broken.ts"
        path.write_text("export function runTask( { ... bad")
        with self.assertRaisesRegex(ValueError, "Parser"):
            route(path, "runTask")

    def test_large_output_bypasses_filter(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "context_check",
                sys.executable,
                "-c",
                "import sys;sys.stdout.buffer.write(b'x'*4200000)",
            ],
            capture_output=True,
            check=True,
        )
        self.assertEqual(result.stdout, b"x" * 4200000)

    def test_issue_map_is_selective(self):
        from issue_brief import brief

        (self.root / "source.py").write_text(
            "@decorator\nclass SomeWidget: pass\ndef run_report(): pass\n"
        )
        (self.root / "other.py").write_text("def run_report(): pass\n")
        (self.root / "bad\nname.py").write_text("def do_extra(): pass\n")
        prompt = "SomeWidget run_report do_extra missing_value"
        self.assertEqual(brief(self.root, prompt), "source.py:1-2 SomeWidget")
        self.assertEqual(brief(self.root, prompt, 10), "")
        self.assertEqual(brief(self.root, "nothing here"), "")

    def test_brief_stdin(self):
        (self.root / "module.py").write_text("class TargetClass: pass\n")
        result = subprocess.run(
            [sys.executable, "-m", "adaptive", str(self.root), "-", "--brief"],
            input="TargetClass issue",
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(result.stdout, "module.py:1-1 TargetClass\n")

    def test_upgrade_standard_and_preserve_user_edits(self):
        from agent_setup import DIRECT, RULE

        path = self.root / "AGENTS.md"
        path.write_bytes(b"custom rules\r\n")
        with contextlib.redirect_stdout(io.StringIO()):
            manage(self.root, "codex", "setup")
            before = path.read_bytes()
            self.assertIn(RULE.encode(), before)
            manage(self.root, "codex", "setup", True, profile="direct")
            self.assertEqual(path.read_bytes(), before)
            self.assertFalse(manage(self.root, "codex", "doctor", profile="direct"))
            manage(self.root, "codex", "setup", profile="direct")
            self.assertEqual(
                path.read_bytes(), before.replace(RULE.encode(), DIRECT.encode())
            )
            self.assertTrue(manage(self.root, "codex", "setup"))
            self.assertTrue(manage(self.root, "codex", "doctor", profile="direct"))
            manage(self.root, "codex", "setup", profile="standard")
            self.assertEqual(path.read_bytes(), before)
            manage(self.root, "codex", "setup", profile="direct")
            manage(self.root, "codex", "remove")
            self.assertEqual(path.read_bytes(), b"custom rules\r\n")
