"""Choose a direct read, an exact Python definition, or navigation hints."""

import argparse
import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from agent_setup import RULE
from hybrid import NoExactOwner, focused
from meter import chunks, source_ranges
from rerank import WEIGHTS, learned
from structure import LANGUAGES, declarations, outline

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


def route(root, query, budget=DEFAULT_CHARS, limit=3, *, show_outline=False):
    query = query.strip()
    if limit < 1 or budget < 1:
        raise ValueError("Use positive --limit and --chars")
    if root.is_symlink():
        raise ValueError("Use the real path")
    if show_outline and (not root.is_file() or query):
        raise ValueError("--outline requires a single file without a query")
    if root.is_file():
        text = root.read_text(encoding="utf-8")
        if show_outline:
            return outline(root, text, budget)
        if not query:
            if len(text) <= budget:
                return f"{root} (full)\n{text}"
            return f"{root} ({len(text.splitlines())} lines, specify a symbol or increase --chars)"
        if root.suffix.lower() in LANGUAGES:
            spans = [(a, b) for name, a, b in declarations(root, text) if name == query]
            if not spans:
                raise ValueError(
                    "No exact name. Inspect --outline or the file directly."
                )
            return select(root, text, spans, budget)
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
    if sys.argv[1:2] and sys.argv[1] in {"setup", "doctor", "remove"}:
        from agent_setup import main as manage

        return manage(sys.argv[1:])
    try:
        installed = version("pym-context")
    except PackageNotFoundError:
        installed = "source checkout"
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Agent setup: pym-context setup|doctor|remove --agent NAME. Examples: pym-context src Widget.render | pym-context module.py | pym-context . 'retry timeout'",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {installed}")
    parser.add_argument(
        "--instructions",
        action="version",
        version=RULE,
        help="Print agent guidance without editing any files",
    )
    parser.add_argument("root", type=Path, help="Known file or narrow source directory")
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Exact Python name, Class.method, or a quoted issue description for directory search",
    )
    parser.add_argument(
        "--chars",
        type=int,
        default=DEFAULT_CHARS,
        help="Source character budget before returning a location (default %(default)s)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Maximum candidate paths (default %(default)s)",
    )
    parser.add_argument(
        "--outline",
        action="store_true",
        help="List declaration names and line ranges for a known file",
    )
    parser.add_argument(
        "--brief",
        action="store_true",
        help="Show a few unambiguous Python declarations from an issue. Use - to read issue text from stdin.",
    )
    args = parser.parse_args()
    try:
        if args.brief:
            from issue_brief import brief

            if not args.root.is_dir() or args.outline or not args.query:
                parser.error("--brief needs a directory and an issue or -")
            text = sys.stdin.read() if args.query == "-" else args.query
            hints = brief(args.root, text, min(args.chars, 320))
            if hints:
                print(hints)
            return
        print(
            route(
                args.root, args.query, args.chars, args.limit, show_outline=args.outline
            )
        )
    except (ValueError, OSError, SyntaxError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
