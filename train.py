"""Fit on development IDs only. Store aggregate weights and no source text."""

import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

from compare import ROOTS, fetch
from replay import anchors
from rerank import dot, features


def train(records):
    pairs = []
    for rows, gold in records:
        negatives = sorted(
            [v for k, v in rows.items() if k not in gold],
            key=lambda v: v[0],
            reverse=True,
        )[:15]
        for key in sorted(gold & rows.keys()):
            for v in negatives:
                pairs.append([a - b for a, b in zip(rows[key], v, strict=True)])
    if not pairs:
        raise ValueError("Empty training pairs")
    w = [0.0] * len(pairs[0])
    for _ in range(180):
        grad = [0.0] * len(w)
        for diff in pairs:
            factor = 1 / (1 + math.exp(dot(w, diff)))
            for j, x in enumerate(diff):
                grad[j] += factor * x
        w = [x + 0.4 * (g / len(pairs) - 0.025 * x) for x, g in zip(w, grad)]
    return [round(x, 8) for x in w]


if __name__ == "__main__":
    data = {r["instance_id"]: r for r in json.loads(Path(sys.argv[1]).read_text())}
    records = []
    for l in (
        (Path(__file__).parent / "results/development.jsonl").read_text().splitlines()
    ):
        spec = json.loads(l)
        row = data[spec["id"]]
        if shutil.disk_usage(".").free < 5500000000:
            sys.exit("Disk guard")
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp)
            fetch(root, row)
            values = features(root / ROOTS[row["repo"]], row["problem_statement"])
            records.append(
                (
                    {p.relative_to(root).as_posix(): v for p, v in values.items()},
                    {f for f, _ in anchors(row["patch"])},
                )
            )
        print(len(records), spec["id"], file=sys.stderr, flush=True)
    print(train(records))
