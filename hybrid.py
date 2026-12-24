"""Combine exact declarations, path clues and ranked source windows."""

import ast
import re
from collections import defaultdict

from context_find import expand, rank, terms


def symbols(root, issue):
    title = terms(issue.strip().splitlines()[0])
    words = terms(issue)
    strong = {
        t.lower()
        for t in re.findall(r"\b[A-Za-z_]\w{2,}", issue)
        if "_" in t or any(x.isupper() for x in t[1:])
    }
    names = strong | title | set(re.findall(r"\.(\w{3,})", issue.lower()))
    names -= {
        "the",
        "for",
        "and",
        "not",
        "are",
        "with",
        "from",
        "that",
        "should",
        "when",
        "was",
        "cannot",
        "does",
        "have",
        "all",
        "use",
        "this",
        "can",
        "using",
        "will",
        "value",
        "return",
        "class",
        "self",
        "test",
    }
    hits = defaultdict(list)
    df = defaultdict(set)
    for path in sorted(root.rglob("*.py")):
        if (
            path.is_symlink()
            or any(
                p.startswith(".")
                or p in {"node_modules", "venv", "__pycache__", "build", "dist"}
                for p in path.relative_to(root).parts
            )
            or path.stat().st_size > 2000000
        ):
            continue
        text = path.read_text(errors="replace")
        if not names.intersection(terms(text)):
            continue
        if not any(
            m.lower() in names
            for m in re.findall(
                r"^\s*(?:class|(?:async )?def)\s+(\w+)", text, re.MULTILINE
            )
        ):
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if not isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                continue
            name = node.name.lower()
            if name not in names:
                continue
            start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
            df[name].add(path)
            hits[path].append((name, start, node.end_lineno))
    ranked = []
    for path, candidates in hits.items():
        for name, a, b in candidates:
            weight = (
                1 + 3 * (name in title) + 3 * (name in strong) + int(name in words)
            ) / (len(df[name]) ** 0.5)
            ranked.append((weight, path, a, b))
    return sorted(ranked, key=lambda item: -item[0])


class NoExactOwner(ValueError):
    """No exact declaration matched the query."""


def focused(root, issue, limit, *, dependencies=True):
    """Return exact definitions plus module dependencies for explicit names."""
    from meter import source_ranges
    from rerank import WEIGHTS, learned

    names = issue.split()
    if not names or any(
        not re.fullmatch(r"[A-Za-z_]\w*(?:\.\w+)?", name) for name in names
    ):
        raise ValueError("Use exact names, or --mode ranked --paths for prose")
    owners = {name.split(".")[0] for name in names}
    pattern = re.compile(
        r"^(?:class|(?:async\s+)?def)\s+("
        + "|".join(map(re.escape, sorted(owners)))
        + r")\b",
        re.MULTILINE,
    )
    candidates = []
    for path in sorted(root.rglob("*.py")):
        if (
            path.is_symlink()
            or any(
                p.startswith(".")
                or p in {"node_modules", "venv", "__pycache__", "build", "dist"}
                for p in path.relative_to(root).parts
            )
            or path.stat().st_size > 2_000_000
        ):
            continue
        text = path.read_text(errors="replace")
        if not owners.issubset(pattern.findall(text)):
            continue
        try:
            tree = ast.parse(text)
            spans = source_ranges(text, names, deps=dependencies, tree=tree)
        except (SyntaxError, ValueError):
            continue
        # An importer is not the definition of a requested symbol.
        defs = {
            n.name
            for n in tree.body
            if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        }
        if all(name.split(".")[0] in defs for name in names):
            candidates.append((path, text, spans))
    if not candidates:
        raise NoExactOwner(
            "No exact owner. Expand the root or use --mode ranked --paths"
        )
    if len(candidates) > limit:
        try:
            order = {p: i for i, p in enumerate(learned(root, issue, None, WEIGHTS))}
        except ValueError:
            order = {}
        candidates.sort(key=lambda row: order.get(row[0], len(order)))
        import sys

        print(
            f"{limit} of {len(candidates)} matching files. Increase --limit to inspect others.",
            file=sys.stderr,
        )
    yield from candidates[:limit]


