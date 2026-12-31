#!/usr/bin/env python3
"""Unit tests for audit_gsap_svg.py and render_delivery_1080p.py."""

import tempfile
import unittest
from pathlib import Path

from audit_gsap_svg import audit_file
from check_deps import check_all, parse_semver
from render_delivery_1080p import build_pass2_cmd, parse_loudnorm_stats


class TestAuditGsapSvg(unittest.TestCase):
    def test_adds_immediate_render_false_single_and_multiline(self) -> None:
        sample = """
<script>
const tl = gsap.timeline({ paused: true });
tl.from("#title", { opacity: 0, y: 20, duration: 0.6 });
tl.fromTo("#card", { scale: 0.9 }, {
  scale: 1,
  duration: 0.5
});
tl.from("#ok", { immediateRender: false, opacity: 0 });
</script>
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "scene_01.html"
            p.write_text(sample, encoding="utf-8")
            issues = audit_file(p, fix=True)
            self.assertEqual(len([i for i in issues if i.fixed]), 2)
            # Re-running must find zero remaining issues
            remaining = audit_file(p, fix=False)
            self.assertEqual(remaining, [])

    def test_converts_px_transform_origin_to_svg_origin(self) -> None:
        sample = '<script>gsap.to("#gear", { rotation: 360, transformOrigin: "50px 50px" });</script>'
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "scene_02.html"
            p.write_text(sample, encoding="utf-8")
            audit_file(p, fix=True)
            content = p.read_text(encoding="utf-8")
            self.assertIn('svgOrigin: "50 50"', content)
            self.assertEqual(audit_file(p, fix=False), [])

    def test_flags_determinism_violations(self) -> None:
        sample = "<script>const r = Math.random(); const t = Date.now();</script>"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.js"
            p.write_text(sample, encoding="utf-8")
            issues = audit_file(p, fix=False)
            self.assertEqual(len(issues), 2)

    def test_flags_robotic_linear_ease_unless_opted_out(self) -> None:
        sample = """<script>
gsap.to("#a", { x: 100, ease: "none" });
gsap.to("#bar", { scaleX: 1, ease: "none" }); // linear-ok
</script>"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ease.js"
            p.write_text(sample, encoding="utf-8")
            issues = audit_file(p, fix=False)
            self.assertEqual(len(issues), 1)
            self.assertEqual(issues[0].rule, "gsap-linear-ease")


class TestRenderDelivery(unittest.TestCase):
    def test_parse_loudnorm_stats_and_build_pass2(self) -> None:
        stderr = """
[Parsed_loudnorm_0 @ 000001]
{
    "input_i" : "-18.42",
    "input_tp" : "-2.10",
    "input_lra" : "6.50",
    "input_thresh" : "-28.90",
    "target_offset" : "4.42"
}
"""
        stats = parse_loudnorm_stats(stderr)
        self.assertEqual(stats["input_i"], "-18.42")
        cmd = build_pass2_cmd("ffmpeg", Path("in.mp4"), Path("out.mp4"), -14.0, -1.0, 30, stats)
        self.assertIn("yuv420p", cmd)
        self.assertIn("320k", cmd)
        self.assertIn("-fps_mode", cmd)
        self.assertTrue(any("linear=true" in arg for arg in cmd))


class TestCheckDeps(unittest.TestCase):
    def test_parse_semver_and_bundled_font(self) -> None:
        self.assertEqual(parse_semver("v24.24.0"), (24, 24, 0))
        self.assertEqual(parse_semver("v22.19.1"), (22, 19, 1))
        skill_root = Path(__file__).resolve().parent.parent
        statuses = {s.name: s for s in check_all(skill_root)}
        self.assertTrue(statuses["bundled-font-noto-bengali"].ok)


if __name__ == "__main__":
    unittest.main()
