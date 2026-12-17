from __future__ import annotations

import io
import re
import struct
from pathlib import Path

from tools.binary_probe import identify
from tools.binary_scan import DEFAULT_PATTERNS, scan_file
from tools.find_literal_refs import inspect as inspect_literal_refs
from tools.firmware_inventory import parse_partitions
from tools.firmware_manifest import build_manifest, compare
from tools.verify_repack import first_difference
from tools.video_probe import summarize_streams


def test_manifest_detects_changed_file(tmp_path: Path) -> None:
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a.bin").write_bytes(b"same")
    (right / "a.bin").write_bytes(b"same")
    (left / "b.bin").write_bytes(b"left")
    (right / "b.bin").write_bytes(b"right")

    result = compare(build_manifest(left), build_manifest(right))

    assert result["equal"] is False
    assert result["changed"] == ["b.bin"]
    assert result["missing_on_right"] == []
    assert result["only_on_right"] == []


def test_scan_file_reports_real_format_with_context(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"\x00YUV422P10LE\x00High10Sec\x00")
    patterns = {
        name: re.compile(expression.encode("ascii"), re.IGNORECASE)
        for name, expression in DEFAULT_PATTERNS.items()
    }

    hits = scan_file(sample, patterns, limit=10)
    categories = {hit["category"] for hit in hits}

    assert "ten_bit_formats" in categories
    assert "R10" not in categories
    assert all("context" in hit and "offset" in hit for hit in hits)


def test_parse_partitions(tmp_path: Path) -> None:
    partinf = tmp_path / "partinf.conf"
    partinf.write_text(
        "# /dev/nflasha1         6MB(System Group  SYSTEM (Updater)  /dev/nflasha1  )\n"
        "0x00040000,0x00600000,0x00000001,0xFFFFFFFF\n"
        "# /dev/nflasha3        20MB(System Group  SYSTEM (Main)  /dev/nflasha3  )\n"
        "0x01340000,0x01400000,0x00000003,0xFFFFFFFF\n",
        encoding="utf-8",
    )

    partitions = parse_partitions(partinf)

    assert [item["device"] for item in partitions] == ["/dev/nflasha1", "/dev/nflasha3"]
    assert partitions[1]["size_mb"] == "20"
    assert partitions[1]["start"] == "0x01340000"


def test_binary_probe_identifies_arm_entry(tmp_path: Path) -> None:
    sample = tmp_path / "av-cam.bin"
    sample.write_bytes(bytes.fromhex("0a0000ea4f52494c"))

    result = identify(sample)

    assert result["size"] == 8
    assert result["first_64_hex"].startswith("0a0000ea")


def test_first_difference() -> None:
    assert first_difference(io.BytesIO(b"same"), io.BytesIO(b"same")) is None
    assert first_difference(io.BytesIO(b"same"), io.BytesIO(b"sAme")) == 1
    assert first_difference(io.BytesIO(b"abc"), io.BytesIO(b"ab")) == 2


def test_find_literal_refs_arm_ldr() -> None:
    data = bytearray(64)
    data[0:4] = bytes.fromhex("04009fe5")
    data[12:16] = struct.pack("<I", 16)
    data[16:28] = b"TEST_STRING\x00"

    result = inspect_literal_refs(bytes(data), "TEST", search_back=4096, max_hits=5)

    block = result["string_blocks"][0]
    assert block["string_offset"] == 16
    assert block["pointer_offsets"] == [12]
    assert block["code_references"][0]["instruction_offset"] == 0


def test_summarize_ffprobe_streams() -> None:
    probe = {
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
                "profile": "High 10",
                "pix_fmt": "yuv420p10le",
                "width": 1920,
                "height": 1080,
                "avg_frame_rate": "30/1",
            },
            {"codec_type": "audio", "codec_name": "pcm_s16be"},
        ],
        "format": {"format_name": "mpegts"},
    }

    summary = summarize_streams(probe)

    assert summary["video_streams"][0]["pix_fmt"] == "yuv420p10le"
    assert summary["video_streams"][0]["profile"] == "High 10"
    assert summary["audio_streams"][0]["codec_name"] == "pcm_s16be"
