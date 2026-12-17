#!/usr/bin/env python3
"""Inspect a Sony firmware installer without executing or modifying it."""

from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import struct
from pathlib import Path
from typing import Any

import pefile


SIGNATURES = {
    "zip_local": b"PK\x03\x04",
    "zip_central": b"PK\x01\x02",
    "zip_end": b"PK\x05\x06",
    "cab": b"MSCF",
    "seven_zip": b"7z\xbc\xaf\x27\x1c",
    "rar": b"Rar!\x1a\x07",
    "gzip": b"\x1f\x8b\x08",
    "fdat_udtrfirm": b"UDTRFIRM",
    "dat_ufu": b"\x89UFU\r\n\x1a\n",
    "lzh_lh0": b"-lh0-",
    "lzh_lh5": b"-lh5-",
    "nested_mz": b"MZ",
}

MAX_HITS_PER_SIGNATURE = 32


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_signatures(data: mmap.mmap) -> dict[str, list[int]]:
    results: dict[str, list[int]] = {}
    for name, needle in SIGNATURES.items():
        hits: list[int] = []
        start = 0
        while len(hits) < MAX_HITS_PER_SIGNATURE:
            offset = data.find(needle, start)
            if offset < 0:
                break
            hits.append(offset)
            start = offset + 1
        results[name] = hits
    return results


def read_version_strings(pe: pefile.PE) -> dict[str, str]:
    values: dict[str, str] = {}
    if not hasattr(pe, "FileInfo"):
        return values
    for file_info in pe.FileInfo:
        entries = file_info if isinstance(file_info, list) else [file_info]
        for entry in entries:
            if getattr(entry, "Key", b"") != b"StringFileInfo":
                continue
            for table in getattr(entry, "StringTable", []):
                for key, value in table.entries.items():
                    key_text = key.decode("utf-8", "replace") if isinstance(key, bytes) else str(key)
                    value_text = value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)
                    values[key_text] = value_text
    return values


def list_resources(pe: pefile.PE) -> list[dict[str, Any]]:
    resources: list[dict[str, Any]] = []
    if not hasattr(pe, "DIRECTORY_ENTRY_RESOURCE"):
        return resources

    def walk(entries: Any, path: tuple[str, ...]) -> None:
        for entry in entries:
            entry_id = entry.name.string.decode("utf-8", "replace") if entry.name else str(entry.id)
            current = path + (entry_id,)
            if hasattr(entry, "directory"):
                walk(entry.directory.entries, current)
            elif hasattr(entry, "data"):
                data = entry.data.struct
                resources.append(
                    {
                        "path": "/".join(current),
                        "offset": int(data.OffsetToData),
                        "size": int(data.Size),
                        "codepage": int(data.CodePage),
                    }
                )

    walk(pe.DIRECTORY_ENTRY_RESOURCE.entries, ())
    return resources


def inspect(path: Path) -> dict[str, Any]:
    pe = pefile.PE(str(path), fast_load=False)
    try:
        sections = []
        for section in pe.sections:
            sections.append(
                {
                    "name": section.Name.rstrip(b"\0").decode("ascii", "replace"),
                    "virtual_address": int(section.VirtualAddress),
                    "virtual_size": int(section.Misc_VirtualSize),
                    "raw_offset": int(section.PointerToRawData),
                    "raw_size": int(section.SizeOfRawData),
                    "characteristics": int(section.Characteristics),
                }
            )

        directories = []
        for index, directory in enumerate(pe.OPTIONAL_HEADER.DATA_DIRECTORY):
            if int(directory.VirtualAddress) or int(directory.Size):
                directories.append(
                    {
                        "index": index,
                        "name": pefile.DIRECTORY_ENTRY.get(index, str(index)),
                        "virtual_address": int(directory.VirtualAddress),
                        "size": int(directory.Size),
                    }
                )

        with path.open("rb") as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            signature_hits = find_signatures(data)

        return {
            "path": str(path),
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
            "pe": {
                "machine": f"0x{pe.FILE_HEADER.Machine:04x}",
                "timestamp": int(pe.FILE_HEADER.TimeDateStamp),
                "characteristics": f"0x{pe.FILE_HEADER.Characteristics:04x}",
                "image_base": f"0x{pe.OPTIONAL_HEADER.ImageBase:016x}",
                "entry_point": f"0x{pe.OPTIONAL_HEADER.AddressOfEntryPoint:08x}",
                "subsystem": int(pe.OPTIONAL_HEADER.Subsystem),
                "number_of_sections": int(pe.FILE_HEADER.NumberOfSections),
                "overlay_offset": pe.get_overlay_data_start_offset(),
                "sections": sections,
                "directories": directories,
                "version_strings": read_version_strings(pe),
                "resources": list_resources(pe),
            },
            "signature_hits": signature_hits,
        }
    finally:
        pe.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    result = inspect(args.installer)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
