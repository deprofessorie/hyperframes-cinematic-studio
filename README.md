# HyperFrames Cinematic Studio

> Build 1080p broadcast-grade animated explainers, documentaries, and motion-graphics films using HTML, CSS, SVG, and GSAP — without Premiere Pro or After Effects.

**HyperFrames Cinematic Studio** is an AI-agent skill and automation toolkit that replaces monolithic HTML files, 20-minute render-wait loops, generic "AI slop" templates, and silent GSAP/SVG bugs with a structured **6-stage studio pipeline**.

---

## Why This Exists

Generating multi-minute animated videos with AI agents in HTML/HyperFrames commonly fails in five ways:

| Failure Mode | Symptom | Studio Fix |
|---|---|---|
| **Monolithic HTML** | 10,000+ line single file degrades into a static PowerPoint slideshow | Split into `45–60s` micro-scenes (`< 200–300` lines each) with parallel subagents |
| **Render-Wait Bottleneck** | Every tiny CSS or timing tweak costs a 20–25 min full MP4 re-render | Real-time `30–60 FPS` live preview in Chrome (`0s` wait) |
| **Hidden GSAP & SVG Bugs** | Elements flash at `t=0`, SVG pivots break, robotic linear easing | Automated AST/regex hygiene gate (`audit_gsap_svg.py --fix`) |
| **AI-Slop Aesthetics** | Generic purple-gradient cards, neon clutter, garbled AI artifacts | Persistent style memory, "Quiet by design" taste rules, real 3D/cutout/VFX prep |
| **Broken Typography & Audio** | Disconnected Bangla juktakkhor, clipped captions, inconsistent loudness | Local `@font-face` HarfBuzz fonts, `y <= 920px` safe zone, 2-pass EBU R128 (`-14 LUFS`) |

---

## The 6-Stage Studio Pipeline

```mermaid
flowchart LR
    S0["0. Persistent Style Memory"] --> S1["1. 3D, Cutout & VFX Prep"]
    S1 --> S2["2. Micro-Scene & Subagent Split"]
    S2 --> S3["3. Zero-Wait Live Preview"]
    S3 --> S4["4. Vision & GSAP/SVG Gate"]
    S4 --> S5["5. 2-Pass EBU R128 Delivery"]
```

| Stage | Purpose | Tools / Commands |
|---|---|---|
| **0. Persistent Style Memory** | Lock fonts, hex palette, and negative rules (`no clutter`, `no purple gradients`) across sessions | `npx hyperframes memory --json`, `SPEC.md` |
| **1. Real Assets & 3D Prep** | Replace flat AI placeholders with real 3D, clean cutouts, upscaled frames, and VFX | Blender MCP, `RemBG`, `Real-ESRGAN` (4x), `EffectCraft` |
| **2. Micro-Scene & Subagent Split** | Keep each `compositions/scene_XX.html` at `45–60s` and `< 200–300` lines; parallelize across `Audio`, `Sync`, `Color`, `Layout`, `Motion`, `SVG` | `compositions/scene_XX.html` |
| **3. Zero-Wait Live Preview** | Iterate at `30–60 FPS` in Chrome with synced VO, BGM, and SFX | `npx hyperframes preview --background` |
| **4. Vision, Hygiene & Safe-Zone Gate** | Fix GSAP/SVG/easing bugs, inspect `1920x1080` keyframes + audio sync, verify HarfBuzz ligatures & `y <= 920px` safe zone | `py scripts/audit_gsap_svg.py <dir> --fix` + `npx hyperframes snapshot --review` |
| **5. 2-Pass EBU R128 Delivery** | Export `1920x1080` 30 FPS CFR `yuv420p` MP4 with `-14.0 LUFS` / `-1.0 dBTP` `AAC-LC 320 kbps` audio | `py scripts/render_delivery_1080p.py <dir> -o final.mp4` |

---

## Prerequisites & Packed Dependencies

This repository packs:
- **Bundled Font**: `fonts/NotoSansBengali-Variable.ttf` (SIL OFL 1.1, `fonts/OFL.txt`) for HarfBuzz-shaped Bangla juktakkhor rendering without relying on system or CDN fonts.
- **Node/HyperFrames Manifest**: `package.json` (`node >= 22.19.0`, `hyperframes` dependency, npm helper scripts).
- **Python Manifest**: `pyproject.toml` & `requirements.txt` (Python `>= 3.10` stdlib-only for core scripts; optional `[cutout]` extra for `rembg`).
- **FFmpeg & FFprobe**: Required on `PATH` for 2-pass EBU R128 normalization & stream verification.
- *(Optional Stage 1 tools)*: Blender MCP, `rembg`, `Real-ESRGAN`, `EffectCraft`.

