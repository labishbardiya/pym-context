"""Local pairwise ranking. No model service, credentials, or runtime training."""

import math
import re
from collections import Counter

from context_find import WORD, terms


def features(root, query):
    title = terms(query.strip().splitlines()[0])
    words = terms(query)
    identifiers = {
        k.lower()
        for k in WORD.findall(query)
        if "_" in k or any(c.isupper() for c in k[1:])
    }
    docs = []
    df = Counter()
    for p in sorted(root.rglob("*.py")):
        if (
            p.is_symlink()
            or any(
                i.startswith(".")
                or i in {"venv", "build", "dist", "node_modules", "__pycache__"}
                for i in p.relative_to(root).parts
            )
            or p.stat().st_size > 2_000_000
        ):
            continue
        s = p.read_text(errors="replace")
        counts = Counter(k for k in WORD.findall(s.lower()) if k in words)
        if not counts:
            continue
        df.update(counts.keys())
        decl = {
            x.lower()
            for x in re.findall(
                r"^\s*(?:async\s+)?(?:class|def)\s+(\w+)", s, re.MULTILINE
            )
        }
        docs.append((p, counts, decl, len(s)))
    if not docs:
        raise ValueError("No candidates")
    weights = {k: math.log((len(docs) + 1) / (n + 0.5)) for k, n in df.items()}
    rows = {}
    for p, c, d, n in docs:
        name = p.stem.lower()
        path = p.relative_to(root).as_posix().lower()
        parts = terms(path.replace("_", " "))

        def score(keys, w=weights):
            return sum(w.get(k, 0) for k in sorted(keys))

        lex = sum(
            weights[k] * v / (v + 1 + n / 30000) * (4 if k in title else 1)
            for k, v in c.items()
        ) + 2 * weights.get(name, 0) * (4 if name in title else 1)
        rows[p] = [
            lex,
            score(c),
            score(title & c.keys()),
            score(identifiers & c.keys()),
            score(d & words),
            score(d & title),
            score(d & identifiers),
            len(parts & words),
            len(parts & title),
            int(name in title),
            int(p.name.lower() in query.lower()),
            int(path in query.lower()),
            math.log1p(n),
        ]
    scales = [max(col) or 1 for col in zip(*rows.values())]
    return {p: [x / y for x, y in zip(row, scales)] for p, row in rows.items()}


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def learned(root, query, limit, weights):
    rows = features(root, query)
    return sorted(rows, key=lambda p: dot(rows[p], weights), reverse=True)[:limit]


WEIGHTS = [
    0.9450022,
    0.27969896,
    0.77513336,
    0.37153412,
    0.73133335,
    0.9102628,
    0.2347004,
    0.63436053,
    0.34402866,
    0.28607011,
    0.56743043,
    0.61546511,
    -0.1239541,
]
