"""Declaration ranges for optional non-Python readers and Python navigation."""

import ast

LANGUAGES = {
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".go": "go",
    ".rs": "rust",
}
KINDS = {
    "function_declaration",
    "class_declaration",
    "method_definition",
    "method_declaration",
    "function_item",
    "struct_item",
    "enum_item",
    "interface_declaration",
    "type_alias_declaration",
    "variable_declarator",
    "type_spec",
}


def declarations(path, text):
    suffix = path.suffix.lower()
    if suffix in {".py", ".pyi"}:
        for node in ast.parse(text).body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
                yield node.name, start, node.end_lineno
        return
    if suffix not in LANGUAGES:
        raise ValueError(
            "Unsupported format for structural reading. Use context-meter --match."
        )
    try:
        from ast_grep_py import SgRoot
    except ImportError as exc:
        raise ValueError("Install pym-context[syntax] for this source format.") from exc

    tree = SgRoot(text, LANGUAGES[suffix]).root()
    if tree.find(kind="ERROR") is not None:
        raise ValueError("Parser reported an error. Inspect the raw file.")
    stack = [tree]
    while stack:
        node = stack.pop()
        stack.extend(reversed(node.named_children()))
        if node.kind() not in KINDS or node.field("name") is None:
            continue
        name = node.field("name").text()
        while node.parent() and node.parent().kind() in {
            "export_statement",
            "lexical_declaration",
            "variable_declaration",
            "type_declaration",
        }:
            node = node.parent()
        span = node.range()
        yield name, span.start.line, span.end.line + 1


def outline(path, text, budget):
    rows = []
    used = 0
    for name, start, stop in declarations(path, text):
        row = f"{start + 1}-{stop} {name}"
        if used + len(row) + 1 > budget:
            rows.append("More declarations omitted. Increase --chars.")
            break
        rows.append(row)
        used += len(row) + 1
    if not rows:
        raise ValueError("No supported declarations found. Read the file directly.")
    return f"{path} (outline only)\n" + "\n".join(rows)
