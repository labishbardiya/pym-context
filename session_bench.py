import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import tiktoken

enc = tiktoken.get_encoding("o200k_base")
cli = Path(
    shutil.which("context-find")
    or Path(__import__("sys").executable).parent / "context-find"
).resolve()
data = []
with tempfile.TemporaryDirectory() as d:
    root = Path(d) / "src"
    root.mkdir()
    for module, name in [
        ("statistics", "mean"),
        ("textwrap", "fill"),
        ("ast", "parse"),
        ("difflib", "SequenceMatcher"),
        ("shutil", "copytree"),
    ]:
        src = Path(__import__(module).__file__)
        path = root / src.name
        shutil.copy(src, path)

        def run(*flags, name=name, module=module):
            start = time.monotonic()
            out = subprocess.check_output(
                [str(cli), "src", name, "--mode", "full", "--limit", "1", *flags],
                cwd=d,
                env=dict(os.environ, HOME=d),
                text=True,
            )
            data.append(
                {
                    "module": module,
                    "tokens": len(enc.encode_ordinary(out)),
                    "ms": round((time.monotonic() - start) * 1000, 1),
                }
            )
            return out

        a = run("--session", module)
        assert path.name in a, (module, a[:80])
        b = run("--session", module)
        assert "unchanged excerpt" in b
        assert a == run("--session", module, "--refresh")
        with path.open("a") as f:
            f.write("\n# New evidence for the next read\n")
        assert "New evidence" in run("--session", module)
        path.unlink()
Path("session-results.json").write_text(json.dumps(data, indent=2))
print([sum(r["tokens"] for r in data[i::4]) for i in range(4)])
