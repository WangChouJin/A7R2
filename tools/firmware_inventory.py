#!/usr/bin/env python3
"""Inventory A7R II partitions and video-related binaries after unpacking."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from elftools.elf.elffile import ELFFile


KEY_BASENAME_PATTERNS = (
    re.compile(r"^av-cam\.bin$"),
    re.compile(r"^vmlinux\.bin$"),
    re.compile(r"^beaune_drv\.ko$"),
    re.compile(r"^sa_(?:avc|spica|frc2|dfdet|defect|smod|star).*\.bin$"),
    re.compile(r"^libupdaterbody\.so$"),
    re.compile(r"^udtrbody\.bin$"),
    re.compile(r"^scenario\.elf$"),
    re.compile(r"^(?:darwin|loader|front).*"),
)

PARTITION_COMMENT_RE = re.compile(
    r"^#\s*(/dev/nflasha\d+)\s+([0-9.]+)MB\((.*)\)\s*$"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def elf_metadata(path: Path, include_sections: bool = False) -> dict[str, Any]:
    with path.open("rb") as source:
        if source.read(4) != b"\x7fELF":
            return {"format": "non-elf"}
        source.seek(0)
        elf = ELFFile(source)
        result: dict[str, Any] = {
            "format": "elf",
            "class": elf.elfclass,
            "data": elf.little_endian and "little" or "big",
            "machine": elf.header.e_machine,
            "type": elf.header.e_type,
            "entry": f"0x{elf.header.e_entry:x}",
            "section_count": elf.num_sections(),
        }
        if include_sections:
            result["sections"] = [
                {
                    "name": section.name,
                    "type": section["sh_type"],
                    "address": f"0x{section['sh_addr']:x}",
                    "offset": int(section["sh_offset"]),
                    "size": int(section["sh_size"]),
                }
                for section in elf.iter_sections()
            ]
        return result


def parse_partitions(path: Path) -> list[dict[str, Any]]:
    partitions: list[dict[str, Any]] = []
    pending_comment: dict[str, str] | None = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        comment_match = PARTITION_COMMENT_RE.match(line)
        if comment_match:
            pending_comment = {
                "device": comment_match.group(1),
                "size_mb": comment_match.group(2),
                "description": comment_match.group(3),
            }
            continue
        value_match = re.match(
            r"^(0x[0-9A-Fa-f]+),(0x[0-9A-Fa-f]+),(0x[0-9A-Fa-f]+),(0x[0-9A-Fa-f]+)\s*$",
            line,
        )
        if not value_match:
            continue
        address, size, kind, flags = (int(group, 16) for group in value_match.groups())
        device = pending_comment["device"] if pending_comment else f"/dev/nflasha{len(partitions) + 1}"
        entry: dict[str, Any] = {
            "device": device,
            "start": f"0x{address:08x}",
            "size": f"0x{size:08x}",
            "type": kind,
            "flags": f"0x{flags:08x}",
        }
        if pending_comment and pending_comment["device"] == entry["device"]:
            entry["size_mb"] = pending_comment["size_mb"]
            entry["description"] = pending_comment["description"]
        partitions.append(entry)
        pending_comment = None
    return partitions


def collect_key_files(root: Path) -> list[dict[str, Any]]:
    matches: list[Path] = []
    for candidate in root.rglob("*"):
        if not candidate.is_file():
            continue
        named_key_file = any(pattern.match(candidate.name) for pattern in KEY_BASENAME_PATTERNS)
        beaune_firmware = "beaune" in candidate.parts and candidate.name in {"ipl.bin", "firmware.bin"}
        if named_key_file or beaune_firmware:
            matches.append(candidate)
    matches.sort(key=lambda path: path.relative_to(root).as_posix())
    records = []
    for path in matches:
        relative = path.relative_to(root).as_posix()
        record = {
            "path": relative,
            "size": path.stat().st_size,
            "sha256": sha256(path),
        }
        record.update(elf_metadata(path, include_sections=path.name in {"av-cam.bin", "beaune_drv.ko"}))
        records.append(record)
    return records


def machine_summary(root: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for candidate in root.rglob("*"):
        if not candidate.is_file():
            continue
        try:
            metadata = elf_metadata(candidate)
        except Exception:
            continue
        if metadata.get("format") == "elf":
            key = f"{metadata['machine']}/{metadata['class']}/{metadata['data']}"
            counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("partinf", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    result = {
        "root": str(args.root),
        "partitions": parse_partitions(args.partinf),
        "elf_summary": machine_summary(args.root),
        "key_files": collect_key_files(args.root),
    }
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
