"""Exercise exact reads, repeated reads and unittest log handling in isolation."""

import importlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import tiktoken

from context_check import compact
from hybrid import retrieve
from meter import chunks, source
from selection_state import SelectionState


def run():
    encode = tiktoken.get_encoding("o200k_base").encode_ordinary
    rows = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        state = SelectionState(root, "bench", cache=root)
        try:
            for module, name in [
                ("statistics", "mean"),
                ("textwrap", "fill"),
                ("ast", "parse"),
                ("difflib", "SequenceMatcher"),
                ("shutil", "copytree"),
            ]:
                path = root / (module + ".py")
                shutil.copy(importlib.import_module(module).__file__, path)
                row = {}
                for mode in ["full", "original", "definition", "focused"]:
                    start = time.perf_counter()
                    ((p, text, spans),) = retrieve(root, name, 1, mode)
                    block = p.name + "\n" + chunks(text, spans)
                    if mode == "definition":
                        assert block == path.name + "\n" + source(
                            text, [name], deps=False
                        )
                        row["locate"] = len(
                            encode(
                                "\n".join(
                                    f"{p.name}:{start + 1}-{stop}"
                                    for start, stop in sorted(spans)
                                )
                            )
                        )
                        block += "\nDefinition only. Check callers and use --mode focused for local dependencies."
                    row[mode] = len(encode(block))
                    row[mode + "_ms"] = round((time.perf_counter() - start) * 1000, 2)
                assert block == path.name + "\n" + source(text, [name])
                first, key = state.render(path.name, block)
                assert first == block
                state.record([key])
                row["repeat"] = len(encode(state.render(path.name, block)[0]))
                rows[module] = row
                path.unlink()
        finally:
            state.close()
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "-v"], capture_output=True, check=True
    )
    log = proc.stderr
    summary = compact(log, 0)
    assert b"OK" in summary and compact(log, 1) == log
    return {
        "selection": rows,
        "tests": [len(encode(s.decode())) for s in (log, summary)],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
