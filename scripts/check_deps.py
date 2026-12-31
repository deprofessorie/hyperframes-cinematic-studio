#!/usr/bin/env python3
"""Verify required and optional runtime dependencies for hyperframes-cinematic-studio."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class DepStatus:
    name: str
    required: bool
    ok: bool
    detail: str
    install_hint: str = ""


def parse_semver(version_text: str) -> tuple[int, int, int] | None:
    """Extract (major, minor, patch) from a version string."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", version_text)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def _probe_version(cmd: list[str]) -> str | None:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = (res.stdout or res.stderr).strip()
        return out.splitlines()[0] if out else None
    except Exception:
        return None


def check_all(skill_root: Path) -> list[DepStatus]:
    """Check required and optional dependencies and return their statuses."""
    results: list[DepStatus] = []

    # 1. Python >= 3.10
    py_ver = sys.version_info[:3]
    results.append(DepStatus(
        name="python",
        required=True,
        ok=py_ver >= (3, 10, 0),
        detail=f"{py_ver[0]}.{py_ver[1]}.{py_ver[2]}",
        install_hint="Install Python 3.10+ from https://www.python.org/downloads/",
    ))

    # 2. Node.js >= 22.19.0
    node_bin = shutil.which("node")
    node_out = _probe_version([node_bin, "--version"]) if node_bin else None
    node_ver = parse_semver(node_out or "")
    results.append(DepStatus(
        name="node",
        required=True,
        ok=bool(node_ver and node_ver >= (22, 19, 0)),
        detail=node_out or "missing",
        install_hint="Install Node.js 22.19+ from https://nodejs.org/",
    ))

    # 3. npx
    npx_bin = shutil.which("npx")
    results.append(DepStatus(
        name="npx",
        required=True,
        ok=bool(npx_bin),
        detail=npx_bin or "missing",
        install_hint="Included with Node.js 22.19+",
    ))

    # 4. FFmpeg & FFprobe
    for tool in ("ffmpeg", "ffprobe"):
        t_bin = shutil.which(tool)
        t_out = _probe_version([t_bin, "-version"]) if t_bin else None
        results.append(DepStatus(
            name=tool,
            required=True,
            ok=bool(t_bin and t_out),
            detail=t_out or "missing",
            install_hint=f"Install {tool} and add it to PATH (e.g., winget install Gyan.FFmpeg)",
        ))

    # 5. Bundled Bangla variable font
    font_path = skill_root / "fonts" / "NotoSansBengali-Variable.ttf"
    results.append(DepStatus(
        name="bundled-font-noto-bengali",
        required=True,
        ok=font_path.is_file() and font_path.stat().st_size > 0,
        detail=str(font_path) if font_path.is_file() else "missing",
        install_hint="Ensure fonts/NotoSansBengali-Variable.ttf is present in the skill directory.",
    ))

    # 6. Optional Stage 1 tools
    optional_tools = [
        ("rembg", "pip install \"rembg>=2.0.50\""),
        ("blender", "Install Blender + Blender MCP for 3D scene generation"),
        ("realesrgan-ncnn-vulkan", "Install Real-ESRGAN for 4x frame/asset upscaling"),
        ("effectcraft", "Install storytold/effectcraft for Rust VFX compositing"),
    ]
    for name, hint in optional_tools:
        found = shutil.which(name)
        results.append(DepStatus(
            name=name,
            required=False,
            ok=bool(found),
            detail=found or "not installed (optional)",
            install_hint=hint,
        ))

    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check dependencies for hyperframes-cinematic-studio.")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args(argv)

    skill_root = Path(__file__).resolve().parent.parent
    statuses = check_all(skill_root)
    missing_required = [s for s in statuses if s.required and not s.ok]

    if args.json:
        print(json.dumps({
            "ok": len(missing_required) == 0,
            "dependencies": [asdict(s) for s in statuses],
        }, indent=2))
    else:
        for s in statuses:
            tag = "OK" if s.ok else ("MISSING" if s.required else "OPT-MISSING")
            req = "required" if s.required else "optional"
            print(f"[{tag}] {s.name} ({req}): {s.detail}")
            if not s.ok and s.install_hint:
                print(f"       -> {s.install_hint}")

    return 0 if not missing_required else 1


if __name__ == "__main__":
    raise SystemExit(main())
