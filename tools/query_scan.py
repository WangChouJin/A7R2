#!/usr/bin/env python3
"""Query binary-scan JSON reports without dumping full firmware evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--category", action="append", default=[])
    parser.add_argument("--path-contains")
    parser.add_argument("--max-hits", type=int, default=20)
    args = parser.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    categories = set(args.category)
    emitted = 0
    for file_entry in report["files"]:
        path = file_entry["path"]
        if args.path_contains and args.path_contains.lower() not in path.lower():
            continue
        hits = [
            hit
            for hit in file_entry["hits"]
            if not categories or hit["category"] in categories
        ]
        if not hits:
            continue
        print(f"{path} ({len(hits)} matching hits)")
        for hit in hits[: args.max_hits]:
            print(f"  [{hit['category']}] offset={hit['offset']} text={hit['text']!r}")
            print(f"    {hit['context']}")
        emitted += 1

    print(f"files_with_hits={emitted}")
    print("totals=" + json.dumps(report["totals"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
