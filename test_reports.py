"""Validate recorded runs without making model requests."""

import json
import unittest
from pathlib import Path

from cost_gate import compare

RESULTS = Path(__file__).with_name("results")


class Reports(unittest.TestCase):
    def test_paired_runs(self):
        controls = json.loads((RESULTS / "controls.json").read_text())
        seen = set()
        for filename, policy in [
            ("fresh", "fresh"),
            ("focused-live", "focused"),
            ("auto", "auto"),
            ("pym", "pym"),
            ("brief", "brief"),
        ]:
            with self.subTest(profile=policy):
                groups = json.loads((RESULTS / f"{filename}.json").read_text())
                report = (RESULTS / f"{policy}.md").read_text()
                self.assertEqual(set(groups), {"vanilla", "rtk", "headroom", policy})
                ids = set(groups[policy])
                self.assertTrue(ids)
                self.assertFalse(seen & ids)
                seen.update(ids)
                for arm, records in groups.items():
                    self.assertEqual(ids, set(records))
                    for instance, row in records.items():
                        control = controls[instance.removeprefix("django__django-")]
                        self.assertTrue(control["red"]["fail_reproduced"])
                        self.assertTrue(control["green"]["solved"])
                        grade = row["grade"]
                        self.assertGreater(grade["required"], 0)
                        self.assertEqual(
                            grade["required"], control["green"]["required"]
                        )
                        self.assertTrue(0 <= grade["passed"] <= grade["required"])
                        if grade["solved"]:
                            self.assertEqual(grade["passed"], grade["required"])
                            self.assertEqual(grade["missing"], [])
                        self.assertTrue(
                            0 <= row["cached_input_tokens"] <= row["input_tokens"]
                        )
                        self.assertEqual(
                            row["total"], row["input_tokens"] + row["output_tokens"]
                        )
                        self.assertRegex(row["patch_sha256"], r"^[0-9a-f]{64}$")
                        if arm == "rtk":
                            self.assertGreater(row["evidence"]["rewrites"], 0)
                        if arm == "headroom":
                            self.assertGreater(row["evidence"]["responses"], 0)
                    metrics = compare((records, groups[policy]), require_fresh=True)[
                        "baseline"
                    ]
                    values = [arm, f"{metrics['solved']}/{len(ids)}"]
                    values.extend(
                        f"{metrics[name]:,}"
                        for name in ("fresh", "cached", "output", "total_tokens")
                    )
                    values.extend(
                        [f"{metrics['mean_seconds']:.2f}", str(metrics["shell_calls"])]
                    )
                    self.assertIn("| " + " | ".join(values) + " |", report)
