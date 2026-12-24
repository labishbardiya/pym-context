import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adaptive import route


class Adaptive(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "module.py"
        self.body = "@decorator\nasync def example(value):\n    return value + 1\n"
        self.path.write_text(self.body)

    def test_known_file_skips_discovery(self):
        with patch("adaptive.focused", side_effect=AssertionError):
            self.assertIn(self.body, route(self.path, "example"))
            self.assertIn(self.body, route(self.path, ""))
            with self.assertRaises(ValueError):
                route(self.path, "missing")

    def test_large_file_retains_complete_definition(self):
        self.path.write_text(self.body + "# unrelated\n" * 500)
        result = route(self.root, "example")
        self.assertIn(self.body, result)
        self.assertNotIn("unrelated", result)
        location = route(self.root, "example", 20)
        self.assertIn("1-3", location)
        self.assertNotIn("return", location)
        self.assertIn("specify a symbol", route(self.path, ""))

    def test_ambiguity_and_fallback(self):
        (self.root / "alt.py").write_text(self.body)
        result = route(self.root, "example")
        self.assertIn("alt.py:1-3", result)
        self.assertIn("module.py:1-3", result)
        self.assertNotIn("return value", result)
        self.assertIn("Candidate paths only", route(self.root, "value"))
        self.assertIn("Candidate paths only", route(self.root, "example value"))
        with self.assertRaises(ValueError):
            route(self.root, "example", limit=0)

    def test_short_failures_cannot_hide_higher_fresh_on_solves(self):
        from cost_gate import compare

        def row(cost, solved):
            return {
                "input_tokens": cost,
                "output_tokens": 0,
                "cached_input_tokens": 0,
                "seconds": 1,
                "commands": 1,
                "grade": {"solved": solved, "seconds": 1},
            }

        a = {"x": row(100, True), "y": row(200, False)}
        b = {"x": row(110, True), "y": row(1, False)}
        report = compare((a, b), require_fresh=True)
        self.assertEqual(report["decision"], "hold")
        self.assertEqual(report["shared_solves"]["candidate_fresh"], 110)
        b["x"] = row(99, True)
        self.assertEqual(
            compare((a, b), require_fresh=True)["decision"], "candidate for replication"
        )
