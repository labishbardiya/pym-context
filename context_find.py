"""Local, issue-driven retrieval. No network, embeddings, or persistent index."""

import argparse
import ast
import math
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from meter import chunks, digest

WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")


def terms(s):
    return {v.lower() for v in WORD.findall(s)}


def rank(root, query, limit=3):
    if not query.strip() or limit < 1:
        raise ValueError("Provide an issue and positive limit")
    title = query.strip().splitlines()[0]
    focus = terms(title)
    keys = terms(query)
    df = Counter()
    docs = []
    for path in sorted(root.rglob("*.py")):
        if path.is_symlink() or any(
            p.startswith(".")
            or p in {"node_modules", "venv", "__pycache__", "build", "dist"}
            for p in path.relative_to(root).parts
        ):
            continue
        if path.stat().st_size > 2_000_000:
            continue
        body = path.read_text(errors="replace")
        counts = Counter(t for t in WORD.findall(body.lower()) if t in keys)
        if counts:
            df.update(counts.keys())
            docs.append((path, counts, len(body)))
    if not docs:
        raise ValueError("No candidates. Expand the root or query.")
    w = {
        k: math.log((len(docs) + 1) / (n + 0.5)) * (4 if k in focus else 1)
        for k, n in sorted(df.items())
    }

    def score(row):
        p, counts, size = row
        return sum(
            w[k] * v / (v + 1 + size / 30000) for k, v in counts.items()
        ) + 2 * w.get(p.stem.lower(), 0)

    for path, _, _ in sorted(docs, key=score, reverse=True)[:limit]:
        text = path.read_text(errors="replace")
        lines = text.splitlines()
        weights = []
        for i, line in enumerate(lines):
            names = terms(line)
            decl = re.search(r"^\s*(?:class|def|async def)\s+(\w+)", line)
            bonus = 4 * w.get(decl[1].lower(), 0) if decl else 0
            weights.append(sum(w.get(t, 0) for t in sorted(names)) + bonus)
        selected = []
        for i in sorted(range(len(lines)), key=lambda j: -weights[j]):
            if not weights[i]:
                break
            if all(abs(i - j) > 32 for j in selected):
                selected.append(i)
            if len(selected) == 3:
                break
        ranges = [(max(i - 12, 0), min(i + 33, len(lines))) for i in selected]
        yield path, text, ranges


def expand(text, ranges):
    """Include complete functions touched by the original excerpt."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return ranges
    spans = list(ranges)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
            if any(start < b and node.end_lineno > a for a, b in ranges):
                spans.append((start, node.end_lineno))
    return spans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("issue", help="Issue text or - for stdin")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--paths", action="store_true")
    parser.add_argument(
        "--locate",
        action="store_true",
        help="Show only exact definition locations for --mode definition",
    )
    parser.add_argument(
        "--mode",
        choices=[
            "definition",
            "focused",
            "original",
            "balanced",
            "wide",
            "adaptive",
            "owner",
            "complete",
            "full",
            "ranked",
            "union",
        ],
        default="original",
    )
    parser.add_argument(
        "--seen",
        action="append",
        default=[],
        help="Previously displayed block SHA256, repeatable",
    )
    parser.add_argument(
        "--digests", action="store_true", help="Write block identities to stderr"
    )
    parser.add_argument(
        "--session",
        help="Opt in to 30-minute digest reuse within a unique conversation",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Forget session receipts and return all selected blocks",
    )
    a = parser.parse_args()
    if a.locate and (
        a.mode != "definition" or a.paths or a.session or a.seen or a.digests
    ):
        parser.error("--locate requires --mode definition without receipts or --paths")
    if a.refresh and not a.session:
        parser.error("--refresh needs --session")
    if a.session and (a.paths or a.seen):
        parser.error("--session requires excerpt output without --seen")
    state = None
    pending = []
    try:
        from hybrid import retrieve

        if a.session:
            from selection_state import SelectionState

            try:
                state = SelectionState(a.root, a.session, a.refresh)
            except (sqlite3.Error, OSError):
                print(
                    "Receipts unavailable. Returning all selections.", file=sys.stderr
                )
        query = sys.stdin.read() if a.issue == "-" else a.issue
        for path, text, ranges in retrieve(a.root, query, a.limit, a.mode):
            if a.locate:
                for start, stop in sorted(ranges):
                    print(f"{path}:{start + 1}-{stop}")
                continue
            if a.paths:
                print(path)
                continue
            block = f"{path}\n" + chunks(text, ranges)
            if a.mode == "definition":
                block += "\nDefinition only. Check callers and use --mode focused for local dependencies."
            if a.digests or a.seen:
                key = digest(block)
                if a.digests:
                    print(key, path, file=sys.stderr)
                if key in a.seen:
                    print(f"{path} (unchanged selection {key})")
                    continue
            if state:
                try:
                    block, stamp = state.render(path, block)
                    pending.append(stamp)
                except sqlite3.Error:
                    print(
                        "Receipt lookup failed. Returning this selection.",
                        file=sys.stderr,
                    )
            print(block)
        if state:
            sys.stdout.flush()
            try:
                state.record(pending)
            except sqlite3.Error:
                print("Could not save receipts.", file=sys.stderr)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    finally:
        if state:
            state.close()


if __name__ == "__main__":
    main()
