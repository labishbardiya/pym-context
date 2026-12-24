"""Copy outside the checkout to compare installed versions with the same files."""

import contextlib
import io
import statistics
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from adaptive import route
from meter import source


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for i in range(60):
            (root / f"unit{i:03}.py").write_text(
                "def common(): return 1\n" if i < 5 else "def unrelated(): return 2\n"
            )
        for k in range(10):
            cache = root / "node_modules" / str(k)
            cache.mkdir(parents=True)
            for i in range(50):
                (cache / f"ignore{i}.py").write_text("def common(): pass")
        samples = []
        with contextlib.redirect_stderr(io.StringIO()):
            for i in range(12):
                start = time.monotonic()
                out = route(root, "common")
                samples.append((time.monotonic() - start) * 1000)
                assert "Multiple definitions" in out and "ignore" not in out
            with patch.object(
                Path, "read_text", autospec=True, side_effect=Path.read_text
            ) as reader:
                route(root, "common")
        print(
            "reads",
            reader.call_count,
            "median_ms",
            round(statistics.median(samples), 2),
        )
        result = source(
            "class C:\n    def f(self): return self.helper()\n    def helper(self): return 1\n",
            ["C.f"],
        )
        print("sibling method present", "def helper" in result)


if __name__ == "__main__":
    main()
