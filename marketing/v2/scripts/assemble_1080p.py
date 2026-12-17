#!/usr/bin/env python3
"""
Restraint-First 1080p Finishing Compositor & Editorial Typography Engine (v2)
USB-C PD Smart PSU (Rev-B.2) — Product Launch Film
28.0 s (840 frames @ 30 fps) · 1920x1080 · H.264 High CRF 15 · AAC 48 kHz 192 kbps

STRICT ANTI-AI-SLOP DESIGN MANDATE:
  - ZERO rounded pill boxes, ZERO dark-glass cards, ZERO colored dots, ZERO borders.
  - Pure Noto Sans editorial typography placed in natural negative space.
  - Configurable light/dark ink per shot to match exact rendered background luminance.
  - Smooth 0.30 s opacity fade-in with subtle 6 px ease-out upward float, 0.25 s fade-out.

Usage:
  /tmp/kokoro_env/bin/python marketing/v2/scripts/assemble_1080p.py --dry-run-cards
  /tmp/kokoro_env/bin/python marketing/v2/scripts/assemble_1080p.py --dry-run-cards --lookdev-dir marketing/v2/lookdev
  /tmp/kokoro_env/bin/python marketing/v2/scripts/assemble_1080p.py --dry-run-video
  /tmp/kokoro_env/bin/python marketing/v2/scripts/assemble_1080p.py
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
MARKETING_DIR = REPO_ROOT / "marketing"
V2_DIR = MARKETING_DIR / "v2"
RENDERS_DIR = V2_DIR / "renders"
AUDIO_DIR = V2_DIR / "audio"
LOOKDEV_DIR = V2_DIR / "lookdev"
OVERLAY_TMP_DIR = Path("/tmp/usbc_pd_v2_overlays")
PREVIEW_DIR = V2_DIR / "overlays_preview"

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
TOTAL_DURATION = 28.0
TOTAL_FRAMES = 840  # 28.0 s @ 30 fps

# Exact 5-shot schedule from marketing/v2/FILM_TREATMENT.md
SHOTS: list[dict[str, Any]] = [
    {"id": 1, "name": "shot1", "start": 0.0,  "duration": 6.0, "frames": 180},
    {"id": 2, "name": "shot2", "start": 6.0,  "duration": 6.0, "frames": 180},
    {"id": 3, "name": "shot3", "start": 12.0, "duration": 4.5, "frames": 135},
    {"id": 4, "name": "shot4", "start": 16.5, "duration": 7.0, "frames": 210},
    {"id": 5, "name": "shot5", "start": 23.5, "duration": 4.5, "frames": 135},
]

# Ink palettes:
#   "light": crisp architectural off-white (#F5F7FA) with optional ultra-soft wide radial feather
#            (zero box edges, zero card silhouette) for dark slate ESD mat / shaded backgrounds.
#   "dark":  clean Braun/Apple charcoal ink (#181C22) for bright studio wall / pale oak backgrounds.
INK_PALETTES: dict[str, dict[str, Any]] = {
    "light": {
        "title_rgb": (245, 247, 250),      # #F5F7FA
        "sub_rgb": (245, 247, 250),
        "feather_rgb": (16, 20, 26),       # Ultra-soft ambient luminance feather (no hard edge)
        "micro_shadow_rgb": (10, 13, 18),  # Subtle 1.5 px anti-halation support
    },
    "dark": {
        "title_rgb": (24, 28, 34),         # #181C22
        "sub_rgb": (24, 28, 34),
        "feather_rgb": (232, 235, 240),    # Ultra-soft light studio lift (only if feather_alpha > 0)
        "micro_shadow_rgb": (255, 255, 255),
    },
}

# =============================================================================
# PER-SHOT TYPOGRAPHY CONFIGURATION (Tune ink/position after Stage A/B renders)
# =============================================================================
# Adjust `ink` ("light" or "dark"), `x`, `y`, `align`, and `feather_alpha` (0.00–0.22)
# directly against rendered 1080p look-dev stills / shot clips before Stage C mastering.
SHOT_TYPOGRAPHY_CONFIG: dict[int, dict[str, Any]] = {
    1: {
        "shot": 1,
        "title": "USB-C PD Smart PSU",
        "title_size": 40,
        "title_tracking": -0.5,       # Tight, crisp editorial headline tracking (px @ 1080p)
        "subtitle": "Pocket lab power.",
        "subtitle_size": 22,
        "subtitle_opacity": 0.76,
        "subtitle_tracking": 0.2,
        "line_gap": 10,
        "align": "left",
        "x": 96,                      # Upper-left over warm pale oak desk
        "y": 84,
        "ink": "dark",                # Dark charcoal #181C22
        "feather_alpha": 0.0,
        "micro_shadow_alpha": 0.0,
        "start": 3.00,
        "end": 5.60,
        "fade_in": 0.30,
        "fade_out": 0.25,
        "float_px": 6.0,
        "float_dur": 0.35,
    },
    2: {
        "shot": 2,
        "title": "5–20V · Up to 60W",
        "title_size": 36,
        "title_tracking": -0.2,
        "subtitle": None,
        "subtitle_size": 0,
        "subtitle_opacity": 0.0,
        "subtitle_tracking": 0.0,
        "line_gap": 0,
        "align": "right",
        "x": WIDTH - 96,              # Upper-right over matte dark-slate ESD mat (below oak strip)
        "y": 132,
        "ink": "light",               # Crisp off-white #F5F7FA
        "feather_alpha": 0.08,
        "micro_shadow_alpha": 0.18,
        "start": 8.00,
        "end": 11.40,
        "fade_in": 0.30,
        "fade_out": 0.25,
        "float_px": 6.0,
        "float_dur": 0.35,
    },
    3: {
        "shot": 3,
        "title": "0.4 ms e-Fuse",
        "title_size": 36,
        "title_tracking": -0.2,
        "subtitle": None,
        "subtitle_size": 0,
        "subtitle_opacity": 0.0,
        "subtitle_tracking": 0.0,
        "line_gap": 0,
        "align": "left",
        "x": 96,                      # Upper-left over matte dark-slate ESD mat (below oak strip, above PSU)
        "y": 115,
        "ink": "light",               # Crisp off-white #F5F7FA
        "feather_alpha": 0.08,
        "micro_shadow_alpha": 0.18,
        "start": 13.80,
        "end": 16.10,
        "fade_in": 0.30,
        "fade_out": 0.25,
        "float_px": 6.0,
        "float_dur": 0.35,
    },
    4: {
        "shot": 4,
        "title": "Rev-B.2 · Open Hardware",
        "title_size": 34,
        "title_tracking": -0.1,
        "subtitle": None,
        "subtitle_size": 0,
        "subtitle_opacity": 0.0,
        "subtitle_tracking": 0.0,
        "line_gap": 0,
        "align": "left",
        "x": 96,                      # Upper-left over bright studio wall / pale oak, clear of floating lid
        "y": 100,
        "ink": "dark",                # Dark charcoal #181C22
        "feather_alpha": 0.0,
        "micro_shadow_alpha": 0.0,
        "start": 18.60,
        "end": 22.20,
        "fade_in": 0.30,
        "fade_out": 0.25,
        "float_px": 6.0,
        "float_dur": 0.35,
    },
    5: {
        "shot": 5,
        "title": "USB-C PD Smart PSU",
        "title_size": 54,
        "title_tracking": -0.6,
        "subtitle": "5–20V  ·  3A  ·  Rev-B.2  ·  Open Hardware",
        "subtitle_size": 21,
        "subtitle_opacity": 0.78,
        "subtitle_tracking": 2.4,     # Wide refined editorial tracking
        "line_gap": 18,
        "align": "center",
        "x": WIDTH // 2,              # Centered in pristine light-gray architectural backdrop band (y=0..280)
        "y": 102,
        "ink": "dark",                # Dark charcoal #181C22
        "feather_alpha": 0.0,
        "micro_shadow_alpha": 0.0,
        "start": 24.20,
        "end": 27.60,
        "fade_in": 0.30,
        "fade_out": 0.40,             # Graceful 0.4 s fade-out syncing into closing dip
        "float_px": 6.0,
        "float_dur": 0.40,
    },
}


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def measure_tracked_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    tracking_px: float,
) -> tuple[float, float, float]:
    """Measure width, ascent-to-descent height, and top y-offset for custom-tracked text."""
    if not text:
        return 0.0, 0.0, 0.0
    total_w = 0.0
    for idx, ch in enumerate(text):
        adv = draw.textlength(ch, font=font)
        total_w += adv
        if idx < len(text) - 1:
            total_w += tracking_px
    bbox = draw.textbbox((0, 0), text, font=font)
    height = float(bbox[3] - bbox[1])
    top_offset = float(bbox[1])
    return total_w, height, top_offset


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking_px: float,
) -> None:
    """Draw text character-by-character with precise sub-pixel editorial tracking."""
    x, y = pos
    for idx, ch in enumerate(text):
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font)
        if idx < len(text) - 1:
            x += tracking_px


def draw_soft_feather_scrim(
    canvas: Image.Image,
    bbox: tuple[float, float, float, float],
    rgb: tuple[int, int, int],
    alpha_frac: float,
    scale: int,
) -> None:
    """
    Ultra-soft, completely borderless radial luminance feather behind text region.
    NEVER draws a card, pill, rectangle, or visible edge — purely a wide Gaussian cloud
    so light typography remains effortlessly readable over dark textured slate/cable regions.
    """
    if alpha_frac <= 0.001:
        return
    x0, y0, x1, y1 = bbox
    pad_x = 120 * scale
    pad_y = 65 * scale
    scrim = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    a = int(round(max(0.0, min(0.26, alpha_frac)) * 255))
    sd.ellipse(
        (x0 - pad_x, y0 - pad_y, x1 + pad_x, y1 + pad_y),
        fill=(rgb[0], rgb[1], rgb[2], a),
    )
    scrim = scrim.filter(ImageFilter.GaussianBlur(radius=64 * scale))
    canvas.alpha_composite(scrim)


def render_shot_overlay(
    cfg: dict[str, Any],
    out_path: Path,
    ink_override: str | None = None,
) -> Path:
    """Render a 2x supersampled transparent 1920x1080 RGBA overlay PNG with zero boxes/pills."""
    scale = 2
    canvas = Image.new("RGBA", (WIDTH * scale, HEIGHT * scale), (0, 0, 0, 0))
    ink_name = ink_override or cfg["ink"]
    pal = INK_PALETTES[ink_name]

    f_title = load_font(FONT_BOLD, int(round(cfg["title_size"] * scale)))
    t_track = float(cfg["title_tracking"]) * scale
    probe_draw = ImageDraw.Draw(canvas)

    tw, th, t_top = measure_tracked_text(probe_draw, cfg["title"], f_title, t_track)

    has_sub = bool(cfg.get("subtitle"))
    sw = sh = s_top = 0.0
    f_sub = None
    s_track = 0.0
    if has_sub:
        f_sub = load_font(FONT_REG, int(round(cfg["subtitle_size"] * scale)))
        s_track = float(cfg["subtitle_tracking"]) * scale
        sw, sh, s_top = measure_tracked_text(probe_draw, cfg["subtitle"], f_sub, s_track)

    align = cfg["align"]
    ax = float(cfg["x"]) * scale
    ay = float(cfg["y"]) * scale

    if align == "left":
        tx = ax
        sx = ax
    elif align == "right":
        tx = ax - tw
        sx = ax - sw
    else:  # center
        tx = ax - tw * 0.5
        sx = ax - sw * 0.5

    ty = ay - t_top
    sy = ay + th + float(cfg["line_gap"]) * scale - s_top

    # Compute visual bounding box for optional soft feather scrim
    bx0 = min(tx, sx) if has_sub else tx
    bx1 = max(tx + tw, sx + sw) if has_sub else (tx + tw)
    by0 = ay
    by1 = (ay + th + float(cfg["line_gap"]) * scale + sh) if has_sub else (ay + th)

    feather_alpha = float(cfg.get("feather_alpha", 0.0))
    if ink_override == "light" and feather_alpha == 0.0:
        feather_alpha = 0.16
    elif ink_override == "dark" and cfg["ink"] != "dark":
        feather_alpha = 0.0

    draw_soft_feather_scrim(canvas, (bx0, by0, bx1, by1), pal["feather_rgb"], feather_alpha, scale)

    # Optional ultra-subtle micro-shadow (only for light ink over mid-bright edges)
    ms_alpha = float(cfg.get("micro_shadow_alpha", 0.0))
    if ink_override == "light" and ms_alpha == 0.0:
        ms_alpha = 0.22
    elif ink_override == "dark":
        ms_alpha = 0.0

    if ms_alpha > 0.001:
        sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sh_d = ImageDraw.Draw(sh_layer)
        sh_rgb = pal["micro_shadow_rgb"]
        sh_fill = (sh_rgb[0], sh_rgb[1], sh_rgb[2], int(round(ms_alpha * 255)))
        off = 1.5 * scale
        draw_tracked_text(sh_d, (tx, ty + off), cfg["title"], f_title, sh_fill, t_track)
        if has_sub and f_sub is not None:
            sub_sh_fill = (
                sh_rgb[0],
                sh_rgb[1],
                sh_rgb[2],
                int(round(ms_alpha * float(cfg["subtitle_opacity"]) * 255)),
            )
            draw_tracked_text(sh_d, (sx, sy + off), cfg["subtitle"], f_sub, sub_sh_fill, s_track)
        sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=3.5 * scale))
        canvas.alpha_composite(sh_layer)

    # Crisp primary typography layer
    txt_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    t_rgb = pal["title_rgb"]
    draw_tracked_text(td, (tx, ty), cfg["title"], f_title, (t_rgb[0], t_rgb[1], t_rgb[2], 255), t_track)
    if has_sub and f_sub is not None:
        s_rgb = pal["sub_rgb"]
        s_a = int(round(float(cfg["subtitle_opacity"]) * 255))
        draw_tracked_text(td, (sx, sy), cfg["subtitle"], f_sub, (s_rgb[0], s_rgb[1], s_rgb[2], s_a), s_track)

    canvas.alpha_composite(txt_layer)

    out_img = canvas.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, "PNG")
    return out_path


def detect_region_ink(image_path: Path, cfg: dict[str, Any]) -> str:
    """Measure average perceptual luminance behind a shot's text zone to recommend 'dark' or 'light' ink."""
    img = Image.open(image_path).convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
    align = cfg["align"]
    ax = int(cfg["x"])
    ay = int(cfg["y"])
    w_est = max(360, len(cfg["title"]) * int(cfg["title_size"] * 0.62))
    h_est = int(cfg["title_size"] * 1.4 + (cfg["subtitle_size"] * 1.4 if cfg.get("subtitle") else 0))

    if align == "left":
        x0, x1 = max(0, ax - 20), min(WIDTH, ax + w_est + 20)
    elif align == "right":
        x0, x1 = max(0, ax - w_est - 20), min(WIDTH, ax + 20)
    else:
        x0, x1 = max(0, ax - w_est // 2 - 20), min(WIDTH, ax + w_est // 2 + 20)
    y0, y1 = max(0, ay - 16), min(HEIGHT, ay + h_est + 16)

    crop = img.crop((x0, y0, x1, y1))
    pixels = list(crop.getdata())
    if not pixels:
        return cfg["ink"]
    luma = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels) / len(pixels)
    return "dark" if luma >= 122.0 else "light"


