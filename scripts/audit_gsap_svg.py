#!/usr/bin/env python3
"""Audit and optionally fix GSAP timeline, SVG transformOrigin, and HyperFrames contract issues."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", ".hyperframes", "dist", "build", "__pycache__"}
TARGET_EXTS = {".html", ".htm", ".js", ".mjs", ".ts"}

GSAP_FROM_RE = re.compile(r"\b(?:gsap|tl|timeline[A-Za-z0-9_]*)\s*\.\s*(fromTo|from)\s*\(")
PX_ORIGIN_RE = re.compile(
    r"""\btransformOrigin\s*:\s*(['"])\s*(-?\d+(?:\.\d+)?)px\s+(-?\d+(?:\.\d+)?)px\s*\1"""
)
ANY_PX_ORIGIN_RE = re.compile(r"""\btransformOrigin\s*:\s*(['"])[^'"]*px[^'"]*\1""")
DETERMINISM_RULES = [
    (re.compile(r"\bDate\.now\s*\("), "Use timeline time instead of Date.now()."),
    (re.compile(r"\bMath\.random\s*\("), "Use a seeded PRNG instead of Math.random()."),
    (re.compile(r"\brepeat\s*:\s*-1\b"), "Infinite repeat: -1 is forbidden; use explicit repeat count."),
    (re.compile(r"\.\s*(?:play|pause)\s*\("), "Never call .play() or .pause() on media/timelines."),
]
LINEAR_EASE_RE = re.compile(r"""\bease\s*:\s*(['"])(?:none|linear)\1""")


@dataclass
class Issue:
    file: str
    line: int
    rule: str
    message: str
    fixed: bool = False


def _skip_string_or_comment(text: str, idx: int) -> int:
    """Return index after string literal or comment starting at idx, or idx if neither."""
    ch = text[idx]
    n = len(text)
    if ch in ("'", '"', "`"):
        quote = ch
        i = idx + 1
        while i < n:
            if text[i] == "\\" and i + 1 < n:
                i += 2
                continue
            if text[i] == quote:
                return i + 1
            i += 1
        return n
    if text.startswith("//", idx):
        nl = text.find("\n", idx)
        return n if nl == -1 else nl + 1
    if text.startswith("/*", idx):
        end = text.find("*/", idx + 2)
        return n if end == -1 else end + 2
    return idx


def _find_matching_brace(text: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    """Find matching closing delimiter from open_idx, ignoring strings and comments."""
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        nxt = _skip_string_or_comment(text, i)
        if nxt != i:
            i = nxt
            continue
        if text[i] == open_ch:
            depth += 1
        elif text[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _split_top_level_args(args_text: str) -> list[tuple[int, int]]:
    """Return (start, end) spans of top-level comma-separated arguments."""
    spans: list[tuple[int, int]] = []
    start = 0
    depth_paren = 0
    depth_brace = 0
    depth_bracket = 0
    i = 0
    n = len(args_text)
    while i < n:
        nxt = _skip_string_or_comment(args_text, i)
        if nxt != i:
            i = nxt
            continue
        ch = args_text[i]
        if ch == "(":
            depth_paren += 1
        elif ch == ")":
            depth_paren -= 1
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace -= 1
        elif ch == "[":
            depth_bracket += 1
        elif ch == "]":
            depth_bracket -= 1
        elif ch == "," and depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
            spans.append((start, i))
            start = i + 1
        i += 1
    if start < n and args_text[start:].strip():
        spans.append((start, n))
    return spans


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def audit_file(path: Path, fix: bool = False) -> list[Issue]:
    """Audit (and optionally fix) a single source file."""
    original = path.read_text(encoding="utf-8")
    text = original
    issues: list[Issue] = []

    # 1. Check GSAP .from() / .fromTo() for immediateRender: false
    insertions: list[tuple[int, str]] = []
    for match in GSAP_FROM_RE.finditer(text):
        method = match.group(1)
        open_paren = match.end() - 1
        close_paren = _find_matching_brace(text, open_paren, "(", ")")
        if close_paren == -1:
            continue
        args_str = text[open_paren + 1 : close_paren]
        spans = _split_top_level_args(args_str)
        vars_idx = 2 if method == "fromTo" else 1
        if len(spans) <= vars_idx:
            continue
        s_start, s_end = spans[vars_idx]
        vars_slice = args_str[s_start:s_end]
        brace_rel = vars_slice.find("{")
        if brace_rel == -1:
            continue
        abs_brace = open_paren + 1 + s_start + brace_rel
        abs_close_brace = _find_matching_brace(text, abs_brace, "{", "}")
        if abs_close_brace == -1:
            continue
        obj_body = text[abs_brace : abs_close_brace + 1]
        if re.search(r"\bimmediateRender\s*:", obj_body):
            continue

        line = _line_number(text, match.start())
        if fix:
            inner = text[abs_brace + 1 : abs_close_brace]
            if "\n" in inner:
                # Preserve indentation of first property or use 2 spaces
                indent_match = re.search(r"\n([ \t]+)\S", inner)
                indent = indent_match.group(1) if indent_match else "  "
                insertions.append((abs_brace + 1, f"\n{indent}immediateRender: false,"))
            else:
                suffix = ", " if inner.strip() else " "
                insertions.append((abs_brace + 1, f" immediateRender: false{suffix}".rstrip() if not inner.strip() else " immediateRender: false,"))
            issues.append(Issue(str(path), line, "gsap-immediate-render", f".{method}() missing immediateRender: false", fixed=True))
        else:
            issues.append(Issue(str(path), line, "gsap-immediate-render", f".{method}() missing immediateRender: false"))

    if fix and insertions:
        for pos, ins in sorted(insertions, key=lambda x: x[0], reverse=True):
            text = text[:pos] + ins + text[pos:]

    # 2. Check SVG transformOrigin using px
    if fix:
        def _replace_px_origin(m: re.Match[str]) -> str:
            quote, x_val, y_val = m.group(1), m.group(2), m.group(3)
            issues.append(
                Issue(
                    str(path),
                    _line_number(text, m.start()),
                    "svg-px-origin",
                    "Converted px transformOrigin to svgOrigin",
                    fixed=True,
                )
            )
            return f"svgOrigin: {quote}{x_val} {y_val}{quote}"

        text = PX_ORIGIN_RE.sub(_replace_px_origin, text)

    for m in ANY_PX_ORIGIN_RE.finditer(text):
        issues.append(
            Issue(
                str(path),
                _line_number(text, m.start()),
                "svg-px-origin",
                "transformOrigin uses px units; use percentages or svgOrigin for SVG targets.",
                fixed=False,
            )
        )

    # 3. HyperFrames determinism & playback rules
    for pattern, msg in DETERMINISM_RULES:
        for m in pattern.finditer(text):
            issues.append(
                Issue(
                    str(path),
                    _line_number(text, m.start()),
                    "hyperframes-contract",
                    msg,
                    fixed=False,
                )
            )

    # 4. Robotic linear easing check (allow opt-out via '// linear-ok' on same line)
    lines = text.splitlines()
    for m in LINEAR_EASE_RE.finditer(text):
        line_no = _line_number(text, m.start())
        line_str = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if "linear-ok" not in line_str:
            issues.append(
                Issue(
                    str(path),
                    line_no,
                    "gsap-linear-ease",
                    "Robotic linear ease detected; use physical easing (e.g. power4.inOut) or annotate '// linear-ok'.",
                    fixed=False,
                )
            )

    if fix and text != original:
        path.write_text(text, encoding="utf-8")

    return issues


def iter_target_files(root: Path) -> list[Path]:
    """Collect target HTML/JS/TS files under root, skipping vendor/build directories."""
    if root.is_file():
        return [root]
    files: list[Path] = []
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in TARGET_EXTS:
            files.append(p)
    return sorted(files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit and fix GSAP/SVG hygiene issues.")
    parser.add_argument("target", type=Path, help="Project directory or file to audit")
    parser.add_argument("--fix", action="store_true", help="Automatically patch fixable issues")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"Error: target not found: {args.target}", file=sys.stderr)
        return 2

    all_issues: list[Issue] = []
    for file_path in iter_target_files(args.target):
        all_issues.extend(audit_file(file_path, fix=args.fix))

    unfixed = [i for i in all_issues if not i.fixed]
    fixed = [i for i in all_issues if i.fixed]

    if args.json:
        print(json.dumps({
            "fixed": [asdict(i) for i in fixed],
            "unfixed": [asdict(i) for i in unfixed],
            "ok": len(unfixed) == 0,
        }, indent=2))
    else:
        for i in fixed:
            print(f"[FIXED] {i.file}:{i.line} ({i.rule}) {i.message}")
        for i in unfixed:
            print(f"[ISSUE] {i.file}:{i.line} ({i.rule}) {i.message}")
        print(f"Summary: {len(fixed)} fixed, {len(unfixed)} remaining.")

    return 0 if not unfixed else 1


if __name__ == "__main__":
    raise SystemExit(main())
