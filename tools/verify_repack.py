#!/usr/bin/env python3
"""Verify that an unmodified firmware DAT survives an offline repack."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import BinaryIO

from fwtool.sony import dat, fdat

READ_CHUNK = 1024 * 1024


def sha256(source: BinaryIO) -> str:
    digest = hashlib.sha256()
    source.seek(0)
    for chunk in iter(lambda: source.read(READ_CHUNK), b""):
        digest.update(chunk)
    return digest.hexdigest()


def first_difference(left: BinaryIO, right: BinaryIO) -> int | None:
    offset = 0
    left.seek(0)
    right.seek(0)
    while True:
        left_block = left.read(READ_CHUNK)
        right_block = right.read(READ_CHUNK)
        if left_block != right_block:
            common = min(len(left_block), len(right_block))
            for index in range(common):
                if left_block[index] != right_block[index]:
                    return offset + index
            return offset + common
        if not left_block:
            return None
        offset += len(left_block)


def describe(path: Path) -> dict[str, object]:
    with path.open("rb") as source:
        parsed_dat = dat.readDat(source)
        source.seek(0)
        dat_hash = sha256(source)
        crypto_name, decrypted = fdat.decryptFdat(parsed_dat.firmwareData)
        with tempfile.TemporaryFile() as decrypted_file:
            shutil.copyfileobj(decrypted, decrypted_file, length=READ_CHUNK)
            decrypted_file.seek(0)
            parsed_fdat = fdat.readFdat(decrypted_file)
            firmware_hash = sha256(parsed_fdat.firmware)
            filesystem_hash = sha256(parsed_fdat.fs)
        return {
            "path": str(path),
            "size": path.stat().st_size,
            "sha256": dat_hash,
            "crypter": crypto_name,
            "model": f"0x{parsed_fdat.model:08x}",
            "region": parsed_fdat.region,
            "version": parsed_fdat.version,
            "firmware_sha256": firmware_hash,
            "filesystem_sha256": filesystem_hash,
            "normal_usb_descriptors": parsed_dat.normalUsbDescriptors,
            "updater_usb_descriptors": parsed_dat.updaterUsbDescriptors,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("repacked", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    with args.original.open("rb") as left, args.repacked.open("rb") as right:
        difference = first_difference(left, right)
    original = describe(args.original)
    repacked = describe(args.repacked)
    result = {
        "byte_identical": difference is None,
        "first_difference": difference,
        "original": original,
        "repacked": repacked,
        "same_sha256": original["sha256"] == repacked["sha256"],
        "same_model": original["model"] == repacked["model"],
        "same_version": original["version"] == repacked["version"],
    }
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if result["byte_identical"] and result["same_model"] and result["same_version"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