def generate_all_overlays(
    overlay_dir: Path,
    auto_ink_sources: dict[int, Path] | None = None,
) -> list[dict[str, Any]]:
    overlay_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    for shot_id in range(1, 6):
        cfg = SHOT_TYPOGRAPHY_CONFIG[shot_id]
        ink_override = None
        if auto_ink_sources and shot_id in auto_ink_sources and auto_ink_sources[shot_id].exists():
            ink_override = detect_region_ink(auto_ink_sources[shot_id], cfg)
            print(f"[auto-ink] Shot {shot_id}: sampled {auto_ink_sources[shot_id].name} -> ink={ink_override}")
        png_path = overlay_dir / f"ov_shot{shot_id}.png"
        render_shot_overlay(cfg, png_path, ink_override=ink_override)
        items.append({**cfg, "ink_used": ink_override or cfg["ink"], "path": png_path})
    return items


def make_synthetic_studio_bg(shot_id: int, ink: str) -> Image.Image:
    """Create a realistic architectural studio + ESD mat gradient backdrop for --dry-run-cards preview."""
    bg = Image.new("RGB", (WIDTH, HEIGHT), (206, 211, 219) if ink == "dark" else (34, 39, 47))
    draw = ImageDraw.Draw(bg)
    if ink == "dark":
        # Bright architectural studio wall top + warm pale oak desk band + dark slate ESD mat lower half
        for y in range(HEIGHT):
            t = y / HEIGHT
            if t < 0.42:
                # Soft studio daylight bounce (#D8DDE5 -> #C9CFD8)
                r = int(218 - 16 * (t / 0.42))
                g = int(222 - 15 * (t / 0.42))
                b = int(229 - 14 * (t / 0.42))
            elif t < 0.62:
                # Warm Scandinavian oak tabletop
                u = (t - 0.42) / 0.20
                r = int(202 - 10 * u)
                g = int(172 - 10 * u)
                b = int(136 - 10 * u)
            else:
                # Matte dark-slate ESD workbench mat
                u = (t - 0.62) / 0.38
                r = int(38 - 6 * u)
                g = int(43 - 6 * u)
                b = int(51 - 6 * u)
            draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))
    else:
        # Matte dark-slate ESD workbench mat with subtle 10 mm architectural grid hint
        for y in range(HEIGHT):
            u = y / HEIGHT
            r = int(36 + 10 * (1.0 - u))
            g = int(41 + 11 * (1.0 - u))
            b = int(49 + 12 * (1.0 - u))
            draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))
        for gx in range(0, WIDTH, 64):
            draw.line([(gx, 0), (gx, HEIGHT)], fill=(50, 56, 67), width=1)
        for gy in range(0, HEIGHT, 64):
            draw.line([(0, gy), (WIDTH, gy)], fill=(50, 56, 67), width=1)

    # Subtle safe-area guide & subject silhouette placeholder (only in synthetic dry-run preview)
    f_note = load_font(FONT_REG, 18)
    note = f"SYNTHETIC STUDIO PREVIEW · SHOT {shot_id} ({ink.upper()} INK)"
    nw = draw.textlength(note, font=f_note)
    col = (120, 128, 140) if ink == "dark" else (110, 120, 136)
    draw.text(((WIDTH - nw) / 2, HEIGHT - 46), note, font=f_note, fill=col)
    return bg


