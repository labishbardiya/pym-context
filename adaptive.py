"""Choose a direct read, an exact Python definition, or navigation hints."""

import argparse
import re
from pathlib import Path

from hybrid import NoExactOwner, focused
from meter import chunks, source_ranges
from rerank import WEIGHTS, learned

# A rough character budget for deciding when to navigate instead of sending
# source. A definition is always returned whole or represented by a location.
DEFAULT_CHARS = 3200


def select(path, text, ranges, budget):
    locations = ", ".join(f"{a + 1}-{b}" for a, b in sorted(ranges))
    selected = chunks(text, ranges)
    if len(text) <= budget and len(text) <= len(selected) + 240:
        return f"{path} (full)\n{text}"
    if len(selected) <= budget:
        return f"{path} (definition only)\n{selected}"
    return f"{path}:{locations} (locations only, read these ranges or increase --chars)"


def route(root, query, budget=DEFAULT_CHARS, limit=3):
    query = query.strip()
    if limit < 1 or budget < 1:
        raise ValueError("Use positive --limit and --chars")
    if root.is_symlink():
        raise ValueError("Use the real path")
    if root.is_file():
        text = root.read_text()
        if not query:
            if len(text) <= budget:
                return f"{root} (full)\n{text}"
            return f"{root} ({len(text.splitlines())} lines, specify a symbol or increase --chars)"
        return select(
            root, text, source_ranges(text, query.split(), deps=False), budget
        )
    if not root.is_dir() or not query:
        raise ValueError("Specify a source file or a directory and query")
    if re.fullmatch(r"[A-Za-z_]\w*(?:\.\w+)?", query):
        try:
            hits = list(focused(root, query, max(2, limit), dependencies=False))
        except NoExactOwner:
            pass
        else:
            if len(hits) == 1:
                return select(*hits[0], budget)
            return "Multiple definitions. Select a file.\n" + "\n".join(
                f"{path}:" + ",".join(f"{a + 1}-{b}" for a, b in sorted(spans))
                for path, _, spans in hits[:limit]
            )
    paths = learned(root, query, limit, WEIGHTS)
    return "Candidate paths only. Verify before editing.\n" + "\n".join(map(str, paths))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--chars", type=int, default=DEFAULT_CHARS)
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    try:
        print(route(args.root, args.query, args.chars, args.limit))
    except (ValueError, OSError, SyntaxError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
