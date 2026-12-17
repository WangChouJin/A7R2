#!/usr/bin/env python3
"""Probe camera video samples and record reproducible stream/hash evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mts", ".m2ts", ".avi", ".mkv"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def summarize_streams(probe: dict[str, Any]) -> dict[str, Any]:
    video_streams = []
    audio_streams = []
    for stream in probe.get("streams", []):
        kind = stream.get("codec_type")
        if kind == "video":
            video_streams.append(
                {
                    "codec_name": stream.get("codec_name"),
                    "profile": stream.get("profile"),
                    "pix_fmt": stream.get("pix_fmt"),
                    "width": stream.get("width"),
                    "height": stream.get("height"),
                    "r_frame_rate": stream.get("r_frame_rate"),
                    "avg_frame_rate": stream.get("avg_frame_rate"),
                    "bit_rate": stream.get("bit_rate"),
                    "color_range": stream.get("color_range"),
                    "color_space": stream.get("color_space"),
                    "color_transfer": stream.get("color_transfer"),
                    "color_primaries": stream.get("color_primaries"),
                    "nb_frames": stream.get("nb_frames"),
                }
            )
        elif kind == "audio":
            audio_streams.append(
                {
                    "codec_name": stream.get("codec_name"),
                    "sample_rate": stream.get("sample_rate"),
                    "channels": stream.get("channels"),
                    "bit_rate": stream.get("bit_rate"),
                }
            )
    return {
        "video_streams": video_streams,
        "audio_streams": audio_streams,
        "format": probe.get("format", {}),
    }


def probe_file(ffprobe: str, path: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    record: dict[str, Any] = {
        "path": str(path),
        "size": path.stat().st_size,
        "sha256": sha256_file(path),
        "ffprobe_returncode": completed.returncode,
    }
    if completed.returncode != 0:
        record["error"] = completed.stderr.strip()
        return record
    record.update(summarize_streams(json.loads(completed.stdout)))
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--ffprobe", default=shutil.which("ffprobe"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if not args.ffprobe:
        parser.error("ffprobe not found; install FFmpeg or pass --ffprobe")
    files = (
        sorted(
            path
            for path in args.input.rglob("*")
            if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
        )
        if args.input.is_dir()
        else [args.input]
    )
    records = [probe_file(args.ffprobe, path) for path in files]
    result = {
        "input": str(args.input),
        "ffprobe": args.ffprobe,
        "file_count": len(records),
        "files": records,
    }
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if all(record.get("ffprobe_returncode") == 0 for record in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
