"""Share one deterministic discovery policy across retrieval modes."""

import os
from pathlib import Path

SKIP = {"node_modules", "venv", "__pycache__", "build", "dist"}


def _raise(error):
    raise error


def python_files(root):
    if root.is_symlink():
        raise ValueError("Use the real source directory")
    paths = []
    for directory, dirs, files in os.walk(root, onerror=_raise, followlinks=False):
        folder = Path(directory)
        dirs[:] = [
            name for name in dirs if not name.startswith(".") and name not in SKIP
        ]
        for name in files:
            if not name.endswith(".py") or name.startswith("."):
                continue
            path = folder / name
            if path.is_symlink() or not path.is_file():
                continue
            if path.stat().st_size <= 2_000_000:
                paths.append(path)
    return sorted(paths)
