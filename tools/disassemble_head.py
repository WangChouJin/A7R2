#!/usr/bin/env python3
"""Disassemble a small bounded region to confirm an opaque image's ISA."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_ARCH_MIPS, CS_MODE_32, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, CS_MODE_THUMB, Cs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--offset", type=lambda value: int(value, 0), default=0)
    parser.add_argument("--count", type=int, default=16)
    parser.add_argument("--arch", choices=("arm", "thumb", "mips32"), default="arm")
    args = parser.parse_args()

    data = args.file.read_bytes()[args.offset :]
    if args.arch == "mips32":
        engine = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN | CS_MODE_32)
    else:
        mode = CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN
        if args.arch == "thumb":
            mode |= CS_MODE_THUMB
        engine = Cs(CS_ARCH_ARM, mode)
    instructions = [
        {
            "address": f"0x{instruction.address:x}",
            "bytes": instruction.bytes.hex(),
            "mnemonic": instruction.mnemonic,
            "op_str": instruction.op_str,
        }
        for _, instruction in zip(range(args.count), engine.disasm(data, args.offset))
    ]
    print(json.dumps(instructions, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
