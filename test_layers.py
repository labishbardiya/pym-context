import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hybrid import retrieve
from selection_state import SelectionState


class Layers(unittest.TestCase):
    def test_scoped_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = "evidence" * 100
            s = SelectionState(root, "one", cache=root)
            self.assertEqual(s.render("a", text)[0], text)
            s.record([s.render("a", text)[1]])
            s.close()
            for scope, folder, short in [
                ("one", root, True),
                ("two", root, False),
                ("one", root / "sub", False),
            ]:
                s = SelectionState(folder, scope, cache=root)
                self.assertEqual("unchanged" in s.render("a", text)[0], short)
                self.assertEqual(s.render("a", text + "!")[0], text + "!")
                s.close()
            s = SelectionState(root, "one", True, root)
            self.assertEqual(s.render("a", text)[0], text)
            s.close()
            self.assertNotIn(text.encode(), (root / "selections.sqlite").read_bytes())

    def test_expiry(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = SelectionState(Path(tmp), "x", cache=tmp)
            text = "x" * 300
            with patch("selection_state.time.time", return_value=10):
                s.record([s.render("a", text)[1]])
            self.assertEqual(s.render("a", text)[0], text)
            s.close()

    def test_union(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("WordMatch=3\n" * 40)
            (root / "b.py").write_text("class WordMatch: pass\n")

            def paths(mode):
                return {p for p, _, _ in retrieve(root, "WordMatch", 1, mode)}

            self.assertEqual(paths("union"), paths("full") | paths("ranked"))


class Gate(unittest.TestCase):
    def test_cached_and_output(self):
        from cost_gate import bill

        self.assertEqual(
            bill(
                {"input_tokens": 100, "cached_input_tokens": 80, "output_tokens": 2},
                0.1,
                4,
            ),
            36,
        )

    def test_cache_only_savings(self):
        from cost_gate import compare

        row = {
            "input_tokens": 1000,
            "cached_input_tokens": 900,
            "output_tokens": 1,
            "commands": 1,
            "seconds": 1,
            "grade": {"solved": True, "seconds": 0},
        }
        a = {"x": row}
        b = {"x": dict(row, input_tokens=110, cached_input_tokens=0)}
        self.assertEqual(compare((a, b))["decision"], "candidate for replication")
        self.assertEqual(compare((a, b), require_fresh=True)["decision"], "hold")
        b["x"]["input_tokens"] = 99
        self.assertEqual(
            compare((a, b), require_fresh=True)["decision"], "candidate for replication"
        )

    def test_lost_cannot_be_offset(self):
        from cost_gate import compare

        def row(tokens, solved):
            return {
                "input_tokens": tokens,
                "cached_input_tokens": 0,
                "output_tokens": 0,
                "commands": 1,
                "seconds": 1,
                "grade": {"solved": solved, "seconds": 0},
            }

        a = {"t": row(100, True), "u": row(100, False)}
        b = {"t": row(1, False), "u": row(1, True)}
        self.assertEqual(compare([a, b])["decision"], "hold")
        with self.assertRaises(ValueError):
            compare([a, {}])


class Parse(unittest.TestCase):
    def test_benchmark_test_files(self):
        import subprocess

        from live_grade import restore_tests

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            tests = root / "tests"
            tests.mkdir()
            old = tests / "existing.py"
            old.write_text("base")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "tests"], cwd=root, check=True)
            old.write_text("candidate")
            new = tests / "new.py"
            new.write_text("candidate")
            keep = tests / "keep.py"
            keep.write_text("untouched")
            restore_tests(
                root, ["tests/existing.py", "tests/new.py", "tests/missing.py"]
            )
            self.assertEqual(old.read_text(), "base")
            self.assertFalse(new.exists())
            self.assertEqual(keep.read_text(), "untouched")
            restore_tests(root, ["tests/new.py"])
            with self.assertRaises(ValueError):
                restore_tests(root, ["tests/../keep.py"])

    def test_aliases_and_failures(self):
        from live_grade import parse

        log = "test_a (module.Class.test_a) ... ok\ntest_b (module.Class.test_b) ... ok\nOK\n"
        req = {"test_a (module.Class)"}
        keep = {"test_b (module.Class.test_b)"}
        self.assertTrue(parse(log, req, keep, 0)["solved"])
        self.assertFalse(parse(log, req, keep, 1)["solved"])
        self.assertFalse(parse(log, req, {"missing"}, 0)["solved"])


class Focused(unittest.TestCase):
    def test_exact_owner_and_dependencies(self):
        from meter import chunks

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "other.py").write_text("from main import Widget\n")
            (root / "main.py").write_text(
                "import math\ndef helper(): return math.pi\nclass Widget:\n    @staticmethod\n    async def calc(): return helper()\n    def unrelated(): pass\n"
            )
            ((path, text, spans),) = retrieve(root, "Widget.calc", 1, "focused")
            self.assertEqual(path.name, "main.py")
            output = chunks(text, spans)
            for value in [
                "import math",
                "def helper",
                "@staticmethod",
                "async def calc",
            ]:
                self.assertIn(value, output)
            self.assertNotIn("unrelated", output)
            with self.assertRaises(ValueError):
                list(retrieve(root, "Widget.absent", 1, "focused"))

    def test_test_log_preservation(self):
        from context_check import compact

        warning = b"warning: inspect me\n"
        summary = b"Ran 1 test in 0.12s\n\nOK\n"
        log = b"test_widget (pkg.tests.WidgetTest) ... ok\n" + warning + summary
        self.assertEqual(compact(log, 0), warning + summary)
        self.assertEqual(compact(log, 1), log)
        for other in [
            log.replace(b"1 test", b"2 tests"),
            log.replace(b"ok", b"FAIL"),
            log + summary,
            b"noise",
        ]:
            self.assertEqual(compact(other, 0), other)

    def test_definition_locations_and_ambiguity(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("one.py", "two.py"):
                (root / name).write_text(
                    "import math\n@decorate\ndef area():\n    return math.pi\n"
                )
            cmd = [
                sys.executable,
                str(Path(__file__).with_name("context_find.py")),
                folder,
                "area",
                "--mode",
                "definition",
            ]
            result = subprocess.run(
                [*cmd, "--locate", "--limit", "1"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn(":2-4", result.stdout)
            self.assertIn("1 of 2", result.stderr)
            out = subprocess.check_output(cmd, text=True)
            self.assertEqual(out.count("@decorate"), 2)
            self.assertNotIn("import math", out)
            self.assertIn("Definition only", out)
