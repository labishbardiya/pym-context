"""Reproducible evidence checks on the running CPython standard library."""

import argparse
import hashlib
import importlib
import inspect
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import meter


def cases():
    for name, symbol, helper in [
        ("textwrap", "fill", "TextWrapper"),
        ("statistics", "mean", "_sum"),
        ("statistics", "median", ""),
        ("statistics", "stdev", "_ss"),
        ("shutil", "copy2", "copyfile"),
        ("shutil", "copy", "copymode"),
        ("inspect", "getsource", "getsourcelines"),
        ("inspect", "getsourcelines", "findsource"),
        ("difflib", "get_close_matches", "SequenceMatcher"),
        ("difflib", "unified_diff", "SequenceMatcher"),
        ("ast", "literal_eval", "parse"),
        ("ast", "get_source_segment", "_splitlines_no_ff"),
    ]:
        mod = importlib.import_module(name)
        raw = inspect.getsource(mod)
        checks = [
            inspect.getsource(getattr(mod, x)).strip() for x in (symbol, helper) if x
        ]
        yield (
            "python",
            name + "." + symbol,
            raw,
            checks,
            lambda s=raw, k=symbol: meter.source(s, [k]),
            lambda s=raw, k=symbol: meter.source(s, [k], False),
            lambda s=raw, k=symbol: meter.search(s, "^def " + k + r"\(", 20),
        )
    for n in (50, 250, 1500):
        ids = {0, n // 3, n - 1}
        records = [
            {
                "id": i,
                "status": "failed" if i in ids else "ok",
                "message": f"job-{i:05d}",
                "elapsed": i % 17,
            }
            for i in range(n)
        ]
        raw = json.dumps(records)
        checks = [records[i] for i in ids]
        yield (
            "json",
            str(n),
            raw,
            checks,
            lambda raw=raw: meter.rows(raw, "status", "failed"),
            None,
            None,
        )
        lines = [
            f"{r['message']} checkout status={r['status']} duration={r['elapsed']}ms"
            for r in records
        ]
        raw = "\n".join(lines)
        yield (
            "logs",
            str(n),
            raw,
            [lines[i] for i in ids],
            lambda raw=raw: meter.search(raw, "status=failed", 2),
            None,
            None,
        )


def worker():
    os.environ.update(
        HEADROOM_OFFLINE="1", LITELLM_LOCAL_MODEL_COST_MAP="True", HF_HUB_OFFLINE="1"
    )
    from headroom import compress

    for line in sys.stdin:
        query, raw = json.loads(line)
        msgs = [
            {"role": "user", "content": query},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {"name": "exec_command", "arguments": "{}"},
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "c1", "content": raw},
        ]
        r = compress(msgs, model="gpt-4o")
        print(json.dumps([r.messages[-1]["content"], r.transforms_applied]), flush=True)


