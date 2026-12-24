"""Replay issue-only retrieval against Django base commits. Run from the project folder."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from context_find import expand, rank
from meter import chunks


def anchors(diff):
    result = set()
    active = False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            active = False
        elif line.startswith("+++ b/"):
            path = line[6:]
            active = False
        elif line.startswith("@@ "):
            n = int(re.search(r"^@@ -(\d+)", line)[1])
            active = path.startswith(
                ("django/", "src/", "requests/", "pylint/", "sphinx/")
            ) and path.endswith(".py")
        elif active:
            if line.startswith(("+", "-")):
                result.add((path, n))
            if line.startswith((" ", "-")):
                n += 1
    return result


def replay(root, row, enc):
    t = time.monotonic()
    docs = list(rank(root / "django", row["problem_statement"]))
    elapsed = time.monotonic() - t
    gold = anchors(row["patch"])
    if not gold:
        raise ValueError("No source anchors")
    files = [str(p.relative_to(root)) for p, _, _ in docs]
    result = {
        "id": row["instance_id"],
        "base": row["base_commit"],
        "files": files,
        "seconds": elapsed,
        "anchors": len(gold),
    }
    for mode in ["full", "windows", "expanded"]:
        token_count = hits = 0
        for file, (_, text, ranges) in zip(files, docs):
            if mode == "full":
                ranges = [(0, len(text.splitlines()))]
            if mode == "expanded":
                ranges = expand(text, ranges)
            token_count += len(
                enc.encode_ordinary(file + "\n" + chunks(text, ranges) + "\n")
            )
            hits += sum(
                file == f and any(a < i <= b for a, b in ranges) for f, i in gold
            )
        result[mode] = {"tokens": token_count, "hits": hits}
    return result


if __name__ == "__main__":
    import tiktoken

    data = {
        r["instance_id"].split("-")[-1]: r
        for r in json.loads(Path(sys.argv[1]).read_text())
        if r["repo"] == "django/django"
    }
    enc = tiktoken.get_encoding("o200k_base")
    for key in sys.argv[2:]:
        if shutil.disk_usage(".").free < 5500000000:
            sys.exit("Disk guard")
        with tempfile.TemporaryDirectory(dir=".") as d:
            root = Path(d)
            row = data[key]
            for args in [
                ["init", "-q"],
                [
                    "fetch",
                    "-q",
                    "--depth",
                    "1",
                    "https://github.com/django/django.git",
                    row["base_commit"],
                ],
                ["checkout", "-q", "--detach", "FETCH_HEAD"],
            ]:
                subprocess.run(["git", *args], cwd=root, check=True, timeout=120)
            metrics = replay(root, row, enc)
        metrics["free_after"] = shutil.disk_usage(".").free
        print(json.dumps(metrics), flush=True)
