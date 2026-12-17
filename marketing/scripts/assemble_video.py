#!/usr/bin/env python3
"""
FFmpeg Video Compositor & Typography Overlay Engine
USB-C PD Mini Smart Power Supply — Product Launch Video (38.0s, 1280x720 @ 24fps)

Usage:
  /tmp/kokoro_env/bin/python marketing/scripts/assemble_video.py
  /tmp/kokoro_env/bin/python marketing/scripts/assemble_video.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKETING_DIR = REPO_ROOT / "marketing"
RENDERS_DIR = MARKETING_DIR / "renders"
AUDIO_DIR = MARKETING_DIR / "audio"
OVERLAY_TMP_DIR = Path("/tmp/promo_overlays")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

WIDTH = 1280
HEIGHT = 720
FPS = 24
TOTAL_DURATION = 38.0

# Shot schedule matching marketing/STORYBOARD.md (exact 912 frames @ 24fps)
SHOTS = [
    {"id": 1, "name": "shot1", "start": 0.0,  "duration": 7.0, "frames": 168},
    {"id": 2, "name": "shot2", "start": 7.0,  "duration": 8.0, "frames": 192},
    {"id": 3, "name": "shot3", "start": 15.0, "duration": 9.0, "frames": 216},
    {"id": 4, "name": "shot4", "start": 24.0, "duration": 7.0, "frames": 168},
    {"id": 5, "name": "shot5", "start": 31.0, "duration": 7.0, "frames": 168},
]

# Palette (Teenage Engineering x Apple dark hardware keynote)
COL_BG_PILL = (10, 14, 20, 198)
COL_BG_PILL_SOFT = (10, 14, 20, 178)
COL_BORDER = (148, 163, 184, 72)
COL_WHITE = (248, 250, 252, 255)
COL_MUTED = (186, 198, 214, 240)
COL_SUBTLE = (148, 163, 184, 225)
COL_ORANGE = (234, 88, 12, 255)   # Signal Orange (#EA580C)
COL_CYAN = (56, 189, 248, 255)    # Electric Cyan (#38BDF8)
COL_AMBER = (245, 158, 11, 255)   # ENIG Gold / Amber (#F59E0B)
COL_YELLOW = (255, 214, 40, 255)  # SSD1306 Yellow (#FFD628)

# Editable copy spec (100% synced to locked Rev-B.2 hardware specs)
OVERLAY_COPY = {
    "shot1_title": "USB-C PD SMART PSU",
    "shot1_sub": "90.6 × 59.6 mm  ·  Pocket Lab Power",
    "shot2_p1_main": "5V · 9V · 12V · 15V · 20V",
    "shot2_p1_sub": "USB-C PD via WCH CH224A",
    "shot2_p2_main": "Up to 3.0 A · 60 W",
    "shot2_p2_sub": "5A Fuse + SMBJ22A TVS",
    "shot3a_main": "Back-to-Back -60V P-MOSFETs (HT06P460S)",
    "shot3a_sub": "Blocks Reverse Back-Feed",
    "shot3b_main": "INA226 Hardware e-Fuse (<0.4 ms)",
    "shot3b_sub": "100 mA – 3.0 A OCP Cutoff",
    "shot4_main": '0.96" Dual-Color OLED',
    "shot4_sub": "Live V / A / W  +  Tactile VOLT · OCP · ON/OFF",
    "shot5_title": "USB-C PD MINI SMART PSU · REV-B.2",
    "shot5_specs": "5–20V  ·  3A Max  ·  CH224A  ·  e-Fuse  ·  ESP32-C3  ·  3D-Print Ready",
    "shot5_license": "CERN-OHL-S-2.0 Open Hardware",
}


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_rounded_card(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, int, int, int] = COL_BG_PILL,
    outline: tuple[int, int, int, int] = COL_BORDER,
    outline_width: int = 2,
    shadow: bool = True,
) -> None:
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle(
            (x0, y0 + 8, x1, y1 + 12),
            radius=radius + 4,
            fill=(0, 0, 0, 120),
        )
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        canvas.alpha_composite(sh)

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=outline_width)
    canvas.alpha_composite(layer)


def make_hi_res_canvas() -> tuple[Image.Image, int]:
    """Create 2x supersampled transparent RGBA canvas for razor-sharp typography."""
    scale = 2
    return Image.new("RGBA", (WIDTH * scale, HEIGHT * scale), (0, 0, 0, 0)), scale


def finalize_canvas(canvas: Image.Image, out_path: Path) -> Path:
    img = canvas.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def render_overlay_shot1(out_path: Path) -> Path:
    """Shot 1 (00:02.0 - 00:06.5): Bottom-left minimal title card."""
    canvas, s = make_hi_res_canvas()
    f_title = load_font(FONT_BOLD, 28 * s)
    f_sub = load_font(FONT_REG, 16 * s)

    d = ImageDraw.Draw(canvas)
    tw, _ = text_size(d, OVERLAY_COPY["shot1_title"], f_title)
    sw, _ = text_size(d, OVERLAY_COPY["shot1_sub"], f_sub)

    pad_x = 24 * s
    bar_w = 5 * s
    gap = 16 * s
    card_w = pad_x + bar_w + gap + max(tw, sw) + pad_x
    card_h = 88 * s
    x0 = 46 * s
    y0 = HEIGHT * s - card_h - 44 * s

    draw_rounded_card(canvas, (x0, y0, x0 + card_w, y0 + card_h), radius=14 * s)
    d = ImageDraw.Draw(canvas)

    # Teenage Engineering signal-orange vertical accent bar
    bx0 = x0 + pad_x
    by0 = y0 + 16 * s
    d.rounded_rectangle((bx0, by0, bx0 + bar_w, y0 + card_h - 16 * s), radius=3 * s, fill=COL_ORANGE)

    tx = bx0 + bar_w + gap
    d.text((tx, y0 + 15 * s), OVERLAY_COPY["shot1_title"], font=f_title, fill=COL_WHITE)
    d.text((tx, y0 + 52 * s), OVERLAY_COPY["shot1_sub"], font=f_sub, fill=COL_MUTED)
    return finalize_canvas(canvas, out_path)


def render_overlay_shot2(out_path: Path) -> Path:
    """Shot 2 (00:08.5 - 00:14.2): Clean architectural spec pills bottom-right."""
    canvas, s = make_hi_res_canvas()
    f_main = load_font(FONT_BOLD, 22 * s)
    f_sub = load_font(FONT_REG, 15 * s)
    d = ImageDraw.Draw(canvas)

    pills = [
        (OVERLAY_COPY["shot2_p1_main"], OVERLAY_COPY["shot2_p1_sub"], COL_CYAN),
        (OVERLAY_COPY["shot2_p2_main"], OVERLAY_COPY["shot2_p2_sub"], COL_ORANGE),
    ]

    # Uniform sleek width for architectural alignment
    max_text_w = max(
        max(text_size(d, m, f_main)[0], text_size(d, sub, f_sub)[0])
        for m, sub, _ in pills
    )
    pad_x = 22 * s
    dot_d = 10 * s
    gap = 14 * s
    card_w = pad_x + dot_d + gap + max_text_w + pad_x
    card_h = 68 * s
    spacing = 12 * s
    right_margin = 46 * s
    bottom_margin = 42 * s

    total_h = len(pills) * card_h + (len(pills) - 1) * spacing
    start_y = HEIGHT * s - bottom_margin - total_h
    x0 = WIDTH * s - right_margin - card_w

    for idx, (main_txt, sub_txt, accent) in enumerate(pills):
        y0 = start_y + idx * (card_h + spacing)
        draw_rounded_card(canvas, (x0, y0, x0 + card_w, y0 + card_h), radius=12 * s)
        d = ImageDraw.Draw(canvas)
        dx = x0 + pad_x
        dy = y0 + (card_h - dot_d) // 2
        d.ellipse((dx, dy, dx + dot_d, dy + dot_d), fill=accent)
        tx = dx + dot_d + gap
        d.text((tx, y0 + 12 * s), main_txt, font=f_main, fill=COL_WHITE)
        d.text((tx, y0 + 41 * s), sub_txt, font=f_sub, fill=COL_MUTED)

    return finalize_canvas(canvas, out_path)


def render_overlay_shot3_card(
    out_path: Path, main_txt: str, sub_txt: str, accent: tuple[int, int, int, int], tag: str
) -> Path:
    """Shot 3A / 3B: Compact top-left architectural callout pill (keeps PCB/MOSFET center clear)."""
    canvas, s = make_hi_res_canvas()
    f_tag = load_font(FONT_BOLD, 11 * s)
    f_main = load_font(FONT_BOLD, 21 * s)
    f_sub = load_font(FONT_REG, 15 * s)
    d = ImageDraw.Draw(canvas)

    tw_m, _ = text_size(d, main_txt, f_main)
    tw_s, _ = text_size(d, sub_txt, f_sub)
    pad_x = 22 * s
    bar_w = 5 * s
    gap = 15 * s
    card_w = pad_x + bar_w + gap + max(tw_m, tw_s) + pad_x
    card_h = 90 * s
    x0 = 44 * s
    y0 = 36 * s

    draw_rounded_card(canvas, (x0, y0, x0 + card_w, y0 + card_h), radius=13 * s)
    d = ImageDraw.Draw(canvas)

    bx0 = x0 + pad_x
    d.rounded_rectangle((bx0, y0 + 15 * s, bx0 + bar_w, y0 + card_h - 15 * s), radius=3 * s, fill=accent)

    tx = bx0 + bar_w + gap
    d.text((tx, y0 + 12 * s), tag, font=f_tag, fill=accent)
    d.text((tx, y0 + 29 * s), main_txt, font=f_main, fill=COL_WHITE)
    d.text((tx, y0 + 58 * s), sub_txt, font=f_sub, fill=COL_MUTED)
    return finalize_canvas(canvas, out_path)


def render_overlay_shot4(out_path: Path) -> Path:
    """Shot 4 (00:25.0 - 00:30.5): Bottom-center low-profile OLED + tactile bar."""
    canvas, s = make_hi_res_canvas()
    f_main = load_font(FONT_BOLD, 20 * s)
    f_sub = load_font(FONT_REG, 17 * s)
    d = ImageDraw.Draw(canvas)

    main_txt = OVERLAY_COPY["shot4_main"]
    sep_txt = "   ·   "
    sub_txt = OVERLAY_COPY["shot4_sub"]

    w_main, _ = text_size(d, main_txt, f_main)
    w_sep, _ = text_size(d, sep_txt, f_sub)
    w_sub, _ = text_size(d, sub_txt, f_sub)

    pad_x = 26 * s
    badge_w = 18 * s
    gap = 14 * s
    card_w = pad_x + badge_w + gap + w_main + w_sep + w_sub + pad_x
    card_h = 56 * s
    x0 = (WIDTH * s - card_w) // 2
    y0 = HEIGHT * s - card_h - 36 * s

    draw_rounded_card(canvas, (x0, y0, x0 + card_w, y0 + card_h), radius=28 * s)
    d = ImageDraw.Draw(canvas)

    # Mini dual-color OLED icon (yellow top bar + cyan bottom bar)
    ix = x0 + pad_x
    iy = y0 + (card_h - 16 * s) // 2
    d.rounded_rectangle((ix, iy, ix + badge_w, iy + 5 * s), radius=2 * s, fill=COL_YELLOW)
    d.rounded_rectangle((ix, iy + 7 * s, ix + badge_w, iy + 16 * s), radius=2 * s, fill=COL_CYAN)

    tx = ix + badge_w + gap
    ty_main = y0 + 16 * s
    ty_sub = y0 + 18 * s
    d.text((tx, ty_main), main_txt, font=f_main, fill=COL_WHITE)
    d.text((tx + w_main, ty_sub), sep_txt, font=f_sub, fill=COL_SUBTLE)
    d.text((tx + w_main + w_sep, ty_sub), sub_txt, font=f_sub, fill=COL_MUTED)
    return finalize_canvas(canvas, out_path)


def render_overlay_shot5(out_path: Path) -> Path:
    """Shot 5 (00:32.0 - 00:37.5): Clean top title + bottom spec/open-hardware end card."""
    canvas, s = make_hi_res_canvas()
    f_title = load_font(FONT_BOLD, 34 * s)
    f_specs = load_font(FONT_REG, 17 * s)
    f_lic = load_font(FONT_BOLD, 15 * s)
    d = ImageDraw.Draw(canvas)

    # Top Title Lockup (keeps center packshot completely clear)
    title = OVERLAY_COPY["shot5_title"]
    tw, th = text_size(d, title, f_title)
    t_pad_x = 34 * s
    t_card_w = tw + t_pad_x * 2
    t_card_h = 64 * s
    tx0 = (WIDTH * s - t_card_w) // 2
    ty0 = 32 * s
    draw_rounded_card(canvas, (tx0, ty0, tx0 + t_card_w, ty0 + t_card_h), radius=14 * s, fill=COL_BG_PILL_SOFT)
    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH * s - tw) // 2, ty0 + (t_card_h - th) // 2 - 4 * s), title, font=f_title, fill=COL_WHITE)

    # Subtle cyan/orange accent hairline under top title
    line_w = 120 * s
    lx0 = (WIDTH * s - line_w) // 2
    ly = ty0 + t_card_h + 10 * s
    d.rounded_rectangle((lx0, ly, lx0 + line_w // 2 - 3 * s, ly + 3 * s), radius=2 * s, fill=COL_CYAN)
    d.rounded_rectangle((lx0 + line_w // 2 + 3 * s, ly, lx0 + line_w, ly + 3 * s), radius=2 * s, fill=COL_ORANGE)

    # Bottom Spec Pill
    specs = OVERLAY_COPY["shot5_specs"]
    sw, sh = text_size(d, specs, f_specs)
    s_card_w = sw + 44 * s
    s_card_h = 42 * s
    sx0 = (WIDTH * s - s_card_w) // 2
    sy0 = HEIGHT * s - 102 * s
    draw_rounded_card(canvas, (sx0, sy0, sx0 + s_card_w, sy0 + s_card_h), radius=21 * s, fill=COL_BG_PILL)
    d = ImageDraw.Draw(canvas)
    d.text(((WIDTH * s - sw) // 2, sy0 + (s_card_h - sh) // 2 - 2 * s), specs, font=f_specs, fill=COL_WHITE)

    # Bottom Open-Hardware License Badge
    lic = OVERLAY_COPY["shot5_license"]
    lw, lh = text_size(d, lic, f_lic)
    dot_d = 8 * s
    l_gap = 10 * s
    l_card_w = 22 * s + dot_d + l_gap + lw + 22 * s
    l_card_h = 32 * s
    lx_card = (WIDTH * s - l_card_w) // 2
    ly_card = HEIGHT * s - 50 * s
    draw_rounded_card(
        canvas,
        (lx_card, ly_card, lx_card + l_card_w, ly_card + l_card_h),
        radius=17 * s,
        fill=(14, 18, 26, 200),
        outline=(234, 88, 12, 130),
    )
    d = ImageDraw.Draw(canvas)
    dx = lx_card + 22 * s
    dy = ly_card + (l_card_h - dot_d) // 2
    d.ellipse((dx, dy, dx + dot_d, dy + dot_d), fill=COL_ORANGE)
    d.text((dx + dot_d + l_gap, ly_card + (l_card_h - lh) // 2 - 2 * s), lic, font=f_lic, fill=COL_MUTED)

    return finalize_canvas(canvas, out_path)


def generate_all_overlays(overlay_dir: Path) -> list[dict[str, Any]]:
    overlay_dir.mkdir(parents=True, exist_ok=True)
    specs = [
        {
            "name": "ov_shot1.png",
            "path": render_overlay_shot1(overlay_dir / "ov_shot1.png"),
            "start": 2.0,
            "end": 6.5,
            "fade": 0.35,
        },
        {
            "name": "ov_shot2.png",
            "path": render_overlay_shot2(overlay_dir / "ov_shot2.png"),
            "start": 8.5,
            "end": 14.2,
            "fade": 0.35,
        },
        {
            "name": "ov_shot3a.png",
            "path": render_overlay_shot3_card(
                overlay_dir / "ov_shot3a.png",
                OVERLAY_COPY["shot3a_main"],
                OVERLAY_COPY["shot3a_sub"],
                COL_AMBER,
                "POWER PATH PROTECTION",
            ),
            "start": 16.0,
            "end": 19.8,
            "fade": 0.30,
        },
        {
            "name": "ov_shot3b.png",
            "path": render_overlay_shot3_card(
                overlay_dir / "ov_shot3b.png",
                OVERLAY_COPY["shot3b_main"],
                OVERLAY_COPY["shot3b_sub"],
                COL_CYAN,
                "SUB-MILLISECOND PROTECTION",
            ),
            "start": 20.0,
            "end": 23.6,
            "fade": 0.30,
        },
        {
            "name": "ov_shot4.png",
            "path": render_overlay_shot4(overlay_dir / "ov_shot4.png"),
            "start": 25.0,
            "end": 30.5,
            "fade": 0.35,
        },
        {
            "name": "ov_shot5.png",
            "path": render_overlay_shot5(overlay_dir / "ov_shot5.png"),
            "start": 32.0,
            "end": 37.5,
            "fade": 0.45,
        },
    ]
    return specs


def run_cmd(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess[str]:
    print("[cmd]", " ".join(cmd))
    res = subprocess.run(cmd, check=True, text=True, capture_output=capture)
    return res


def create_dryrun_assets(dry_dir: Path) -> tuple[list[Path], Path]:
    """Generate synthetic dark-studio test clips & silent/tone audio for compositor dry-testing."""
    dry_dir.mkdir(parents=True, exist_ok=True)
    shot_paths: list[Path] = []
    colors = ["#0B0F17", "#0D121C", "#091314", "#101219", "#080A0E"]
    for idx, shot in enumerate(SHOTS):
        out_mp4 = dry_dir / f"{shot['name']}.mp4"
        label = f"DRY-RUN SHOT {shot['id']} ({shot['duration']:.1f}s) - HERO SAFE CENTER"
        vf = (
            f"drawgrid=w=80:h=80:t=1:c=0x1E293B@0.35,"
            f"drawbox=x=260:y=160:w=760:h=400:color=0x38BDF8@0.18:t=2,"
            f"drawtext=fontfile={FONT_REG}:text='{label}':fontcolor=0x64748B:fontsize=20:"
            f"x=(w-text_w)/2:y=(h-text_h)/2"
        )
        run_cmd([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c={colors[idx]}:s={WIDTH}x{HEIGHT}:r={FPS}:d={shot['duration']}",
            "-vf", vf,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "ultrafast",
            str(out_mp4),
        ])
        shot_paths.append(out_mp4)

    master_wav = AUDIO_DIR / "master_mix.wav"
    if master_wav.exists():
        audio_path = master_wav
    else:
        audio_path = dry_dir / "dry_audio.wav"
        run_cmd([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=48000:duration={TOTAL_DURATION}",
            "-af", "volume=-24dB,pan=stereo|c0=c0|c1=c0",
            str(audio_path),
        ])
    return shot_paths, audio_path


def assemble_video(
    shot_paths: list[Path],
    audio_path: Path,
    output_mp4: Path,
    overlay_dir: Path,
) -> None:
    overlays = generate_all_overlays(overlay_dir)

    cmd = ["ffmpeg", "-y", "-hide_banner"]
    # 0..4: 5 video clips
    for p in shot_paths:
        cmd += ["-i", str(p)]
    # 5: master audio
    cmd += ["-i", str(audio_path)]
    # 6..11: 6 PNG overlays (looped at 24fps for exact duration)
    for ov in overlays:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", str(TOTAL_DURATION), "-i", str(ov["path"])]

    filter_parts: list[str] = []

    # Normalize each shot to exact 1280x720 @ 24fps & exact duration
    for idx, shot in enumerate(SHOTS):
        dur = shot["duration"]
        filter_parts.append(
            f"[{idx}:v]fps={FPS},"
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=#080A0E,"
            f"setsar=1,format=rgba,"
            f"trim=duration={dur:.4f},setpts=PTS-STARTPTS[v{idx}]"
        )

    concat_in = "".join(f"[v{i}]" for i in range(len(SHOTS)))
    filter_parts.append(f"{concat_in}concat=n={len(SHOTS)}:v=1:a=0[base0]")

    # Composite each transparent overlay PNG with smooth alpha fade-in / fade-out
    cur = "base0"
    for idx, ov in enumerate(overlays):
        in_idx = 6 + idx
        st = ov["start"]
        en = ov["end"]
        fd = ov["fade"]
        fade_out_st = max(st + fd, en - fd)
        ov_lbl = f"ov{idx}"
        nxt = f"base{idx + 1}"
        # Keep overlay completely transparent outside [st, en] via fade in/out + enable
        filter_parts.append(
            f"[{in_idx}:v]format=rgba,"
            f"fade=t=in:st={st:.3f}:d={fd:.3f}:alpha=1,"
            f"fade=t=out:st={fade_out_st:.3f}:d={fd:.3f}:alpha=1[{ov_lbl}]"
        )
        filter_parts.append(
            f"[{cur}][{ov_lbl}]overlay=0:0:shortest=1:format=auto:enable='between(t,{st:.3f},{en:.3f})'[{nxt}]"
        )
        cur = nxt

    # Global fade-in from black (0.4s) and fade-out to black (0.8s: 37.2-38.0s)
    filter_parts.append(
        f"[{cur}]format=yuv420p,"
        f"fade=t=in:st=0:d=0.40:color=black,"
        f"fade=t=out:st=37.20:d=0.80:color=black[vout]"
    )

    # Ensure audio is exact 38.0s 48kHz stereo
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
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "medium",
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
    """Run ffprobe, EBU R128 loudness scan, extract 6 shot frames, and build a 3x2 contact sheet."""
    probe_res = run_cmd([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(video_mp4),
    ], capture=True)
    probe_data = json.loads(probe_res.stdout)

    # Audio loudness (ebur128)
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

    # Extract 6 representative verification frames showing all typography overlays
    timestamps = [
        ("shot1_hero", 4.2, "Shot 1 · 00:04.2"),
        ("shot2_exploded", 11.5, "Shot 2 · 00:11.5"),
        ("shot3a_mosfets", 18.0, "Shot 3A · 00:18.0"),
        ("shot3b_efuse", 21.8, "Shot 3B · 00:21.8"),
        ("shot4_oled", 27.8, "Shot 4 · 00:27.8"),
        ("shot5_endcard", 34.8, "Shot 5 · 00:34.8"),
    ]
    frames_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[tuple[Path, str]] = []
    for slug, ts, label in timestamps:
        out_png = frames_dir / f"verify_{slug}.png"
        run_cmd([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(video_mp4),
            "-frames:v", "1", str(out_png),
        ])
        extracted.append((out_png, label))

    # Build clean 3x2 contact sheet (1920x780 with dark obsidian margins and crisp labels)
    cell_w, cell_h = 640, 360
    pad = 16
    header_h = 44
    cols, rows = 3, 2
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = header_h + rows * cell_h + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (8, 10, 14))
    draw = ImageDraw.Draw(sheet)

    f_hdr = load_font(FONT_BOLD, 18)
    f_lbl = load_font(FONT_BOLD, 13)
    draw.text(
        (pad, 12),
        f"USB-C PD MINI SMART PSU — FINAL PROMO VERIFICATION CONTACT SHEET ({video_mp4.name})",
        font=f_hdr,
        fill=(226, 232, 240),
    )

    for idx, (frame_path, label) in enumerate(extracted):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)
        thumb = Image.open(frame_path).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.rectangle((x, y, x + cell_w - 1, y + cell_h - 1), outline=(51, 65, 85), width=1)
        # Small top-right timecode pill on sheet cell
        lw, lh = text_size(draw, label, f_lbl)
        bx1 = x + cell_w - 10
        bx0 = bx1 - lw - 16
        by0 = y + 8
        by1 = by0 + lh + 10
        draw.rectangle((bx0, by0, bx1, by1), fill=(10, 14, 20), outline=(71, 85, 105), width=1)
        draw.text((bx0 + 8, by0 + 4), label, font=f_lbl, fill=(248, 250, 252))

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
    parser = argparse.ArgumentParser(description="Assemble USB-C PD Smart PSU Launch Promo Video")
    parser.add_argument("--dry-run", action="store_true", help="Assemble using synthetic dark frames to test overlays")
    parser.add_argument("--output", type=Path, default=MARKETING_DIR / "usbc_pd_smart_psu_promo.mp4")
    parser.add_argument("--contact-sheet", type=Path, default=RENDERS_DIR / "final_contact_sheet.png")
    parser.add_argument("--artifact-dir", type=Path, default=None, help="Optional dir to copy verification PNGs")
    args = parser.parse_args()

    if args.dry_run:
        dry_dir = Path("/tmp/promo_dryrun")
        shot_paths, audio_path = create_dryrun_assets(dry_dir)
        out_mp4 = dry_dir / "dryrun_promo.mp4"
        contact_png = dry_dir / "dryrun_contact_sheet.png"
        frames_dir = dry_dir / "frames"
    else:
        shot_paths = [RENDERS_DIR / f"shot{i}.mp4" for i in range(1, 6)]
        missing = [str(p) for p in shot_paths if not p.exists()]
        if missing:
            print(f"[error] Missing rendered shot clip(s): {', '.join(missing)}", file=sys.stderr)
            return 1
        audio_path = AUDIO_DIR / "master_mix.wav"
        if not audio_path.exists():
            print(f"[error] Missing master audio: {audio_path}", file=sys.stderr)
            return 1
        out_mp4 = args.output
        contact_png = args.contact_sheet
        frames_dir = Path("/tmp/promo_verify_frames")

    assemble_video(shot_paths, audio_path, out_mp4, OVERLAY_TMP_DIR)
    qa = verify_and_contact_sheet(out_mp4, contact_png, frames_dir, args.artifact_dir)

    fmt = qa["probe"]["format"]
    v_stream = next(s for s in qa["probe"]["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in qa["probe"]["streams"] if s["codec_type"] == "audio")
    print("\n=== ASSEMBLY VERIFICATION SUMMARY ===")
    print(f"File:       {out_mp4} ({int(fmt['size'])/1024/1024:.2f} MB)")
    print(f"Duration:   {float(fmt['duration']):.3f} s")
    print(f"Video:      {v_stream['codec_name']} {v_stream['width']}x{v_stream['height']} "
          f"{v_stream['r_frame_rate']} fps ({v_stream['pix_fmt']})")
    print(f"Audio:      {a_stream['codec_name']} {a_stream['sample_rate']} Hz {a_stream['channels']}ch "
          f"{int(a_stream.get('bit_rate', 0))//1000} kbps")
    print("EBU R128:")
    for line in qa["loudness"]:
        print("  ", line)
    print(f"Contact:    {qa['contact_sheet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