def main():
    import tiktoken

    p = argparse.ArgumentParser()
    p.add_argument("--headroom", help="Python executable with headroom-ai")
    p.add_argument("--rtk", action="store_true")
    p.add_argument("--out", default="report.json")
    a = p.parse_args()
    enc = tiktoken.get_encoding("o200k_base")
    count = lambda s: len(enc.encode_ordinary(s))
    versions = {"python": platform.python_version(), "tiktoken": tiktoken.__version__}
    results = []
    receipts = []
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(
            os.environ,
            HOME=tmp,
            XDG_DATA_HOME=tmp,
            XDG_CONFIG_HOME=tmp,
            XDG_CACHE_HOME=tmp,
            RTK_TELEMETRY_DISABLED="1",
        )
        if a.rtk:
            versions["rtk"] = subprocess.check_output(
                ["rtk", "--version"], env=env, text=True
            ).strip()
        if a.headroom:
            versions["headroom"] = subprocess.check_output(
                [
                    a.headroom,
                    "-c",
                    'from importlib.metadata import version;print(version("headroom-ai"))',
                ],
                text=True,
            ).strip()
            proc = subprocess.Popen(
                [a.headroom, __file__, "worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
                env=env,
            )
        for kind, name, raw, gold, select, single, window in cases():
            before = count(raw)

            def add(
                method,
                out,
                trace=None,
                *,
                kind=kind,
                gold=gold,
                name=name,
                before=before,
                raw=raw,
            ):
                if kind == "json":
                    try:
                        obj = json.loads(
                            out.partition("\n")[2]
                            if out.startswith(f"[{len(gold)} of ")
                            else out
                        )
                    except ValueError:
                        obj = out
                    # Headroom may emit a quoted typed table instead of an array.
                    if isinstance(obj, str):
                        table = set(obj.splitlines())
                        obj = [
                            r for r in gold if ",".join(map(str, r.values())) in table
                        ]
                    ok = isinstance(obj, list) and all(r in obj for r in gold)
                else:
                    ok = all(x in out for x in gold)
                results.append(
                    {
                        "kind": kind,
                        "case": name,
                        "method": method,
                        "before": before,
                        "after": count(out),
                        "passed": ok,
                        "trace": trace,
                        "sha256": hashlib.sha256(raw.encode()).hexdigest(),
                    }
                )

            add("full", raw)
            if single:
                add("window", window())
                add("symbol", single())
            selected = select()
            add("meter", selected)
            receipts.append(count(meter.receipt(selected, meter.digest(selected))))
            if kind == "logs":
                add(
                    "grep",
                    subprocess.check_output(
                        ["grep", "status=failed"], input=raw, text=True
                    ),
                )
            if kind == "json":
                add(
                    "field-filter",
                    json.dumps(
                        [r for r in json.loads(raw) if r["status"] == "failed"],
                        separators=(",", ":"),
                    ),
                )
            if kind == "python":
                add("oracle", "\n".join(gold))

            if a.rtk and kind == "python":
                f = Path(tmp) / "case.py"
                f.write_text(raw)
                for method, args in [
                    ("rtk", []),
                    ("rtk-min", ["-l", "minimal"]),
                    ("rtk-preview", ["-m", "100"]),
                ]:
                    add(
                        method,
                        subprocess.check_output(
                            ["rtk", "read", *args, str(f)], env=env, text=True
                        ),
                    )
            if a.headroom:
                query = (
                    f"Show {name} and its implementation dependencies"
                    if single
                    else "Show every failed checkout job"
                )
                for label, payload in [("headroom", raw), ("meter+headroom", selected)]:
                    proc.stdin.write(json.dumps([query, payload]) + "\n")
                    proc.stdin.flush()
                    add(label, *json.loads(proc.stdout.readline()))
        if a.headroom:
            proc.stdin.close()
            assert proc.wait(timeout=30) == 0
    guide = count(Path(__file__).with_name("AGENTS.md").read_text())
    print("Guide tokens per inclusion", guide)
    Path(a.out).write_text(
        json.dumps(
            {
                "versions": versions,
                "results": results,
                "repeat_tokens": sum(receipts),
                "guide_tokens": guide,
            },
            indent=2,
        )
        + "\n"
    )
    sel = [r for r in results if r["method"] == "meter"]
    print("Repeat receipts", sum(receipts), "vs", sum(r["after"] for r in sel))
    for k, m in sorted({(r["kind"], r["method"]) for r in results}):
        group = [r for r in results if (r["kind"], r["method"]) == (k, m)]
        x, y = [sum(r[key] for r in group) for key in ("before", "after")]
        print(
            k,
            m,
            x,
            y,
            round(100 * (1 - y / x), 1),
            sum(r["passed"] for r in group),
            len(group),
        )
    if len(sel) != 18 or sum(r["after"] for r in sel) > 0.35 * sum(
        r["before"] for r in sel
    ):
        sys.exit("Workload or token budget regression")
    if any(not r["passed"] for r in results if r["method"] in ("meter", "full")):
        sys.exit("Evidence regression")


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        worker()
    else:
        main()
