"""Static comparison. No code from a benchmark checkout is executed."""

import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import tiktoken

from hybrid import retrieve
from meter import chunks
from replay import anchors

ROOTS = {
    "pylint-dev/pylint": "pylint",
    "sphinx-doc/sphinx": "sphinx",
    "psf/requests": "requests",
    "pytest-dev/pytest": "src",
    "pallets/flask": "src",
    "django/django": "django",
}


def measure(root, row, enc):
    src = root / ROOTS[row["repo"]]
    result = {"id": row["instance_id"], "commit": row["base_commit"]}
    for mode in ["original", "balanced", "wide", "adaptive", "owner", "complete"]:
        start = time.perf_counter()
        docs = list(retrieve(src, row["problem_statement"], mode=mode))
        elapsed = time.perf_counter() - start
        for variant in [mode, "full"] if mode == "original" else [mode]:
            lines = {}
            tokens = 0
            for path, text, ranges in docs:
                name = path.relative_to(root).as_posix()
                if variant == "full":
                    ranges = [(0, len(text.splitlines()))]
                lines[name] = ranges
                tokens += len(
                    enc.encode_ordinary(name + "\n" + chunks(text, ranges) + "\n")
                )
            gold = anchors(row["patch"])
            if not gold:
                raise ValueError("No source anchors")
            hits = sum(any(a < i <= b for a, b in lines.get(f, [])) for f, i in gold)
            result[variant] = {
                "tokens": tokens,
                "hits": hits,
                "anchors": len(gold),
                "complete": hits == len(gold),
                "files": list(lines),
                "retrieval_ms": round(elapsed * 1000, 2),
            }
    return result


def fetch(root, row):
    rev = row["base_commit"]
    if not re.fullmatch("[0-9a-f]{40}", rev) or row["repo"] not in ROOTS:
        raise ValueError("Unknown source")
    archive = root / "source.tar.gz"
    subprocess.run(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--retry",
            "2",
            "--max-time",
            "90",
            "--max-filesize",
            "50000000",
            "-o",
            str(archive),
            f"https://codeload.github.com/{row['repo']}/tar.gz/{rev}",
        ],
        check=True,
    )
    total = 0
    with tarfile.open(archive, "r:gz") as tar:
        for entry in tar:
            bits = Path(entry.name).parts[1:]
            if (
                not entry.isfile()
                or not bits
                or bits[0] != ROOTS[row["repo"]]
                or ".." in bits
                or not entry.name.endswith(".py")
            ):
                continue
            total += entry.size
            if total > 50000000:
                raise ValueError("Oversize checkout")
            dst = root.joinpath(*bits)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(tar.extractfile(entry).read())


if __name__ == "__main__":
    seen = []
    enc = tiktoken.get_encoding("o200k_base")
    for row in json.loads(Path(sys.argv[1]).read_text()):
        if "fresh" in sys.argv[2:]:
            if row["repo"] != "sphinx-doc/sphinx":
                continue
            seen.append(row["instance_id"])
            if not 11 <= len(seen) <= 22:
                continue
        elif "holdout" in sys.argv[2:]:
            if row["repo"] not in {"pylint-dev/pylint", "sphinx-doc/sphinx"}:
                continue
            if row["repo"] == "sphinx-doc/sphinx":
                if sum(1 for x in seen if x == "sphinx-doc/sphinx") >= 10:
                    continue
                seen.append(row["repo"])
        elif (
            row["repo"] in {"pylint-dev/pylint", "sphinx-doc/sphinx"}
            or row["repo"] not in ROOTS
            or row["repo"] == "django/django"
            and row["instance_id"].split("-")[-1] not in sys.argv[2:]
        ):
            continue
        if shutil.disk_usage(".").free < 5500000000:
            sys.exit("Disk guard")
        with tempfile.TemporaryDirectory(dir=".") as d:
            root = Path(d)
            fetch(root, row)
            result = measure(root, row, enc)
        result["free_after"] = shutil.disk_usage(".").free
        print(json.dumps(result), flush=True)
