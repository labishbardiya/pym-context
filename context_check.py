"""Collapse successful verbose unittest progress. Preserve diagnostics and failures."""

import re
import subprocess
import sys


def compact(log, status):
    # Unrecognized logs, failures, ambiguous summaries or count discrepancies pass through.
    if status:
        return log
    summary = re.findall(rb"^Ran (\d+) tests? in [0-9.]+s\r?$", log, re.MULTILINE)
    if len(summary) != 1 or not re.search(rb"^OK\r?$", log, re.MULTILINE):
        return log
    progress = re.compile(rb"^test\w* \([\w.]+\) \.\.\. ok\r?\n$", re.ASCII)
    lines = log.splitlines(keepends=True)
    count = sum(bool(progress.fullmatch(line)) for line in lines)
    if not count or count != int(summary[0]):
        return log
    return b"".join(line for line in lines if not progress.fullmatch(line))


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: context-check COMMAND [ARGS...]")
    run = subprocess.run(
        sys.argv[1:], check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    sys.stdout.buffer.write(compact(run.stdout, run.returncode))
    sys.exit(run.returncode if run.returncode >= 0 else 128 - run.returncode)


if __name__ == "__main__":
    main()
