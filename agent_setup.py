"""Manage a single, explicit Pym Context block in agent instruction files."""

import argparse
import shutil
import tempfile
from pathlib import Path

AGENTS = {
    "claude": "CLAUDE.md",
    "codex": "AGENTS.md",
    "opencode": "AGENTS.md",
    "openclaw": "AGENTS.md",
    "hermes": "AGENTS.md",
    "copilot": ".github/copilot-instructions.md",
    "pi": "AGENTS.md",
    "cursor": "AGENTS.md",
    "antigravity": "AGENTS.md",
    "grok": "AGENTS.md",
    "devin": "AGENTS.md",
}
START = "<!-- pym-context:begin"
END = "<!-- pym-context:end -->"
RULE = (
    "Read known code directly. For unclear owners use `pym-context ROOT Symbol`. "
    "Batch scoped searches. Check callers, regression tests and diff. "
    "Expand when uncertain. Run quiet tests and inspect failures."
)


DIRECT = """Read known code directly. For uncertain Python owners use context-auto ROOT Symbol. Scope searches to exact matches and nearby tests. Expand for correctness. Reuse visible reads. Add regression coverage, run quiet targeted tests, check failures and diff."""
PROFILES = {"standard": RULE, "direct": DIRECT}


def block(kind, eol, rule):
    padding = eol if kind == "join" else ""
    return f"{padding}{START} {kind} -->{eol}{rule}{eol}{END}{eol}"


def edit(text, action, exists, profile=None):
    eol = "\r\n" if "\r\n" in text else "\n"
    if START in text or END in text:
        if text.count(START) != 1 or text.count(END) != 1:
            raise ValueError("Duplicate or incomplete Pym block. Review it manually.")
        for kind in ("new", "join", "append"):
            for current, rule in PROFILES.items():
                managed = block(kind, eol, rule)
                if managed not in text:
                    continue
                if action == "remove":
                    rest = text.replace(managed, "", 1)
                    return (None if kind == "new" and not rest else rest), "remove"
                if profile and current != profile:
                    if action == "doctor":
                        return text, "mismatch"
                    return text.replace(
                        managed, block(kind, eol, PROFILES[profile]), 1
                    ), "update"
                return text, "ready"
        raise ValueError("Modified Pym block. Review it manually.")
    if action == "setup":
        kind = (
            "new"
            if not exists
            else ("join" if text and not text.endswith("\n") else "append")
        )
        return text + block(kind, eol, PROFILES[profile or "standard"]), "add"
    return text, "absent"


def apply(path, before, after):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Unsafe file: {path}")
    if (path.read_bytes() if path.exists() else None) != before:
        raise ValueError(f"Changed during setup: {path}. Retry.")
    if after is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(after.encode("utf-8"))
    try:
        if before is not None:
            shutil.copymode(path, temp)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def manage(root, agent, action, dry_run=False, *, profile=None):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose a project directory")
    paths = set(AGENTS.values()) if agent == "all" else {AGENTS[agent]}
    plan = []
    for name in sorted(paths):
        path = root / name
        if (
            path.is_symlink()
            or path.parent.resolve() != path.parent
            or (path.exists() and not path.is_file())
        ):
            raise ValueError(f"Refusing linked or special file: {path}")
        before = path.read_bytes() if path.exists() else None
        text = (before or b"").decode("utf-8")
        after, status = edit(text, action, before is not None, profile)
        plan.append((path, before, after, status))
    for path, before, after, status in plan:
        print(f"{status:7} {path}")
        if not dry_run and status in {"add", "update", "remove"}:
            apply(path, before, after)
    return all(status == "ready" for *_, status in plan)


def main(argv):
    parser = argparse.ArgumentParser(prog="pym-context " + argv[0], description=__doc__)
    parser.add_argument("--agent", choices=["all", *AGENTS], required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true")
    if argv[0] != "remove":
        parser.add_argument(
            "--profile",
            choices=PROFILES,
            help="Choose or check guidance. Omitting it preserves the installed profile.",
        )
    args = parser.parse_args(argv[1:])
    try:
        ready = manage(
            args.root,
            args.agent,
            argv[0],
            args.dry_run,
            profile=getattr(args, "profile", None),
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if argv[0] == "doctor":
        executable = shutil.which("pym-context")
        print("CLI", executable or "missing from PATH")
        if not ready or not executable:
            raise SystemExit(1)
