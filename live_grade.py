"""Recheck a single prediction for the recorded Django cases on a disposable runner."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def parse(log, fail, keep, exit_code):
    ok = set()
    bad = set()
    for line in log.splitlines():
        if " ... " not in line:
            continue
        key, status = line.rsplit(" ... ", 1)
        if status not in {"ok", "FAIL", "ERROR"}:
            continue
        group = ok if status == "ok" else bad
        group.add(key)
        group.add(re.sub(r"^(\w+) \((.*)\.\1\)$", r"\1 (\2)", key))
    for key in fail:
        if any(
            line.startswith(("FAIL: " + key, "ERROR: " + key))
            for line in log.splitlines()
        ):
            bad.add(key)
    return {
        "passed": len((fail | keep) & ok),
        "required": len(fail | keep),
        "fail_reproduced": fail <= bad and keep <= ok,
        "solved": exit_code == 0 and fail | keep <= ok and not bad and "\nOK" in log,
        "missing": sorted((fail | keep) - ok),
    }


def restore_tests(repo, files):
    """Restore tracked tests and clear candidate additions at benchmark paths."""
    for name in files:
        path = repo / name
        if (
            not name.startswith("tests/")
            or ".." in path.parts
            or path.parent.resolve() != path.parent
        ):
            raise ValueError("Invalid test path")
    tracked = set(
        subprocess.check_output(
            ["git", "--literal-pathspecs", "ls-files", "-z", "--", *files],
            cwd=repo,
            text=True,
            timeout=120,
        )
        .rstrip("\0")
        .split("\0")
    ) & set(files)
    if tracked:
        subprocess.run(
            ["git", "--literal-pathspecs", "restore", "--", *sorted(tracked)],
            cwd=repo,
            check=True,
            timeout=120,
        )
    for new in set(files) - tracked:
        (repo / new).unlink(missing_ok=True)


def check(task, patch, repo):
    controls = json.loads(
        Path(__file__).with_name("results").joinpath("controls.json").read_text()
    )
    key = task["instance_id"].removeprefix("django__django-")
    if task["repo"] != "django/django" or controls[key]["base"] != task["base_commit"]:
        raise ValueError("Unknown issue or revision")
    files = [
        line[6:]
        for line in task["test_patch"].splitlines()
        if line.startswith("+++ b/tests/")
    ]
    modules = [
        f[6:-3].replace("/", ".")
        for f in files
        if "/test" in f or f.endswith("tests.py")
    ]
    if not modules:
        raise ValueError("Missing test modules")

    def git(*args, data=None):
        subprocess.run(
            ["git", *args], cwd=repo, check=True, input=data, text=True, timeout=120
        )

    git("init", "-q")
    git(
        "fetch",
        "-q",
        "--depth",
        "1",
        "https://github.com/django/django.git",
        task["base_commit"],
    )
    git("checkout", "-q", "--detach", "FETCH_HEAD")
    if patch:
        git("apply", "-", data=patch)
    restore_tests(repo, files)
    git("apply", "-", data=task["test_patch"])
    start = time.monotonic()
    proc = subprocess.run(
        [
            sys.executable,
            "tests/runtests.py",
            *modules,
            "--parallel",
            "1",
            "--verbosity",
            "2",
        ],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=120,
        check=False,
        env=dict(os.environ, PYTHONPATH=str(repo)),
    )
    stats = parse(
        proc.stdout,
        set(json.loads(task["FAIL_TO_PASS"])),
        set(json.loads(task["PASS_TO_PASS"])),
        proc.returncode,
    )
    return {**stats, "test_seconds": time.monotonic() - start}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dataset", type=Path)
    cli.add_argument("predictions", type=Path)
    cli.add_argument("instance")
    args = cli.parse_args()
    (row,) = [
        r
        for r in json.loads(args.dataset.read_text())
        if r["instance_id"] == args.instance
    ]
    (pred,) = [
        p
        for p in map(json.loads, args.predictions.read_text().splitlines())
        if p["instance_id"] == args.instance
    ]
    if shutil.disk_usage(".").free < 5_500_000_000:
        sys.exit("Disk guard")
    with tempfile.TemporaryDirectory(dir=".") as folder:
        print(json.dumps(check(row, pred["model_patch"], Path(folder).resolve())))
