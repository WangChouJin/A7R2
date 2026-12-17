#!/usr/bin/env python3
"""Locate likely MIPS32 function prologues in an opaque codec image."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--endian", choices=("big", "little"), default="big")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--min-offset", type=lambda value: int(value, 0), default=0)
    args = parser.parse_args()

    data = args.binary.read_bytes()
    order = ">" if args.endian == "big" else "<"
    found: list[int] = []
    for offset in range(args.min_offset - args.min_offset % 4, len(data) - 3, 4):
        word = struct.unpack_from(order + "I", data, offset)[0]
        opcode = word >> 26
        source = (word >> 21) & 0x1F
        target = (word >> 16) & 0x1F
        immediate = word & 0xFFFF
        if opcode == 0x09 and source == 29 and target == 29 and immediate & 0x8000:
            found.append(offset)
            if len(found) >= args.limit:
                break

    for offset in found:
        word = struct.unpack_from(order + "I", data, offset)[0]
        print(f"0x{offset:08x}  0x{word:08x}")
    print(f"candidates={len(found)} endian={args.endian}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
