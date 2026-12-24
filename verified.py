"""Capture one isolated Codex attempt or join attempts with official evaluator results."""

import argparse
import json
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

ARMS = ("vanilla", "rtk", "headroom", "meter")


def usage(events):
    turns = [e["usage"] for e in events if e["type"] == "turn.completed"]
    if len(turns) != 1 or any(e["type"] == "turn.failed" for e in events):
        raise ValueError("Expected one successful turn")
    u = turns[0]
    return {**u, "total_tokens": u["input_tokens"] + u["output_tokens"]}


def capture(a):
    task = json.loads(a.task.read_text())
    root = a.checkout.resolve()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True)

    if git("rev-parse", "HEAD").strip() != task["base_commit"] or git(
        "status", "--porcelain"
    ):
        raise ValueError("Requires a clean checkout at the task base commit")
    home = a.home.resolve()
    if not home.is_dir() or not (home / "config.toml").is_file():
        raise ValueError("Prepare an isolated arm profile before capture")
    if root in home.parents or root == home:
        raise ValueError("Keep the arm home outside the checkout")
    target = a.output.resolve() / a.arm / task["instance_id"]
    if root in target.parents:
        raise ValueError("Keep measurements outside the checkout")
    target.mkdir(parents=True, exist_ok=False)
    cmd = [
        "codex",
        "exec",
        "--ephemeral",
        "--json",
        "--sandbox",
        "workspace-write",
        "-m",
        a.model,
        "-c",
        'model_reasoning_effort="medium"',
        "-c",
        "features.memories=false",
        "-",
    ]
    prompt = (
        "Fix this issue in the current repository. Run relevant tests. Do not commit.\n"
        + task["problem_statement"]
    )
    env = dict(os.environ, CODEX_HOME=str(home))
    start = time.monotonic()
    hint_count = 0
    if a.brief:
        if a.arm != "meter":
            raise ValueError("--brief is only available for the meter arm")
        hints = subprocess.check_output(
            ["pym-context", ".", "-", "--brief"],
            input=task["problem_statement"],
            text=True,
            cwd=root,
            env=env,
            timeout=90,
        )
        if hints:
            prompt += "\n\nPossible source locations (verify against code):\n" + hints
            hint_count = len(hints.splitlines())
    run = subprocess.run(
        cmd,
        check=False,
        input=prompt,
        text=True,
        cwd=root,
        env=env,
        capture_output=True,
        timeout=a.timeout,
    )
    elapsed = time.monotonic() - start
    if run.returncode:
        raise RuntimeError(f"Codex exited {run.returncode}. Attempt incomplete.")
    events = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
    stats = usage(events)
    commands = [
        e.get("item", {}).get("command", "")
        for e in events
        if e.get("type") == "item.completed"
        and e.get("item", {}).get("type") == "command_execution"
    ]
    stats.update(
        commands=len(commands),
        hint_count=hint_count,
        pym_commands=sum("pym-context " in c for c in commands),
        meter_commands=sum("context-meter " in c for c in commands),
        rtk_commands=sum("rtk " in c for c in commands),
    )
    stats.update(
        instance_id=task["instance_id"], arm=a.arm, model=a.model, seconds=elapsed
    )
    with tempfile.TemporaryDirectory() as tmp:
        index_env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))

        def index(*args):
            return subprocess.check_output(
                ["git", "-C", str(root), *args], env=index_env, text=True
            )

        index("read-tree", "HEAD")
        index("add", "-N", "--", ".")
        patch = index("diff", "--binary", "HEAD")
    pred = {
        "instance_id": task["instance_id"],
        "model_name_or_path": a.arm,
        "model_patch": patch,
    }
    (target / "prediction.jsonl").write_text(json.dumps(pred) + "\n")
    (target / "metrics.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats))


def summarize(root):
    reference = None
    model = None
    report = {}
    for arm in ARMS:
        folder = root / arm
        entries = [json.loads(p.read_text()) for p in folder.glob("*/metrics.json")]
        ids = {r["instance_id"] for r in entries}
        if (
            not ids
            or len(ids) != len(entries)
            or (reference is not None and ids != reference)
        ):
            raise ValueError("Missing, duplicate or unpaired attempts")
        reference = ids
        for entry in entries:
            model = model or entry["model"]
            if entry["model"] != model or entry["arm"] != arm:
                raise ValueError("Mixed model or arm")
        scores = json.loads((folder / "official.json").read_text())
        if set(scores["submitted_ids"]) != ids or scores["error_ids"]:
            raise ValueError("Unpaired evaluation or infrastructure error")
        solved = set(scores["resolved_ids"])
        if not solved <= ids:
            raise ValueError("Unexpected resolved IDs")
        report[arm] = {
            "n": len(ids),
            "solved": len(solved),
            "solve_rate": len(solved) / len(ids),
            "median_generation_seconds": statistics.median(
                r["seconds"] for r in entries
            ),
            **{
                key: sum(r[key] for r in entries)
                for key in [
                    "input_tokens",
                    "cached_input_tokens",
                    "output_tokens",
                    "total_tokens",
                ]
            },
        }
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="operation", required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("arm", choices=ARMS)
    for field in ["task", "checkout", "home", "output"]:
        cap.add_argument(field, type=Path)
    cap.add_argument("--model", required=True)
    cap.add_argument(
        "--brief",
        action="store_true",
        help="Attach local issue locations to the meter prompt",
    )
    cap.add_argument("--timeout", type=int, default=1800)
    sub.add_parser("summary").add_argument("output", type=Path)
    args = cli.parse_args()
    if args.operation == "capture":
        capture(args)
    else:
        print(json.dumps(summarize(args.output), indent=2))
