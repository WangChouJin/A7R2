#!/usr/bin/env python3
"""Search extracted firmware files for capability indicators with context."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

DEFAULT_PATTERNS = {
    "ten_bit": r"(?:10[ _-]?bit|high[ _-]?10|profile_idc\s*=\s*110)",
    "ten_bit_formats": r"(?:yuv(?:420|422)p10|p010|p210|30bpp|36bpp)",
    "deep_color": r"(?:deep[ _-]?color|color[ _-]?depth)",
    "oversampling": r"(?:over[ _-]?sampl|super[ _-]?sampl|down[ _-]?sampl|scaling|scaler)",
    "video_size": r"(?:1920\s*[x*]\s*1080|3840\s*[x*]\s*2160|qfhd|super[ _-]?35)",
    "chroma": r"(?:4:2:2|4:2:0|yuv422|yuv420)",
}


def context(data: bytes, start: int, end: int, width: int = 72) -> str:
    left = max(0, start - width)
    right = min(len(data), end + width)
    snippet = data[left:right].decode("latin-1", "replace")
    return snippet.replace("\r", "\\r").replace("\n", "\\n").replace("\0", ".")


def scan_file(path: Path, patterns: dict[str, re.Pattern[str]], limit: int) -> list[dict[str, Any]]:
    data = path.read_bytes()
    hits: list[dict[str, Any]] = []
    per_category: dict[str, int] = {}
    for category, pattern in patterns.items():
        for match in pattern.finditer(data):
            count = per_category.get(category, 0)
            if count >= limit:
                break
            per_category[category] = count + 1
            hits.append(
                {
                    "category": category,
                    "offset": match.start(),
                    "text": match.group(0).decode("latin-1", "replace"),
                    "context": context(data, match.start(), match.end()),
                }
            )
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--max-file-size", type=int, default=64 * 1024 * 1024)
    parser.add_argument(
        "--pattern",
        action="append",
        default=[],
        metavar="NAME=REGEX",
        help="add or replace a named ASCII regex (case-insensitive)",
    )
    parser.add_argument(
        "--no-defaults",
        action="store_true",
        help="scan only patterns supplied with --pattern",
    )
    args = parser.parse_args()

    expressions = {} if args.no_defaults else dict(DEFAULT_PATTERNS)
    for custom in args.pattern:
        if "=" not in custom:
            parser.error(f"--pattern must be NAME=REGEX, got {custom!r}")
        name, expression = custom.split("=", 1)
        expressions[name] = expression
    patterns = {
        category: re.compile(expression.encode("ascii"), re.IGNORECASE)
        for category, expression in expressions.items()
    }
    results = []
    totals: dict[str, int] = {category: 0 for category in patterns}
    scanned_files = 0
    skipped_large = 0

    relative_root = args.root if args.root.is_dir() else args.root.parent
    candidates = sorted(args.root.rglob("*")) if args.root.is_dir() else [args.root]
    for path in candidates:
        if not path.is_file():
            continue
        if path.stat().st_size > args.max_file_size:
            skipped_large += 1
            continue
        scanned_files += 1
        hits = scan_file(path, patterns, args.limit)
        if not hits:
            continue
        for hit in hits:
            totals[hit["category"]] += 1
        results.append(
            {
                "path": path.relative_to(relative_root).as_posix(),
                "size": path.stat().st_size,
                "hits": hits,
            }
        )

    result = {
        "root": str(args.root),
        "scanned_files": scanned_files,
        "skipped_large_files": skipped_large,
        "totals": totals,
        "files": results,
    }
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
