import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from verified import ARMS, summarize, usage


class Measurement(unittest.TestCase):
    def test_usage(self):
        e = {
            "type": "turn.completed",
            "usage": {
                "input_tokens": 90,
                "cached_input_tokens": 60,
                "output_tokens": 10,
            },
        }
        self.assertEqual(usage([e])["total_tokens"], 100)
        with self.assertRaises(ValueError):
            usage([e, e])

    def test_join(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for arm in ARMS:
                p = root / arm / "case"
                p.mkdir(parents=True)
                (p / "metrics.json").write_text(
                    json.dumps(
                        {
                            "arm": arm,
                            "instance_id": "case",
                            "model": "mock",
                            "input_tokens": 5,
                            "cached_input_tokens": 0,
                            "output_tokens": 2,
                            "total_tokens": 7,
                            "seconds": 0.1,
                        }
                    )
                )
                (p.parent / "official.json").write_text(
                    json.dumps(
                        {
                            "submitted_ids": ["case"],
                            "resolved_ids": ["case"],
                            "error_ids": [],
                        }
                    )
                )
            self.assertEqual(summarize(root)["meter"]["solve_rate"], 1)
            (p / "metrics.json").unlink()
            with self.assertRaises(ValueError):
                summarize(root)
