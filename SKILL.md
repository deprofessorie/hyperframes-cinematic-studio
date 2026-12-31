---
name: hyperframes-cinematic-studio
description: Use when building multi-minute cinematic animated videos, explainers, or documentaries with HyperFrames/HTML+GSAP without Premiere Pro or After Effects, or when facing PowerPoint-slideshow quality, AI-slop templates, 20-minute render loops, GSAP flicker, SVG pivot bugs, or broken Bangla/complex-script typography.
---

# HyperFrames Cinematic Studio

## Overview

Turn HTML + CSS + SVG + GSAP into 1080p studio-grade animated videos without Premiere Pro or After Effects. Combine **persistent style memory**, **modular micro-scenes**, **real 3D/cutout/VFX assets**, **0-second live 60 FPS preview**, **multimodal vision + GSAP/SVG hygiene gates**, and **2-pass EBU R128 delivery**.

**REQUIRED SUB-SKILL:** Use `hyperframes` and `hyperframes-cli` for project scaffolding, `check`, `snapshot`, `preview`, and `render`.

## When to Use

- Multi-minute explainers, documentaries, or motion-graphics films in HTML/HyperFrames
- Output looks like a static PowerPoint slideshow or generic "AI slop" (purple gradient cards, neon clutter, robotic linear motion)
- Every small CSS/timing tweak triggers a 20-minute full MP4 re-render
- GSAP elements flash at `t=0`, jump before their cue, or SVG rotations pivot off-center
- Complex scripts (e.g., Bangla juktakkhor/conjuncts) render with broken ligatures or clipped captions

**When NOT to use:** Quick 5-second social clips or simple single-card overlays (use `hyperframes` directly).

## The 6-Stage Studio Pipeline

| Stage | Goal | Gate / Command |
|---|---|---|
| **0. Persistent Style Memory** | Lock fonts, hex palette, and negative rules (`no clutter`, `no purple gradients`) across sessions | `npx hyperframes memory --json` / `SPEC.md` |
| **1. Real Assets & 3D Prep** | Replace flat AI placeholders with real 3D, clean cutouts, upscaled assets, and VFX | Blender MCP, `RemBG`, `Real-ESRGAN` (4x), `EffectCraft` |
| **2. Micro-Scene & Subagent Split** | Split long films into `45-60s` sub-compositions (`< 200-300` lines each); dispatch parallel roles (`Audio`, `Sync`, `Color`, `Layout`, `Motion`, `SVG`) | One scene per file in `compositions/scene_XX.html` |
| **3. Zero-Wait Live Preview** | Iterate at `30-60 FPS` in Chrome with synced VO + BGM + SFX (`0s` render wait) | `npx hyperframes preview --background` |
| **4. Vision, Hygiene & Safe-Zone Gate** | Fix GSAP/SVG/easing bugs, inspect frames + audio sync, verify HarfBuzz typography & `y <= 920px` safe zone | `py scripts/audit_gsap_svg.py <dir> --fix` + `npx hyperframes snapshot --review` |
| **5. 2-Pass EBU R128 Delivery** | Export `1920x1080` 30 FPS CFR `yuv420p` with `-14.0 LUFS` / `-1.0 dBTP` audio | `py scripts/render_delivery_1080p.py <dir> -o final.mp4` |

## Non-Negotiable Technical Rules

### 1. Anti-AI-Slop & Editorial Taste ("Quiet by Design")
- **No AI Slop:** Never use generic purple-gradient cards-inside-cards, cluttered neon badges, or repetitive template boxes. Use editorial typography, generous whitespace, 60-30-10 color hierarchy, and clean grid alignment.
- **No AI Giveaways:** Audit and erase garbled text, extra fingers, watermarks, or low-res pixelation (upscale with `Real-ESRGAN`, cut out subjects cleanly with `RemBG`, build real 3D depth with Blender MCP, add glow/motion blur/light sweeps via `EffectCraft` or CSS/SVG).
- **Real Motion Physics:** Never leave motion tweens on robotic `ease: "none"` / `"linear"`. Use physical easing (`power4.inOut`, `power3.out`, `back.out`, spring/elastic) for acceleration, deceleration, and settle. (Annotate `// linear-ok` only for continuous progress bars/marquees.)
- **Motion Primitives:** Reuse proven kinetic-type, data-chart, HUD-reticle, SVG-morph, counter, and lower-third patterns from `hyperframes-registry` before hand-rolling.