def run_dry_run_cards(lookdev_dir: Path | None, auto_ink: bool) -> int:
    """Render transparent 1080p overlay cards + visual composite previews & contact sheet."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    auto_sources: dict[int, Path] | None = None
    if lookdev_dir is not None and lookdev_dir.exists():
        cand = {i: lookdev_dir / f"shot{i}_still.png" for i in range(1, 6)}
        if auto_ink:
            auto_sources = {k: v for k, v in cand.items() if v.exists()}

    overlays = generate_all_overlays(PREVIEW_DIR, auto_ink_sources=auto_sources)
    composites: list[tuple[Path, str]] = []

    for ov in overlays:
        sid = ov["shot"]
        still_path = (lookdev_dir / f"shot{sid}_still.png") if lookdev_dir else None
        if still_path is not None and still_path.exists():
            base = Image.open(still_path).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            src_tag = "lookdev"
        else:
            base = make_synthetic_studio_bg(sid, ov["ink_used"]).convert("RGBA")
            src_tag = "studio-swatch"

        ov_img = Image.open(ov["path"]).convert("RGBA")
        comp = Image.alpha_composite(base, ov_img).convert("RGB")
        comp_path = PREVIEW_DIR / f"preview_shot{sid}.png"
        comp.save(comp_path, "PNG")
        label = (
            f"Shot {sid} · {ov['start']:04.1f}-{ov['end']:04.1f}s · "
            f"{ov['ink_used']} ink ({src_tag})"
        )
        composites.append((comp_path, label))
        print(f"[cards] Shot {sid}: {ov['path']} + {comp_path} ({ov['ink_used']} ink)")

    # Build a crisp 3x2 contact sheet (5 shots + spec legend tile)
    cell_w, cell_h = 640, 360
    pad = 16
    hdr_h = 44
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, hdr_h + rows * cell_h + (rows + 1) * pad), (18, 21, 26))
    d = ImageDraw.Draw(sheet)
    f_hdr = load_font(FONT_BOLD, 17)
    f_lbl = load_font(FONT_REG, 13)
    d.text(
        (pad, 13),
        "USB-C PD SMART PSU (v2) — RESTRAINT-FIRST 1080p TYPOGRAPHY PREVIEW (ZERO PILLS / ZERO BOXES)",
        font=f_hdr,
        fill=(235, 239, 245),
    )

    for idx, (cpath, label) in enumerate(composites):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = hdr_h + pad + r * (cell_h + pad)
        thumb = Image.open(cpath).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        d.rectangle((x, y, x + cell_w - 1, y + cell_h - 1), outline=(58, 66, 78), width=1)
        d.text((x + 10, y + cell_h - 24), label, font=f_lbl, fill=(215, 222, 232))

    # 6th tile: typography spec summary
    x6 = pad + 2 * (cell_w + pad)
    y6 = hdr_h + pad + 1 * (cell_h + pad)
    d.rectangle((x6, y6, x6 + cell_w - 1, y6 + cell_h - 1), fill=(26, 30, 38), outline=(58, 66, 78), width=1)
    f_spec_h = load_font(FONT_BOLD, 16)
    f_spec = load_font(FONT_REG, 14)
    d.text((x6 + 24, y6 + 24), "v2 Typography Spec", font=f_spec_h, fill=(245, 247, 250))
    spec_lines = [
        "Font: Noto Sans Bold + Regular (2x supersampled)",
        "Style: Zero pills, zero glass cards, zero dots",
        "Motion: 0.30s fade-in + 6px ease-out float, 0.25s fade-out",
        "Shot 1 (3.0–5.6s): USB-C PD Smart PSU / Pocket lab power.",
        "Shot 2 (8.0–11.4s): 5–20V · Up to 60W",
        "Shot 3 (13.8–16.1s): 0.4 ms e-Fuse",
        "Shot 4 (18.6–22.2s): Rev-B.2 · Open Hardware",
        "Shot 5 (24.2–27.6s): USB-C PD Smart PSU / Specs lockup",
        "Master: 1920x1080 @ 30fps · H.264 High CRF 15 · AAC 192k",
    ]
    for i, line in enumerate(spec_lines):
        d.text((x6 + 24, y6 + 60 + i * 28), line, font=f_spec, fill=(195, 203, 214))

    sheet_path = PREVIEW_DIR / "typography_preview_sheet.png"
    sheet.save(sheet_path, "PNG")
    print(f"[cards] Contact sheet written: {sheet_path}")
    return 0


def run_cmd(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess[str]:
    print("[cmd]", " ".join(cmd))
    return subprocess.run(cmd, check=True, text=True, capture_output=capture)


def create_dryrun_video_clips(dry_dir: Path) -> list[Path]:
    """Generate 5 lightweight 1080p @ 30fps synthetic studio clips to validate the full FFmpeg compositor."""
    dry_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for shot in SHOTS:
        sid = shot["id"]
        ink = SHOT_TYPOGRAPHY_CONFIG[sid]["ink"]
        bg_png = dry_dir / f"bg_shot{sid}.png"
        make_synthetic_studio_bg(sid, ink).save(bg_png, "PNG")
        out_mp4 = dry_dir / f"shot{sid}.mp4"
        run_cmd([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-framerate", str(FPS), "-t", f"{shot['duration']:.4f}",
            "-i", str(bg_png),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "ultrafast",
            str(out_mp4),
        ])
        paths.append(out_mp4)
    return paths


def assemble_1080p(
    shot_paths: list[Path],
    audio_path: Path,
    output_mp4: Path,
    overlay_dir: Path,
    auto_ink: bool = False,
) -> None:
    """Master 28.0 s Full HD 1920x1080 @ 30 fps H.264 High CRF 15 + AAC 192k film."""
    auto_sources: dict[int, Path] | None = None
    if auto_ink:
        auto_sources = {}
        sample_dir = overlay_dir / "luma_samples"
        sample_dir.mkdir(parents=True, exist_ok=True)
        for idx, shot in enumerate(SHOTS):
            sid = shot["id"]
            cfg = SHOT_TYPOGRAPHY_CONFIG[sid]
            local_t = max(0.2, min(shot["duration"] - 0.2, (cfg["start"] + cfg["end"]) * 0.5 - shot["start"]))
            sample_png = sample_dir / f"shot{sid}_mid.png"
            run_cmd([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{local_t:.2f}", "-i", str(shot_paths[idx]),
                "-frames:v", "1", str(sample_png),
            ])
            auto_sources[sid] = sample_png

    overlays = generate_all_overlays(overlay_dir, auto_ink_sources=auto_sources)

    cmd = ["ffmpeg", "-y", "-hide_banner"]
    # 0..4: 5 rendered 1080p shot clips
    for p in shot_paths:
        cmd += ["-i", str(p)]
    # 5: 48 kHz stereo mastered audio WAV
    cmd += ["-i", str(audio_path)]
    # 6..10: 5 transparent 1080p PNG editorial typography overlays
    for ov in overlays:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{TOTAL_DURATION:.4f}", "-i", str(ov["path"])]

    filter_parts: list[str] = []

    # Normalize each shot to exact 1920x1080 @ 30 fps and exact treatment duration
    for idx, shot in enumerate(SHOTS):
        dur = shot["duration"]
        filter_parts.append(
            f"[{idx}:v]fps={FPS},"
            f"scale={WIDTH}:{HEIGHT}:flags=lanczos:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=#14171C,"
            f"setsar=1,format=rgba,"
            f"trim=duration={dur:.4f},setpts=PTS-STARTPTS[v{idx}]"
        )

    concat_in = "".join(f"[v{i}]" for i in range(len(SHOTS)))
    filter_parts.append(f"{concat_in}concat=n={len(SHOTS)}:v=1:a=0[base0]")

    # Composite editorial typography overlays with smooth fade-in/out + 6 px ease-out upward float
    cur = "base0"
    for idx, ov in enumerate(overlays):
        in_idx = 6 + idx
        st = float(ov["start"])
        en = float(ov["end"])
        fi = float(ov["fade_in"])
        fo = float(ov["fade_out"])
        fo_start = max(st + fi, en - fo)
        fpx = float(ov.get("float_px", 6.0))
        fdur = max(0.05, float(ov.get("float_dur", 0.35)))
        ov_lbl = f"ov{idx}"
        nxt = f"base{idx + 1}"

        filter_parts.append(
            f"[{in_idx}:v]format=rgba,"
            f"fade=t=in:st={st:.3f}:d={fi:.3f}:alpha=1,"
            f"fade=t=out:st={fo_start:.3f}:d={fo:.3f}:alpha=1[{ov_lbl}]"
        )
        # Cubic ease-out float: starts +fpx lower at t=st, settles smoothly to 0 at t=st+fdur
        y_expr = f"if(lt(t-{st:.3f}\\,{fdur:.3f})\\,{fpx:.2f}*pow(1-(t-{st:.3f})/{fdur:.3f}\\,3)\\,0)"
        filter_parts.append(
            f"[{cur}][{ov_lbl}]overlay=x=0:y='{y_expr}':shortest=1:format=auto:"
            f"enable='between(t,{st:.3f},{en:.3f})'[{nxt}]"
        )
        cur = nxt

    # Subtle opening fade-in (0.20 s) & clean closing dark-charcoal fade-out (last 12 frames = 0.40 s: 27.60–28.00 s)
    filter_parts.append(
        f"[{cur}]format=yuv420p,"
        f"fade=t=in:st=0.000:d=0.200:color=#14171C,"
        f"fade=t=out:st=27.600:d=0.400:color=#14171C[vout]"
    )

    # Guarantee exact 28.000 s 48 kHz stereo audio stream
    filter_parts.append(
        f"[5:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"apad=whole_dur={TOTAL_DURATION:.4f},atrim=duration={TOTAL_DURATION:.4f}[aout]"
    )

    filter_complex = ";\n".join(filter_parts)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-pix_fmt", "yuv420p",
        "-crf", "15",
        "-preset", "slow",
        "-r", str(FPS),
        "-t", f"{TOTAL_DURATION:.4f}",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-ac", "2",
        "-movflags", "+faststart",
        str(output_mp4),
    ]
    run_cmd(cmd)


def verify_and_contact_sheet(
    video_mp4: Path,
    contact_sheet_png: Path,
    frames_dir: Path,
    artifact_dir: Path | None = None,
) -> dict[str, Any]:
    """Run ffprobe, EBU R128 loudness check, extract 6 representative 1080p QA frames, build 3x2 sheet."""
    probe_res = run_cmd([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(video_mp4),
    ], capture=True)
    probe_data = json.loads(probe_res.stdout)

    loud_res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
        text=True, capture_output=True, check=True,
    )
    summary_lines = [
        line.strip()
        for line in loud_res.stderr.splitlines()
        if any(k in line for k in ("I:", "LRA:", "Peak:"))
    ]
    loudness_summary = summary_lines[-6:] if summary_lines else []

    timestamps = [
        ("f_01_plug.png", 1.40, "00:01.4 · Shot 1 USB-C Insert"),
        ("f_02_boot_title.png", 4.20, "00:04.2 · Shot 1 Seated + Title"),
        ("f_03_live_dut.png", 9.50, "00:09.5 · Shot 2 Live 12V + DUT"),
        ("f_04_ocp_trip.png", 14.80, "00:14.8 · Shot 3 0.4 ms e-Fuse Trip"),
        ("f_05_explode_stagger.png", 18.00, "00:18.0 · Shot 4 Staggered Explode"),
        ("f_06_explode_pcb.png", 20.20, "00:20.2 · Shot 4 Exploded PCB + Title"),
        ("f_07_endcard.png", 25.80, "00:25.8 · Shot 5 Hero Packshot Lockup"),
    ]
    frames_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[tuple[Path, str]] = []
    for fname, ts, label in timestamps:
        out_png = frames_dir / fname
        run_cmd([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(video_mp4),
            "-frames:v", "1", str(out_png),
        ])
        extracted.append((out_png, label))

    # Build clean 4x2 contact sheet (7 QA beats + specs tile)
    cell_w, cell_h = 480, 270
    pad = 14
    hdr_h = 44
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, hdr_h + rows * cell_h + (rows + 1) * pad), (14, 17, 22))
    draw = ImageDraw.Draw(sheet)
    f_hdr = load_font(FONT_BOLD, 17)
    f_lbl = load_font(FONT_REG, 12)
    draw.text(
        (pad, 13),
        f"USB-C PD SMART PSU (v2) — 1080p MASTER QA CONTACT SHEET ({video_mp4.name})",
        font=f_hdr,
        fill=(235, 239, 245),
    )

    for idx, (frame_path, label) in enumerate(extracted):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = hdr_h + pad + r * (cell_h + pad)
        thumb = Image.open(frame_path).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.rectangle((x, y, x + cell_w - 1, y + cell_h - 1), outline=(56, 64, 76), width=1)
        draw.text((x + 8, y + cell_h - 20), label, font=f_lbl, fill=(235, 240, 246))

    # 8th tile: final master metadata summary
    x8 = pad + 3 * (cell_w + pad)
    y8 = hdr_h + pad + 1 * (cell_h + pad)
    draw.rectangle((x8, y8, x8 + cell_w - 1, y8 + cell_h - 1), fill=(22, 26, 33), outline=(56, 64, 76), width=1)
    fmt = probe_data["format"]
    v_s = next(s for s in probe_data["streams"] if s["codec_type"] == "video")
    a_s = next(s for s in probe_data["streams"] if s["codec_type"] == "audio")
    f_t = load_font(FONT_BOLD, 15)
    f_b = load_font(FONT_REG, 13)
    draw.text((x8 + 18, y8 + 20), "1080p Master Specs", font=f_t, fill=(245, 247, 250))
    info_lines = [
        f"File: {video_mp4.name} ({int(fmt['size']) / 1024 / 1024:.2f} MB)",
        f"Duration: {float(fmt['duration']):.3f} s (840 frames @ 30 fps)",
        f"Video: {v_s['codec_name'].upper()} {v_s.get('profile', '')} {v_s['width']}x{v_s['height']} {v_s['pix_fmt']}",
        f"Audio: {a_s['codec_name'].upper()} {a_s['sample_rate']} Hz {a_s['channels']}ch {int(a_s.get('bit_rate', 0)) // 1000} kbps",
        f"Loudness: {' | '.join(loudness_summary[-3:])}",
    ]
    for i, line in enumerate(info_lines):
        draw.text((x8 + 18, y8 + 56 + i * 28), line, font=f_b, fill=(198, 206, 218))

    contact_sheet_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(contact_sheet_png, "PNG")

    if artifact_dir is not None:
        artifact_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(contact_sheet_png, artifact_dir / contact_sheet_png.name)
        for frame_path, _ in extracted:
            shutil.copy2(frame_path, artifact_dir / frame_path.name)

    return {
        "probe": probe_data,
        "loudness": loudness_summary,
        "contact_sheet": str(contact_sheet_png),
        "frames": [str(p) for p, _ in extracted],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble USB-C PD Smart PSU v2 1080p Launch Film")
    parser.add_argument(
        "--dry-run-cards",
        action="store_true",
        help="Generate transparent 1080p editorial overlay cards & composite previews (uses lookdev stills if present)",
    )
    parser.add_argument(
        "--dry-run-video",
        action="store_true",
        help="Run end-to-end 1080p FFmpeg assembly test using synthetic studio clips + master_mix_v2.wav",
    )
    parser.add_argument(
        "--lookdev-dir",
        type=Path,
        default=LOOKDEV_DIR,
        help="Directory containing shot1_still.png..shot5_still.png for --dry-run-cards",
    )
    parser.add_argument(
        "--auto-ink",
        action="store_true",
        help="Automatically select dark/light ink per shot by sampling rendered frame luminance under each text zone",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=MARKETING_DIR / "usbc_pd_smart_psu_film_1080p.mp4",
    )
    parser.add_argument(
        "--contact-sheet",
        type=Path,
        default=V2_DIR / "renders" / "qa_contact_sheet_1080p.png",
    )
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=None,
        help="Optional directory to copy QA frames and contact sheet",
    )
    args = parser.parse_args()

    if args.dry_run_cards:
        return run_dry_run_cards(args.lookdev_dir, auto_ink=args.auto_ink)

    audio_path = AUDIO_DIR / "master_mix_v2.wav"
    if not audio_path.exists():
        print(f"[error] Missing master audio: {audio_path}", file=sys.stderr)
        return 1

    if args.dry_run_video:
        dry_dir = Path("/tmp/usbc_pd_v2_dryrun_video")
        shot_paths = create_dryrun_video_clips(dry_dir)
        out_mp4 = dry_dir / "dryrun_film_1080p.mp4"
        contact_png = dry_dir / "dryrun_contact_sheet_1080p.png"
        frames_dir = dry_dir / "frames"
    else:
        shot_paths = [RENDERS_DIR / f"shot{i}.mp4" for i in range(1, 6)]
        missing = [str(p) for p in shot_paths if not p.exists()]
        if missing:
            print(f"[error] Missing rendered 1080p shot clip(s): {', '.join(missing)}", file=sys.stderr)
            return 1
        out_mp4 = args.output
        contact_png = args.contact_sheet
        frames_dir = V2_DIR / "qa_final"

    assemble_1080p(shot_paths, audio_path, out_mp4, OVERLAY_TMP_DIR, auto_ink=args.auto_ink)
    qa = verify_and_contact_sheet(out_mp4, contact_png, frames_dir, args.artifact_dir)

    fmt = qa["probe"]["format"]
    v_stream = next(s for s in qa["probe"]["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in qa["probe"]["streams"] if s["codec_type"] == "audio")
    print("\n=== 1080p MASTER VERIFICATION SUMMARY ===")
    print(f"File:       {out_mp4} ({int(fmt['size']) / 1024 / 1024:.2f} MB)")
    print(f"Duration:   {float(fmt['duration']):.3f} s")
    print(
        f"Video:      {v_stream['codec_name']} ({v_stream.get('profile', '?')}) "
        f"{v_stream['width']}x{v_stream['height']} {v_stream['r_frame_rate']} fps ({v_stream['pix_fmt']})"
    )
    print(
        f"Audio:      {a_stream['codec_name']} {a_stream['sample_rate']} Hz {a_stream['channels']}ch "
        f"{int(a_stream.get('bit_rate', 0)) // 1000} kbps"
    )
    print("EBU R128:")
    for line in qa["loudness"]:
        print("  ", line)
    print(f"Contact:    {qa['contact_sheet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
