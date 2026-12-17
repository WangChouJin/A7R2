#!/usr/bin/env python3
"""Create deterministic file manifests and compare two extracted trees."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

READ_CHUNK = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(READ_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(root: Path) -> dict[str, Any]:
    files: dict[str, dict[str, Any]] = {}
    symlinks: dict[str, str] = {}
    for current, directories, filenames in os.walk(root, followlinks=False):
        directories.sort()
        filenames.sort()
        current_path = Path(current)
        for directory in list(directories):
            candidate = current_path / directory
            if candidate.is_symlink():
                symlinks[candidate.relative_to(root).as_posix()] = os.readlink(candidate)
                directories.remove(directory)
        for filename in filenames:
            candidate = current_path / filename
            relative = candidate.relative_to(root).as_posix()
            if candidate.is_symlink():
                symlinks[relative] = os.readlink(candidate)
            else:
                files[relative] = {
                    "size": candidate.stat().st_size,
                    "sha256": sha256_file(candidate),
                }
    return {
        "root": str(root),
        "file_count": len(files),
        "total_size": sum(item["size"] for item in files.values()),
        "files": files,
        "symlinks": symlinks,
    }


def compare(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    left_files = left["files"]
    right_files = right["files"]
    left_names = set(left_files)
    right_names = set(right_files)
    changed = sorted(
        name
        for name in left_names & right_names
        if left_files[name]["sha256"] != right_files[name]["sha256"]
        or left_files[name]["size"] != right_files[name]["size"]
    )
    return {
        "equal": not (left_names ^ right_names) and not changed and left["symlinks"] == right["symlinks"],
        "missing_on_right": sorted(left_names - right_names),
        "only_on_right": sorted(right_names - left_names),
        "changed": changed,
        "symlinks_equal": left["symlinks"] == right["symlinks"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    manifest = build_manifest(args.tree)
    result: dict[str, Any] = {"manifest": manifest}
    if args.compare:
        comparison = compare(manifest, build_manifest(args.compare))
        result["comparison"] = comparison
        exit_code = 0 if comparison["equal"] else 1
    else:
        exit_code = 0

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
