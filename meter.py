"""Local, read-only evidence selection. Never execute target source."""

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path


def source_ranges(text, names, deps=True, *, tree=None):
    if tree is None:
        tree = ast.parse(text)
    index = {}
    parent_class = {}
    for node in tree.body:
        keys = []
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            keys = [node.name]
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            keys = [
                n.id
                for n in ast.walk(node)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
            ]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            keys = [a.asname or a.name.split(".")[0] for a in node.names]
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    index.setdefault(f"{node.name}.{member.name}", []).append(member)
                    parent_class[member] = node.name
        for key in keys:
            index.setdefault(key, []).append(node)
    missing = set(names) - index.keys()
    if missing:
        raise ValueError("Unresolved top-level symbols: " + ", ".join(sorted(missing)))
    selected = set()
    todo = list(names)
    while todo:
        for node in index.get(todo.pop(), []):
            if node in selected:
                continue
            selected.add(node)
            if deps:
                for reference in ast.walk(node):
                    if isinstance(reference, ast.Name) and isinstance(
                        reference.ctx, ast.Load
                    ):
                        todo.append(reference.id)
                    elif (
                        node in parent_class
                        and isinstance(reference, ast.Attribute)
                        and isinstance(reference.value, ast.Name)
                        and reference.value.id in {"self", "cls"}
                    ):
                        todo.append(f"{parent_class[node]}.{reference.attr}")
    return [
        (
            min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])]) - 1,
            n.end_lineno,
        )
        for n in selected
    ]


def source(text, names, deps=True):
    return chunks(text, source_ranges(text, names, deps))


def chunks(text, ranges):
    lines = text.splitlines(keepends=True)
    merged = []
    for a, b in sorted(ranges):
        a, b = max(0, a), min(len(lines), b)
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    if not merged:
        raise ValueError("No matches. Broaden the search.")
    return "\n".join(
        f"[{a + 1}-{b} of {len(lines)}]\n" + "".join(lines[a:b]) for a, b in merged
    )


def search(text, pattern, radius):
    if radius < 0:
        raise ValueError("Context must be nonnegative")
    match = re.compile(pattern, re.IGNORECASE).search
    return chunks(
        text,
        [
            (i - radius, i + radius + 1)
            for i, line in enumerate(text.splitlines())
            if match(line)
        ],
    )


def rows(text, key, value):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return obj

    data = json.loads(text, object_pairs_hook=unique)
    if not isinstance(data, list) or any(
        not isinstance(r, dict) or key not in r for r in data
    ):
        raise ValueError("Expected array of objects with the requested field")
    result = [r for r in data if str(r[key]) == value]
    if not result:
        raise ValueError("No matching rows")
    return f"[{len(result)} of {len(data)} rows]\n" + json.dumps(
        result, separators=(",", ":"), allow_nan=False
    )


def digest(out):
    return hashlib.sha256(out.encode()).hexdigest()


def receipt(out, seen):
    return "Unchanged selection " + seen + "\n" if seen == digest(out) else out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", help="UTF-8 file or - for stdin")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--symbol", nargs="+")
    mode.add_argument("--match")
    mode.add_argument("--where", nargs=2, metavar=("FIELD", "VALUE"))
    mode.add_argument("--full", action="store_true")
    p.add_argument("-C", type=int, default=3)
    p.add_argument("--seen", help="SHA256 of earlier output still in this conversation")
    p.add_argument("--digest", action="store_true")
    a = p.parse_args()
    try:
        text = (
            sys.stdin.buffer.read() if a.path == "-" else Path(a.path).read_bytes()
        ).decode()
        if a.symbol:
            out = source(text, a.symbol)
        elif a.match is not None:
            out = search(text, a.match, a.C)
        elif a.where:
            out = rows(text, *a.where)
        else:
            out = text
        if a.digest:
            print(digest(out), file=sys.stderr)
        if a.seen:
            out = receipt(out, a.seen)
        sys.stdout.buffer.write(out.encode())
    except (OSError, ValueError, SyntaxError, re.error) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
