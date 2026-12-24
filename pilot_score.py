"""Score the two pilot tasks on a disposable, trusted runner with prepared dependencies."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

BASES = {
    "pallets__flask-5014": (
        "7ee9ceb71e868944a46e1ff00b506772a53a4f1d",
        "tests/test_blueprints.py",
    ),
    "django__django-14089": (
        "d01709aae21de9cd2565b9c52f32732ea28a2d98",
        "tests/utils_tests/test_datastructures.py",
    ),
}


def evaluate(task, base, pred):
    name = task["instance_id"]
    commit, testfile = BASES[name]
    if task["base_commit"] != commit or pred["instance_id"] != name:
        raise ValueError("Mismatched task")
    tests = json.loads(task["FAIL_TO_PASS"]) + json.loads(task["PASS_TO_PASS"])
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "source"
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--no-checkout",
                "--no-local",
                str(base.resolve()),
                str(src),
            ],
            check=True,
        )

        def git(*args, patch=None):
            subprocess.run(["git", *args], check=True, cwd=src, text=True, input=patch)

        git("checkout", "-q", "--detach", commit)
        if pred["model_patch"]:
            git("apply", "-", patch=pred["model_patch"])
        git("restore", "--", testfile)
        git("apply", "-", patch=task["test_patch"])
        flask = name.startswith("pallets")
        testargs = (
            ["-m", "pytest", "-q", "--junitxml=tests.xml", *tests]
            if flask
            else [
                "tests/runtests.py",
                "utils_tests.test_datastructures",
                "--parallel",
                "1",
                "--verbosity",
                "2",
            ]
        )
        started = time.monotonic()
        r = subprocess.run(
            [sys.executable, *testargs],
            cwd=src,
            capture_output=True,
            text=True,
            env=dict(os.environ, PYTHONPATH=str(src / "src" if flask else src)),
            timeout=120,
            check=False,
        )
        seconds = time.monotonic() - started
        if flask:
            nodes = list(ET.parse(src / "tests.xml").iter("testcase"))
            passed = {testfile + "::" + t.attrib["name"] for t in nodes if not len(t)}
        else:
            passed = {
                f"{m} ({cls})"
                for m, cls in re.findall(
                    r"^(\w+) \(([^)]+)\.\1\) \.\.\. ok$",
                    r.stdout + r.stderr,
                    re.MULTILINE,
                )
            }
        required = set(tests)
        return {
            "instance_id": name,
            "passed": len(required & passed),
            "required": len(required),
            "resolved": r.returncode == 0 and required <= passed,
            "seconds": seconds,
            "missing": sorted(required - passed),
        }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ["dataset", "base", "prediction"]:
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    prediction = json.loads(a.prediction.read_text())
    row = next(
        x
        for x in json.loads(a.dataset.read_text())
        if x["instance_id"] == prediction["instance_id"]
    )
    print(json.dumps(evaluate(row, a.base, prediction)))
