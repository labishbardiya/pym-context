"""Paired policy evaluation. Cost units are ratios, never provider billing claims."""

import argparse
import json
import statistics
from pathlib import Path


def bill(row, cache, output):
    if not 0 <= cache <= 1 or output < 0:
        raise ValueError("Invalid token weights")
    i, c, o = (row[k] for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
    if not 0 <= c <= i or o < 0:
        raise ValueError("Invalid usage")
    return i - c + cache * c + output * o


def compare(groups, cache=0.1, output=4, *, require_fresh=False):
    base, candidate = groups
    if not base or set(base) != set(candidate):
        raise ValueError("Require matched cases")
    lost = []
    won = []
    for task in sorted(base):
        before = base[task]["grade"]["solved"]
        after = candidate[task]["grade"]["solved"]
        if before and not after:
            lost.append(task)
        if not before and after:
            won.append(task)

    def metrics(group):
        rows = list(group.values())
        n = sum(r["grade"]["solved"] for r in rows)
        seconds = [r["seconds"] + r["grade"]["seconds"] for r in rows]
        return {
            "attempts": len(rows),
            "solved": n,
            "total_tokens": sum(r["input_tokens"] + r["output_tokens"] for r in rows),
            "fresh": sum(r["input_tokens"] - r["cached_input_tokens"] for r in rows),
            "cached": sum(r["cached_input_tokens"] for r in rows),
            "output": sum(r["output_tokens"] for r in rows),
            "shell_calls": sum(r["commands"] for r in rows),
            "mean_seconds": statistics.mean(seconds),
            "median_seconds": statistics.median(seconds),
            "weighted_per_solve": sum(bill(r, cache, output) for r in rows) / n
            if n
            else None,
        }

    a, b = map(metrics, groups)
    shared = [
        task
        for task in base
        if base[task]["grade"]["solved"] and candidate[task]["grade"]["solved"]
    ]

    def fresh_on_shared(group):
        return sum(
            group[t]["input_tokens"] - group[t]["cached_input_tokens"] for t in shared
        )

    fresh_before, fresh_after = fresh_on_shared(base), fresh_on_shared(candidate)
    decision = "hold"
    if (
        not lost
        and a["solved"]
        and b["solved"]
        and b["weighted_per_solve"] < a["weighted_per_solve"]
        and b["mean_seconds"] <= a["mean_seconds"]
        and (
            not require_fresh
            or (b["fresh"] < a["fresh"] and fresh_after < fresh_before)
        )
    ):
        decision = "candidate for replication"
    return {
        "baseline": a,
        "candidate": b,
        "lost": lost,
        "won": won,
        "decision": decision,
        "shared_solves": {
            "count": len(shared),
            "baseline_fresh": fresh_before,
            "candidate_fresh": fresh_after,
        },
        "cache_weight": cache,
        "output_weight": output,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--baseline", default="baseline")
    parser.add_argument("--candidate", default="candidate")
    parser.add_argument("--cache", type=float, default=0.1)
    parser.add_argument("--output", type=float, default=4)
    parser.add_argument(
        "--require-fresh",
        action="store_true",
        help="Also require less fresh input overall and on shared solves",
    )
    args = parser.parse_args()
    groups = json.loads(args.file.read_text())
    if args.baseline == args.candidate or any(
        name not in groups for name in (args.baseline, args.candidate)
    ):
        parser.error("Select two distinct profiles from " + ", ".join(groups))
    print(
        json.dumps(
            compare(
                (groups[args.baseline], groups[args.candidate]),
                args.cache,
                args.output,
                require_fresh=args.require_fresh,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
