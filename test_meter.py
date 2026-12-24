import unittest

import meter


class Tests(unittest.TestCase):
    def test_cycle(self):
        s = "@mark\nasync def a(): return b()\ndef b(): return a()\ndef other(): pass\n"
        out = meter.source(s, ["a"])
        self.assertIn("@mark\nasync def a()", out)
        self.assertEqual(out.count("def b"), 1)
        self.assertNotIn("other", out)

    def test_method(self):
        src = "K=4\nclass A:\n    @staticmethod\n    def f(): return K\n    def g(self): pass\n"
        picked = meter.source(src, ["A.f"])
        self.assertIn("K=4", picked)
        self.assertIn("@staticmethod", picked)
        self.assertNotIn("def g", picked)
        self.assertIn("def g", meter.source(src, ["A"]))

    def test_binding(self):
        s = "import math as m\nK=2\nclass A:\n    def run(self): return m.sqrt(K)\n"
        self.assertIn(s, meter.source(s, ["A"]))

    def test_no_execution(self):
        self.assertIn(
            "raise", meter.source("def danger(): raise SystemExit()", ["danger"])
        )

    def test_unknown(self):
        with self.assertRaises(ValueError):
            meter.source("x=1", ["y"])
        with self.assertRaises(ValueError):
            meter.search("ok", "error", 1)

    def test_bad_json(self):
        for text in ['[{"x":1,"x":2}]', "[{}]", "[]"]:
            with self.assertRaises(ValueError):
                meter.rows(text, "x", "2")

    def test_matches(self):
        self.assertEqual(
            meter.rows('[{"x":1},{"x":2}]', "x", "2"), '[1 of 2 rows]\n[{"x":2}]'
        )

    def test_overlap(self):
        self.assertEqual(
            meter.search("error\nx\nERROR", "error", 1), "[1-3 of 3]\nerror\nx\nERROR"
        )

    def test_stale(self):
        d = meter.digest("old")
        self.assertEqual(meter.receipt("new", d), "new")
        self.assertIn("Unchanged", meter.receipt("old", d))
