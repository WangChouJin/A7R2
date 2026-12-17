#!/usr/bin/env python3
"""Identify opaque firmware binaries by signatures, header bytes, and entropy."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

MAGICS = (
    (b"\x7fELF", "ELF"),
    (b"MZ", "PE"),
    (b"\x1f\x8b\x08", "gzip"),
    (b"\xfd7zXZ\x00", "xz"),
    (b"\x5d\x00\x00\x00", "lzma"),
    (b"\x04\x22\x4d\x18", "lz4"),
    (b"\x28\xb5\x2f\xfd", "zstd"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\x27\x05\x19\x56", "u-boot legacy image"),
    (b"ANDROID!", "android boot image"),
    (b"cramfs", "cramfs"),
    (b"hsqs", "squashfs-le"),
    (b"sqsh", "squashfs-be"),
    (b"\x89UFU\r\n\x1a\n", "sony DAT"),
    (b"UDTRFIRM", "sony FDAT"),
    (b"TPZL", "sony TPZL"),
    (b"\x53\xef", "ext filesystem magic at +1080"),
)


def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def identify(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    signatures = [name for magic, name in MAGICS if data.startswith(magic)]
    if len(data) >= 1082 and data[1080:1082] == b"\x53\xef":
        signatures.append("ext filesystem magic at +1080")
    if b"\x27\x05\x19\x56" in data[:64]:
        signatures.append("u-boot magic in first 64 bytes")
    if len(data) >= 0x30 and data[0x24:0x28] in {b"\x18\x28\x6f\x01", b"\x18\x28\x6f\x01"}:
        signatures.append("possible ARM zImage magic")
    return {
        "path": str(path),
        "size": len(data),
        "signatures": signatures,
        "entropy": round(entropy(data[: 1024 * 1024]), 6),
        "first_64_hex": data[:64].hex(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = [identify(path) for path in args.files]
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
