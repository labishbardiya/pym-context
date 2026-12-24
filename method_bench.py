"""Measure selection only. No model calls or SWE-bench grading."""

import argparse
import ast
import json
import statistics
import time
from pathlib import Path

import tiktoken

import meter


def run(root):
    enc = tiktoken.get_encoding("o200k_base")
    data = []
    for p in sorted(root.rglob("*.py")):
        s = p.read_text()
        for c in ast.parse(s).body:
            if not isinstance(c, ast.ClassDef):
                continue
            for m in c.body:
                if not isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                row = {}
                for label, key in [
                    ("class", c.name),
                    ("method", c.name + "." + m.name),
                ]:
                    t = time.perf_counter_ns()
                    out = meter.source(s, [key])
                    ms = (time.perf_counter_ns() - t) / 1e6
                    row[label] = (
                        len(enc.encode_ordinary(out)),
                        ms,
                        ast.get_source_segment(s, m) in out,
                    )
                data.append(row)
    if not data:
        raise ValueError("No methods")
    return {
        label: {
            "queries": len(data),
            "tokens": sum(r[label][0] for r in data),
            "median_selector_ms": round(
                statistics.median(r[label][1] for r in data), 3
            ),
            "methods_present": sum(r[label][2] for r in data),
        }
        for label in ("class", "method")
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    report = run(parser.parse_args().src)
    print(json.dumps(report, indent=2))
    if any(r["queries"] != r["methods_present"] for r in report.values()):
        raise SystemExit(1)