Verify your environment at any time with:

```bash
py scripts/check_deps.py
```

---

## Installation

Clone this repository into your agent's skills directory (for example `~/.claude/skills/hyperframes-cinematic-studio`):

```bash
git clone https://github.com/deprofessorie/hyperframes-cinematic-studio.git ~/.claude/skills/hyperframes-cinematic-studio
```

### Multi-Agent Setup (Windows PowerShell Junctions)

To expose the skill across Antigravity, OpenCode, and Hermes from a single canonical copy:

```powershell
$target = "$env:USERPROFILE\.claude\skills\hyperframes-cinematic-studio"
$links = @(
  "$env:USERPROFILE\.gemini\config\skills\hyperframes-cinematic-studio",
  "$env:USERPROFILE\.config\opencode\skills\hyperframes-cinematic-studio",
  "$env:USERPROFILE\.hermes\skills\hyperframes-cinematic-studio",
  "$env:USERPROFILE\.hermes\.agents\skills\hyperframes-cinematic-studio"
)
foreach ($l in $links) {
  New-Item -ItemType Directory -Path (Split-Path -Parent $l) -Force | Out-Null
  if (Test-Path -LiteralPath $l) { Remove-Item -LiteralPath $l -Force }
  New-Item -ItemType Junction -Path $l -Target $target | Out-Null
}
```

---

## Scripts Reference

### 1. `scripts/audit_gsap_svg.py`

Audits `.html`, `.htm`, `.js`, `.mjs`, and `.ts` files for:
- Missing `immediateRender: false` on GSAP `.from()` / `.fromTo()` timeline tweens *(auto-fixable)*
- `px` units in `transformOrigin` on SVG targets → converts to `svgOrigin` *(auto-fixable for numeric `px` pairs)*
- Robotic linear easing (`ease: "none"` / `"linear"`) unless explicitly annotated `// linear-ok`
- HyperFrames determinism violations (`Date.now()`, `Math.random()`, `repeat: -1`, `.play()`/`.pause()`)

```bash
# Audit only (exits non-zero if issues remain)
py scripts/audit_gsap_svg.py path/to/project

# Auto-fix GSAP immediateRender & SVG px origins
py scripts/audit_gsap_svg.py path/to/project --fix

# Machine-readable JSON output
py scripts/audit_gsap_svg.py path/to/project --json
```

### 2. `scripts/render_delivery_1080p.py`

Runs `npx hyperframes check --json`, renders at `delivery` quality, normalizes audio via **2-pass EBU R128 `loudnorm`**, enforces `1920x1080` `30 FPS` CFR `yuv420p`, and verifies the output with `ffprobe`.

```bash
# Full check + render + 2-pass loudnorm delivery
py scripts/render_delivery_1080p.py path/to/project -o final_1080p.mp4

# Normalize an existing raw render
py scripts/render_delivery_1080p.py path/to/project --input raw.mp4 -o final_1080p.mp4
```

Options:
- `--lufs` (default: `-14.0`) — Target integrated loudness in LUFS
- `--tp` (default: `-1.0`) — Target true peak in dBTP
- `--fps` (default: `30`) — Target constant frame rate
- `--skip-check` — Skip `npx hyperframes check --json`

---

## Running Tests

```bash
py -m py_compile scripts/audit_gsap_svg.py scripts/render_delivery_1080p.py scripts/test_scripts.py
py -m unittest discover -s scripts -p "test_*.py" -v
```

---

## Repository Structure

```text
hyperframes-cinematic-studio/
├── SKILL.md                        # Agent skill instructions & rules
├── README.md                       # Project documentation
├── LICENSE                         # MIT License
├── .gitignore
├── package.json                    # Node/HyperFrames dependency manifest
├── pyproject.toml                  # Python package & CLI entry points
├── requirements.txt                # Python dependency notes & optional extras
├── fonts/
│   ├── NotoSansBengali-Variable.ttf # Bundled Bangla variable font (OFL)
│   └── OFL.txt                     # SIL Open Font License
└── scripts/
    ├── check_deps.py               # Required & optional dependency verifier
    ├── audit_gsap_svg.py           # GSAP, SVG & determinism hygiene gate
    ├── render_delivery_1080p.py    # 1080p 30fps CFR + 2-pass EBU R128 render
    └── test_scripts.py             # Unit tests
```

---

## License

MIT — see [LICENSE](LICENSE).
