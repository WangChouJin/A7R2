#!/usr/bin/env python3
"""Print a bounded hex dump with ASCII for opaque firmware headers."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--offset", type=lambda value: int(value, 0), default=0)
    parser.add_argument("--length", type=lambda value: int(value, 0), default=256)
    parser.add_argument("--width", type=int, default=16)
    args = parser.parse_args()

    with args.file.open("rb") as source:
        source.seek(args.offset)
        data = source.read(args.length)
    for index in range(0, len(data), args.width):
        row = data[index : index + args.width]
        hexadecimal = " ".join(f"{value:02x}" for value in row).ljust(args.width * 3 - 1)
        printable = "".join(chr(value) if 0x20 <= value <= 0x7E else "." for value in row)
        print(f"{args.offset + index:08x}  {hexadecimal}  {printable}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
