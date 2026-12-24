"""Build a small preflight map using only a public issue and a clean source tree."""

import ast
import re
from collections import Counter
from pathlib import Path

from source_files import python_files

IDENTIFIER = re.compile(r"\b[A-Za-z_]\w{3,}\b", re.ASCII)
DECLARATION = re.compile(r"^[ \t]*(?:class|(?:async\s+)?def)\s+(\w+)", re.MULTILINE)
SAFE_PATH = re.compile(r"[A-Za-z0-9_./-]+")


def brief(root: Path, issue: str, max_chars=320):
    """Prefer a few rare exact symbols, preserving ambiguity and avoiding snippets."""
    names = {
        x
        for x in IDENTIFIER.findall(issue)
        if "_" in x or any(c.isupper() for c in x[1:])
    }
    names.update(re.findall(r"\b([a-z][a-z0-9]{3,})\s*\(", issue))
    if not names:
        return ""
    hits = []
    counts = Counter()
    for path in python_files(root):
        name = path.relative_to(root).as_posix()
        if not SAFE_PATH.fullmatch(name):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        declared = set(DECLARATION.findall(text)) & names
        if not declared:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if (
                not isinstance(
                    node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                )
                or node.name not in declared
            ):
                continue
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            hits.append((node.name, name, start, node.end_lineno))
            counts[node.name] += 1

    title = issue.partition("\n")[0]

    def priority(hit):
        symbol, filename, first, _last = hit
        return (counts[symbol], symbol not in title, -len(symbol), filename, first)

    rows = []
    used = 0
    for symbol, name, start, stop in sorted(hits, key=priority):
        # Skip common names. Never choose one owner from a collision.
        if counts[symbol] != 1:
            continue
        line = f"{name}:{start}-{stop} {symbol}"
        if used + len(line) + 1 > max_chars:
            continue
        rows.append(line)
        used += len(line) + 1
        if len(rows) == 3:
            break
    return "\n".join(rows)
