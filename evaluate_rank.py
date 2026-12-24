"""Score the fixed ranker against unseen Sphinx revisions. No model inference."""

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from compare import fetch
from hybrid import retrieve
from meter import chunks
from replay import anchors


def evaluate(root, row, enc):
    gold = anchors(row["patch"])
    if not gold:
        raise ValueError("Missing anchors")
    result = {
        "id": row["instance_id"],
        "base": row["base_commit"],
        "anchors": len(gold),
    }
    for mode in ["full", "ranked", "union"]:
        t = time.monotonic()
        files = list(retrieve(root / "sphinx", row["problem_statement"], 3, mode))
        elapsed = time.monotonic() - t
        names = [p.relative_to(root).as_posix() for p, _, _ in files]
        tokens = sum(
            len(enc.encode_ordinary(name + "\n" + chunks(s, r) + "\n"))
            for name, (_, s, r) in zip(names, files)
        )
        result[mode] = {
            "files": names,
            "tokens": tokens,
            "hits": sum(f in names for f, _ in gold),
            "all": all(f in names for f, _ in gold),
            "seconds": elapsed,
        }
    return result


if __name__ == "__main__":
    import tiktoken

    enc = tiktoken.get_encoding("o200k_base")
    data = [
        r
        for r in json.loads(Path(sys.argv[1]).read_text())
        if r["repo"] == "sphinx-doc/sphinx"
    ][22:]
    for r in data:
        if shutil.disk_usage(".").free < 5500000000:
            sys.exit("Disk guard")
        with tempfile.TemporaryDirectory(dir=".") as d:
            root = Path(d)
            fetch(root, r)
            result = evaluate(root, r, enc)
        print(json.dumps(result), flush=True)