def retrieve(root, issue, limit=3, mode="balanced"):
    if not issue.strip() or limit < 1:
        raise ValueError("Provide an issue and positive limit")
    if mode in {"focused", "definition"}:
        yield from focused(root, issue, limit, dependencies=mode == "focused")
        return
    if mode == "complete":
        primary = {p for p, _, _ in rank(root, issue, limit)}
        for p, text, ranges in owner_reads(root, issue, limit):
            if p in primary:
                ranges = [(0, len(text.splitlines()))]
            yield p, text, ranges
        return
    if mode in {"ranked", "union"}:
        from rerank import WEIGHTS, learned

        paths = learned(root, issue, limit, WEIGHTS)
        if mode == "union":
            paths = list(
                dict.fromkeys([p for p, _, _ in rank(root, issue, limit)] + paths)
            )
        for path in paths:
            text = path.read_text(errors="replace")
            yield path, text, [(0, len(text.splitlines()))]
        return
    if mode == "owner":
        yield from owner_reads(root, issue, limit)
        return
    if mode not in {"adaptive", "wide", "full", "balanced", "original"}:
        raise ValueError("Unknown retrieval mode")
    if mode == "adaptive":
        for i, (p, text, ranges) in enumerate(retrieve(root, issue, limit, "wide")):
            lines = text.splitlines()
            covered = {j for a, b in ranges for j in range(a, b)}
            if (i == 0 and len(text) <= 16000) or len(covered) >= len(lines) * 0.6:
                ranges = [(0, len(lines))]
            yield p, text, ranges
        return
    prior = list(rank(root, issue, limit))
    if mode == "full":
        for p, t, _ in prior:
            yield p, t, [(0, len(t.splitlines()))]
        return
    if mode == "original":
        for p, t, r in prior:
            yield p, t, expand(t, r)
        return
    extra = defaultdict(list)
    for score, p, a, b in symbols(root, issue):
        if score < 3:
            break
        extra[p].append((a, b))
        if sum(map(len, extra.values())) >= 5:
            break
    for p, text, ranges in prior:
        additions = extra.pop(p, [])
        spans = expand(text, ranges if mode == "wide" else ranges[:1])
        yield p, text, spans + additions
    for p, spans in extra.items():
        yield p, p.read_text(errors="replace"), spans


def owner_reads(root, issue, limit):
    """Keep existing evidence, then use independent path and diagnostic clues."""
    from collections import Counter
    from math import log

    docs = {
        p: (text, ranges)
        for p, text, ranges in retrieve(root, issue, limit, "adaptive")
    }
    title = issue.strip().splitlines()[0]
    identifiers = {
        x.lower()
        for x in re.findall(r"[a-zA-Z][\w-]{3,}", issue)
        if any(c.isupper() for c in x[1:]) or "_" in x or "-" in x
    }
    phrases = set(re.findall(r'[`"\']([\w. :/-]{5,90})[`"\']', issue.lower()))
    for line in issue.splitlines():
        if re.search(r"(Warning|Error|Exception):", line):
            phrases.add(line.split(":", 1)[1].strip().lower()[:80])
    words = (identifiers | terms(title) | {p.strip() for p in phrases}) - {
        "sphinx",
        "python",
        "django",
        "pytest",
        "requests",
        "pylint",
        "with",
        "from",
        "using",
        "this",
        "that",
        "when",
        "does",
        "should",
        "have",
        "",
    }
    words = sorted(
        (k for k in words if 4 <= len(k) <= 80),
        key=lambda k: (-int(k in title.lower()), -len(k), k),
    )[:60]
    rows = []
    freq = Counter()
    for p in sorted(root.rglob("*.py")):
        if (
            p.is_symlink()
            or any(
                i.startswith(".")
                or i in {"venv", "build", "dist", "node_modules", "__pycache__"}
                for i in p.relative_to(root).parts
            )
            or p.stat().st_size > 2000000
        ):
            continue
        s = p.read_text(errors="replace").lower().replace("-", "_")
        matches = [k for k in words if k.replace("-", "_") in s]
        if matches:
            freq.update(matches)
            rows.append((p, matches))

    def weight(k):
        return (
            (1 + log((len(rows) + 1) / (freq[k] + 1)))
            * (3 if k in title.lower() else 1)
            * (2 if k in identifiers or k in phrases else 1)
        )

    def score(pair):
        p, keys = pair
        return sum(
            weight(k) * (3 if k in p.relative_to(root).as_posix().lower() else 1)
            for k in keys
        )

    for i, (p, keys) in enumerate(sorted(rows, key=score, reverse=True)[:2]):
        text = p.read_text(errors="replace")
        lines = text.splitlines()
        prior = docs[p][1] if p in docs else []
        if i == 0 and len(text) <= 60000:
            ranges = [(0, len(lines))]
        else:
            weights = {k.replace("-", "_"): weight(k) for k in keys}

            def value(j, lines=lines, weights=weights):
                line = lines[j].lower().replace("-", "_")
                return sum(v for k, v in weights.items() if k in line)

            picks = []
            for j in sorted(range(len(lines)), key=value, reverse=True):
                if not value(j):
                    break
                if all(abs(j - z) > 35 for z in picks):
                    picks.append(j)
                if len(picks) == 3:
                    break
            ranges = expand(
                text, [(max(0, j - 15), min(j + 36, len(lines))) for j in picks]
            )
        if ranges:
            docs[p] = (text, prior + ranges)
    for p, (s, spans) in docs.items():
        yield p, s, spans
