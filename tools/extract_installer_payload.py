#!/usr/bin/env python3
"""Extract the Sony DAT payload embedded in a PackmanExtractor executable."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import BinaryIO

from fwtool.io import FilePart
from fwtool.sony import dat

MAGIC = b"\x89UFU\r\n\x1a\n"
COPY_CHUNK = 1024 * 1024


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(COPY_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_magic_offsets(source: BinaryIO) -> list[int]:
    offsets: list[int] = []
    overlap = len(MAGIC) - 1
    absolute = 0
    tail = b""
    source.seek(0)
    while True:
        block = source.read(COPY_CHUNK)
        if not block:
            return offsets
        searchable = tail + block
        cursor = 0
        while True:
            index = searchable.find(MAGIC, cursor)
            if index < 0:
                break
            offsets.append(absolute - len(tail) + index)
            cursor = index + 1
        tail = searchable[-overlap:]
        absolute += len(block)


def copy_exact(source: BinaryIO, destination: BinaryIO, offset: int, size: int) -> None:
    source.seek(offset)
    remaining = size
    while remaining:
        block = source.read(min(COPY_CHUNK, remaining))
        if not block:
            raise ValueError("Unexpected end of installer")
        destination.write(block)
        remaining -= len(block)


def extract(installer: Path, output: Path) -> dict[str, object]:
    attempts: list[dict[str, object]] = []
    with installer.open("rb") as source:
        offsets = find_magic_offsets(source)
        for offset in offsets:
            view = FilePart(source, offset, -1)
            try:
                chunks, payload_size = dat.readChunks(view)
                candidate = FilePart(source, offset, payload_size)
                dat.readDat(candidate)
            except Exception as error:
                attempts.append({"offset": offset, "error": str(error)})
                continue

            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("wb") as destination:
                copy_exact(source, destination, offset, payload_size)

    if not output.exists():
        raise RuntimeError(f"No valid DAT payload found; attempts={json.dumps(attempts)}")

    with output.open("rb") as candidate:
        parsed = dat.readDat(candidate)

    return {
        "installer": str(installer),
        "installer_sha256": sha256(installer),
        "dat": str(output),
        "dat_sha256": sha256(output),
        "dat_size": output.stat().st_size,
        "is_lens": parsed.isLens,
        "normal_usb_descriptors": parsed.normalUsbDescriptors,
        "updater_usb_descriptors": parsed.updaterUsbDescriptors,
        "found_magic_offsets": offsets,
        "failed_attempts": attempts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    result = extract(args.installer, args.output)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.metadata:
        args.metadata.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
