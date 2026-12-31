#!/usr/bin/env python3
"""Render and 2-pass EBU R128 loudness-normalize a 1080p 30 FPS CFR MP4 delivery."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required tool '{name}' not found on PATH.")
    return path


def parse_loudnorm_stats(stderr_text: str) -> dict[str, str]:
    """Extract the JSON statistics block printed by ffmpeg loudnorm print_format=json."""
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text, flags=re.DOTALL)
    if not matches:
        raise RuntimeError("Could not find loudnorm JSON stats in ffmpeg output.")
    return json.loads(matches[-1])


def probe_media(ffprobe_bin: str, media_path: Path) -> dict:
    """Return ffprobe JSON metadata for streams and format."""
    cmd = [
        ffprobe_bin,
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def has_audio_stream(probe_data: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in probe_data.get("streams", []))


def build_pass1_cmd(ffmpeg_bin: str, input_mp4: Path, lufs: float, tp: float) -> list[str]:
    return [
        ffmpeg_bin, "-y", "-i", str(input_mp4),
        "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json",
        "-f", "null", "-",
    ]


def build_pass2_cmd(
    ffmpeg_bin: str,
    input_mp4: Path,
    output_mp4: Path,
    lufs: float,
    tp: float,
    fps: int,
    stats: dict[str, str],
) -> list[str]:
    af = (
        f"loudnorm=I={lufs}:TP={tp}:LRA=11:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:"
        f"linear=true:print_format=summary"
    )
    return [
        ffmpeg_bin, "-y", "-i", str(input_mp4),
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), "-fps_mode", "cfr",
        "-af", af,
        "-c:a", "aac", "-b:a", "320k",
        "-movflags", "+faststart",
        str(output_mp4),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render 1080p CFR MP4 with 2-pass EBU R128 loudnorm.")
    parser.add_argument("project_dir", type=Path, help="HyperFrames project directory")
    parser.add_argument("-o", "--output", type=Path, default=Path("final_1080p.mp4"), help="Output MP4 path")
    parser.add_argument("--input", type=Path, default=None, help="Existing raw MP4 to normalize (skips hyperframes render)")
    parser.add_argument("--lufs", type=float, default=-14.0, help="Target integrated loudness in LUFS (default: -14.0)")
    parser.add_argument("--tp", type=float, default=-1.0, help="Target true peak in dBTP (default: -1.0)")
    parser.add_argument("--fps", type=int, default=30, help="Target constant frame rate (default: 30)")
    parser.add_argument("--skip-check", action="store_true", help="Skip npx hyperframes check --json")
    args = parser.parse_args(argv)

    try:
        ffmpeg_bin = _require_tool("ffmpeg")
        ffprobe_bin = _require_tool("ffprobe")
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_mp4 = args.input
        if raw_mp4 is None:
            npx_bin = shutil.which("npx")
            if not npx_bin:
                print("Error: 'npx' not found on PATH.", file=sys.stderr)
                return 2
            if not args.skip_check:
                subprocess.run([npx_bin, "hyperframes", "check", "--json"], cwd=args.project_dir, check=True)
            raw_mp4 = Path(tmpdir) / "raw_delivery.mp4"
            subprocess.run(
                [npx_bin, "hyperframes", "render", "--quality", "delivery", "-o", str(raw_mp4)],
                cwd=args.project_dir,
                check=True,
            )

        if not raw_mp4.exists():
            print(f"Error: input MP4 not found: {raw_mp4}", file=sys.stderr)
            return 2

        probe = probe_media(ffprobe_bin, raw_mp4)
        args.output.parent.mkdir(parents=True, exist_ok=True)

        if has_audio_stream(probe):
            p1 = subprocess.run(
                build_pass1_cmd(ffmpeg_bin, raw_mp4, args.lufs, args.tp),
                capture_output=True, text=True, check=True,
            )
            stats = parse_loudnorm_stats(p1.stderr)
            subprocess.run(
                build_pass2_cmd(ffmpeg_bin, raw_mp4, args.output, args.lufs, args.tp, args.fps, stats),
                check=True,
            )
        else:
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-i", str(raw_mp4),
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(args.fps), "-fps_mode", "cfr",
                    "-movflags", "+faststart", str(args.output),
                ],
                check=True,
            )

        final_probe = probe_media(ffprobe_bin, args.output)
        v_streams = [s for s in final_probe["streams"] if s.get("codec_type") == "video"]
        v = v_streams[0]
        print(
            f"Delivery verified: {args.output} | {v.get('width')}x{v.get('height')} "
            f"| {v.get('r_frame_rate')} fps | pix_fmt={v.get('pix_fmt')} "
            f"| duration={final_probe['format'].get('duration')}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
