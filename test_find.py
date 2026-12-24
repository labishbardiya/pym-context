import tempfile
import unittest
from pathlib import Path

from context_find import expand, rank
from meter import chunks


class RetrievalTests(unittest.TestCase):
    def test_cover_long_definition(self):
        text = "@decorate\ndef f():\n" + "    pass\n" * 52 + "    return 9\n"
        self.assertIn(text, chunks(text, expand(text, [(10, 20)])))

    def test_invalid_python(self):
        self.assertEqual(expand("x =", [(0, 1)]), [(0, 1)])

    def test_scope_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "example.py").write_text("def unique_label(): return 1")
            (root / "other.py").write_text("def other(): return 3")
            (root / "link.py").symlink_to(root / "example.py")
            matches = list(rank(root, "unique_label"))
            self.assertEqual([p.name for p, _, _ in matches], ["example.py"])
            with self.assertRaises(ValueError):
                list(rank(root, "nothingmatches"))


class HybridTests(unittest.TestCase):
    def test_definition_outside_ranked_file(self):
        from hybrid import retrieve

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "first.py").write_text("WidgetFactory = None\n" * 40)
            (root / "second.py").write_text(
                "class WidgetFactory:\n    def make(self): return 3\n"
            )
            result = list(retrieve(root, "WidgetFactory", 1, "wide"))
            self.assertTrue(any("return 3" in chunks(t, r) for _, t, r in result))

    def test_wide_preserves_original(self):
        from hybrid import retrieve

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "calc.py").write_text(
                "def calc_total(): return 2\n" + "# buffer\n" * 60 + "calc_total()\n"
            )

            def collect(mode):
                return {
                    (p, i)
                    for p, t, ranges in retrieve(root, "calc_total", mode=mode)
                    for a, b in ranges
                    for i in range(a, b)
                }

            self.assertTrue(collect("original") <= collect("wide"))
            self.assertEqual(len(collect("full")), 62)

    def test_owner_recovers_whole_file(self):
        from hybrid import retrieve

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = "def parse_header(): return 1\n" + "# padding\n" * 80 + "DEFAULT=3\n"
            (root / "header.py").write_text(text)
            original = list(retrieve(root, "parse_header", mode="original"))
            self.assertNotIn("DEFAULT", chunks(original[0][1], original[0][2]))
            owner = list(retrieve(root, "parse_header", mode="owner"))
            self.assertIn("DEFAULT", chunks(owner[0][1], owner[0][2]))

    def test_generated_sources_skipped(self):
        from hybrid import retrieve

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("def unique_match(): pass")
            (root / "build").mkdir()
            (root / "build" / "generated.py").write_text("def unique_match(): pass")
            for mode in ["owner", "wide", "full", "balanced", "adaptive", "original"]:
                self.assertEqual(
                    [p.name for p, _, _ in retrieve(root, "unique_match", mode=mode)],
                    ["a.py"],
                )

    def test_complete_includes_every_full_and_owner_line(self):
        from hybrid import retrieve

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.py").write_text("FeatureFlag = None\n" * 250)
            (root / "b.py").write_text("class FeatureFlag:\n    pass\n")

            def selected(mode):
                return {
                    (p, i)
                    for p, t, r in retrieve(root, "FeatureFlag", 1, mode)
                    for a, b in r
                    for i in range(a, b)
                }

            self.assertEqual(selected("full") | selected("owner"), selected("complete"))

    def test_anchor_locations(self):
        from replay import anchors

        patch = "diff --git a/src/x.py b/src/x.py\n+++ b/src/x.py\n@@ -10,3 +10,4 @@\n same\n-old\n+new\n+extra\n same\n"
        self.assertEqual(anchors(patch), {("src/x.py", 11), ("src/x.py", 12)})
