"""Per-conversation evidence receipts. Only digests and timestamps persist."""

import hashlib
import sqlite3
import time
from pathlib import Path


class SelectionState:
    def __init__(self, root, session, refresh=False, cache=None):
        if not session.strip():
            raise ValueError("Use a unique conversation identifier")
        folder = Path(cache or Path.home() / ".cache" / "context-meter")
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(folder / "selections.sqlite", timeout=4)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS seen (scope TEXT, block TEXT, stamp REAL, PRIMARY KEY(scope,block))"
        )
        self.scope = hashlib.sha256(
            (str(root.resolve()) + "\0" + session).encode()
        ).hexdigest()
        self.db.execute("DELETE FROM seen WHERE stamp<?", (time.time() - 1800,))
        if refresh:
            self.db.execute("DELETE FROM seen WHERE scope=?", (self.scope,))
        self.db.commit()

    def render(self, path, block, *, source=None):
        # A change outside a selection can invalidate imports and class state.
        h = hashlib.sha256()
        for data in (str(path), block, source if source is not None else block):
            value = data.encode()
            h.update(len(value).to_bytes(8, "big"))
            h.update(value)
        key = h.hexdigest()
        seen = self.db.execute(
            "SELECT stamp FROM seen WHERE scope=? AND block=?", (self.scope, key)
        ).fetchone()
        short = f"{path} (unchanged excerpt {key[:12]}, --refresh to recover)"
        if seen and 0 <= time.time() - seen[0] < 1800 and len(short) < len(block):
            return short, None
        return block, key

    def record(self, keys):
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO seen VALUES (?,?,?)",
                [(self.scope, k, time.time()) for k in keys if k],
            )

    def close(self):
        self.db.close()
