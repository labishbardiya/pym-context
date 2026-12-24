"""Summarize local retrieval replays and reject inconsistent evidence."""

import json
import statistics
from pathlib import Path


def table(rows):
    keys = ["full", "original", "balanced", "wide", "adaptive", "owner", "complete"]
    base = sum(r["original"]["tokens"] for r in rows)
    output = [
        "| Mode | Tokens | vs original | All locations | Locations found | Lost tasks¹ | Median ms² |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for key in keys:
        if not all(key in r for r in rows):
            continue
        entries = [r[key] for r in rows]
        if key in {"wide", "adaptive", "owner", "complete", "full"}:
            for r in rows:
                if r[key]["hits"] < r["original"]["hits"]:
                    raise ValueError("Coverage regression")
        total = sum(d["tokens"] for d in entries)
        complete = sum(d["complete"] for d in entries)
        hits = sum(d["hits"] for d in entries)
        anchors = sum(d["anchors"] for d in entries)
        lost = sum(r["original"]["complete"] and not r[key]["complete"] for r in rows)
        ms = statistics.median(d["retrieval_ms"] for d in entries)
        output.append(
            f"| {key} | {total:,} | {100 * (total / base - 1):+.1f}% | {complete}/{len(rows)} | {hits}/{anchors} | {lost} | {ms:.1f} |"
        )
    return "\n".join(output)


if __name__ == "__main__":
    folder = Path(__file__).parent / "results"
    seen = set()
    for cohort, count in [("development", 36), ("validation", 20), ("fresh", 12)]:
        rows = [
            json.loads(line)
            for line in (folder / (cohort + ".jsonl")).read_text().splitlines()
        ]
        ids = {r["id"] for r in rows}
        if len(rows) != count or len(ids) != count or ids & seen:
            raise ValueError("Missing or duplicated tasks")
        seen.update(ids)
        print("## " + cohort.title() + "\n\n" + table(rows) + "\n")
