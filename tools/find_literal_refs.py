#!/usr/bin/env python3
"""Find ARM literal-pool references to strings in an opaque firmware image."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Any

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs
from capstone.arm import ARM_OP_MEM, ARM_REG_PC


def string_start(data: bytes, offset: int) -> int:
    start = offset
    while start > 0 and 0x20 <= data[start - 1] <= 0x7E:
        start -= 1
    return start


def string_end(data: bytes, offset: int) -> int:
    end = offset
    while end < len(data) and 0x20 <= data[end] <= 0x7E:
        end += 1
    return end


def find_all(data: bytes, needle: bytes) -> list[int]:
    offsets: list[int] = []
    start = 0
    while True:
        index = data.find(needle, start)
        if index < 0:
            return offsets
        offsets.append(index)
        start = index + 1


def literal_loads_for_pointer(
    data: bytes, pointer_offset: int, search_back: int, engine: Cs
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    first = max(0, pointer_offset - search_back)
    first -= first % 4
    for instruction_offset in range(first, pointer_offset, 4):
        chunk = data[instruction_offset : instruction_offset + 4]
        for instruction in engine.disasm(chunk, instruction_offset, count=1):
            if not instruction.mnemonic.startswith("ldr"):
                continue
            for operand in instruction.operands:
                if operand.type != ARM_OP_MEM or operand.mem.base != ARM_REG_PC:
                    continue
                target = instruction.address + 8 + operand.mem.disp
                if target == pointer_offset:
                    results.append(
                        {
                            "instruction_offset": instruction_offset,
                            "instruction": f"{instruction.mnemonic} {instruction.op_str}",
                        }
                    )
    return results


def inspect(data: bytes, substring: str, search_back: int, max_hits: int) -> dict[str, Any]:
    needle = substring.encode("ascii")
    starts = sorted({string_start(data, offset) for offset in find_all(data, needle)})
    engine = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    engine.detail = True
    records = []
    for start in starts[:max_hits]:
        end = string_end(data, start)
        text = data[start:end].decode("latin-1", "replace")
        pointer_bytes = struct.pack("<I", start)
        pointer_offsets = find_all(data, pointer_bytes)
        code_references = []
        for pointer_offset in pointer_offsets:
            for load in literal_loads_for_pointer(data, pointer_offset, search_back, engine):
                code_references.append({"pointer_offset": pointer_offset, **load})
        records.append(
            {
                "substring": substring,
                "string_offset": start,
                "string_length": end - start,
                "string": text,
                "pointer_offsets": pointer_offsets,
                "code_references": code_references,
            }
        )
    return {
        "substring": substring,
        "occurrences": len(find_all(data, needle)),
        "string_blocks": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("strings", nargs="+")
    parser.add_argument("--search-back", type=int, default=4096)
    parser.add_argument("--max-hits", type=int, default=20)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    data = args.binary.read_bytes()
    result = [
        inspect(data, substring, args.search_back, args.max_hits)
        for substring in args.strings
    ]
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