### 2. Modular Micro-Scenes & Persistent Memory
- **Hard limit:** Keep each scene composition under ~200-300 lines and `45-60s` duration. Never build a `10,000+` line monolith.
- **Root `index.html`:** Holds only scene host mounts, global CSS variables, and `<audio>` tracks (`id` required on every `<audio>`).
- **Memory:** Record approved font families, hex palette, and blocked anti-patterns in `npx hyperframes memory add "..."` so new scenes and chats never drift.

### 3. GSAP & SVG Hygiene (Zero Flicker / Pivot Bugs)
Run `py scripts/audit_gsap_svg.py <project_dir> --fix` before previewing or rendering:
- **Always set `immediateRender: false`** on `.from()` and `.fromTo()` tweens inside GSAP timelines so elements do not snap to their start state before their cue.
- **Never use `px` in SVG `transformOrigin`** (e.g., `transformOrigin: "50px 50px"`). Use percentage/keywords (`"50% 50%"`, `"center center"`) or `svgOrigin: "x y"`.
- **Never** use `Date.now()`, unseeded `Math.random()`, `repeat: -1`, `play()`/`pause()`, CSS `transform` on GSAP-animated elements, or tween `display`/`visibility`/`autoAlpha` on `.clip` elements.

### 4. Multimodal Vision, Typography & Safe Zones
- **Bundled Fonts Only:** Bundle `Noto Sans Bengali` / `Anek Bangla` (or target script font) locally in `assets/fonts/` and load via `@font-face` so HarfBuzz shapes juktakkhor (conjunct ligatures) cleanly.
- **Caption Safe Zone (`1920x1080`):** Keep all captions and lower-thirds at `y <= 920px` (minimum `160px` bottom safe margin) and within the 80% title-safe / 90% action-safe box.
- **Vision + Audio Self-Audit:** Run `npx hyperframes snapshot --review` (or inspect extracted PNG frames + audio transcript/timing) to verify `0 overlaps`, `0 clipped text`, `0 broken ligatures`, and tight A/V sync before rendering.

### 5. Broadcast Audio & 2-Pass Delivery
- **Ducking:** Duck BGM under Voiceover; sync SFX to visual beats.
- **2-Pass EBU R128 Normalization:** Use `scripts/render_delivery_1080p.py` to normalize final audio to **-14.0 LUFS** (target `-14.2 LUFS`), True Peak **<= -1.0 dBTP**, **AAC-LC 320 kbps**, paired with **1920x1080 30 FPS CFR `yuv420p`**.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Generic purple gradient cards / neon AI-slop UI | Apply "Quiet by design" editorial spacing, 60-30-10 palette, and `hyperframes memory` |
| Robotic linear animations (`ease: "none"`) | Use `power4.inOut`, `power3.out`, or elastic/spring curves (`// linear-ok` for progress bars) |
| Tweaking CSS and running full 20-min MP4 render | Use `npx hyperframes preview --background` for 0s live Chrome feedback |
| Writing a single 10-minute HTML file | Split into `compositions/scene_01.html` .. `scene_XX.html` (`45-60s` each) |
| GSAP `.from()` flashes element at `t=0` | Add `immediateRender: false` (automated by `scripts/audit_gsap_svg.py --fix`) |
| SVG element rotates around top-left corner | Use `svgOrigin: "cx cy"` or percentage `transformOrigin: "50% 50%"` |
| Bangla juktakkhor renders as disconnected glyphs | Bundle `Noto Sans Bengali` / `Anek Bangla` in `assets/fonts/` with `@font-face` |
| Captions cut off or overlapping | Enforce `y <= 920px` and visually audit with `npx hyperframes snapshot --review` |
| Audio too quiet or clipping on YouTube | Run 2-pass `loudnorm` via `scripts/render_delivery_1080p.py` |
