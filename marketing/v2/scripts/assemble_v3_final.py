#!/usr/bin/env python3
"""
USB-C PD Smart PSU (Rev-B.2) — Final 1080p @ 30fps Product Film Master (v3)
- Locked Blender 1080p shots (shot1..shot5.mp4, extended +2.0s smooth hold on Shot 5 = 30.000 s / 900 frames)
- Voice: Real Gemini TTS 'Charon' (English) + Studio Foley & Rhodes Score (-16.0 LUFS)
- Font: Option E — Chakra Petch (SemiBold / Regular) + JetBrains Mono
- HUD: Minimal Line animated reticles + eased leader lines + translucent left-accent cards
- Subtitles: Bahasa Indonesia (mute-friendly bottom-right card, frame-locked to Charon VO timings)
- End Card: No logo + blurred hero backdrop + scannable GitHub QR (https://github.com/deenqtt/usbc-pd-smart-psu)
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
V2_DIR = REPO / "marketing" / "v2"
FONT_DIR = V2_DIR / "fonts"
RENDERS_DIR = V2_DIR / "renders"
CHARON_DIR = V2_DIR / "audio_charon"
FINAL_MP4 = REPO / "marketing" / "usbc_pd_smart_psu_film_1080p.mp4"
QA_DIR = V2_DIR / "qa_v3_final"

W, H = 1920, 1080
FPS = 30
TOTAL_FRAMES = 900  # 30.000 s


def load_font(fname: str, size: int, wght: int | None = None) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_DIR / fname), size)
    if wght is not None:
        try:
            axes = f.get_variation_axes()
            vals = []
            for a in axes:
                nm = a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"])
                if "Weight" in nm:
                    vals.append(wght)
                else:
                    vals.append(a["default"])
            if vals:
                f.set_variation_by_axes(vals)
        except Exception:
            pass
    return f


# Preload Option E fonts (Chakra Petch + JetBrains Mono)
F_HUD_TAG = load_font("JetBrainsMono-Variable.ttf", 14, 600)
F_HUD_TITLE = load_font("ChakraPetch-SemiBold.ttf", 30)
F_HUD_SUB = load_font("ChakraPetch-Regular.ttf", 18)

F_LL_TITLE = load_font("ChakraPetch-SemiBold.ttf", 44)
F_LL_META = load_font("JetBrainsMono-Variable.ttf", 14, 500)

F_SUB = load_font("ChakraPetch-SemiBold.ttf", 22)

F_EC_TITLE = load_font("ChakraPetch-SemiBold.ttf", 76)
F_EC_TAG = load_font("ChakraPetch-Regular.ttf", 28)
F_EC_META = load_font("JetBrainsMono-Variable.ttf", 17, 500)
F_EC_CTA = load_font("ChakraPetch-SemiBold.ttf", 33)
F_EC_URL = load_font("JetBrainsMono-Variable.ttf", 19, 500)
F_EC_SPECS = load_font("ChakraPetch-Regular.ttf", 18)
F_EC_QR_LBL = load_font("JetBrainsMono-Variable.ttf", 13, 500)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x: float) -> float:
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def window_alpha(t: float, t_in: float, t_out: float, fade_in: float = 0.30, fade_out: float = 0.28) -> float:
    if t < t_in or t > t_out:
        return 0.0
    a_in = ease_out_cubic((t - t_in) / max(1e-4, fade_in))
    a_out = ease_out_cubic((t_out - t) / max(1e-4, fade_out))
    return min(a_in, a_out)


def draw_polyline_progress(dr: ImageDraw.ImageDraw, pts: list[tuple[float, float]], progress: float, color: tuple, width: int = 2) -> None:
    """Draw a polyline smoothly from 0..1 progress."""
    if progress <= 0.0 or len(pts) < 2:
        return
    segs = []
    total_len = 0.0
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy)
        segs.append((pts[i], pts[i + 1], L))
        total_len += L
    rem = total_len * clamp01(progress)
    for p0, p1, L in segs:
        if rem <= 0:
            break
        if rem >= L:
            dr.line([p0, p1], fill=color, width=width)
            rem -= L
        else:
            frac = rem / max(1e-6, L)
            pm = (p0[0] + (p1[0] - p0[0]) * frac, p0[1] + (p1[1] - p0[1]) * frac)
            dr.line([p0, pm], fill=color, width=width)
            break


def draw_minimal_hud_callout(
    dr: ImageDraw.ImageDraw,
    t: float,
    t_in: float,
    t_out: float,
    anchor_start: tuple[float, float],
    anchor_end: tuple[float, float],
    elbow: tuple[float, float],
    card_pos: tuple[float, float],
    tag: str,
    title: str,
    sub: str,
    accent: tuple[int, int, int],
    align_left_card: bool = False,
    card_w: int = 440,
) -> None:
    if t < t_in or t > t_out:
        return

    # Fade out cleanly at end
    out_a = ease_out_cubic((t_out - t) / 0.28)
    ret_a = ease_out_cubic((t - t_in) / 0.22) * out_a
    line_prog = ease_out_cubic((t - (t_in + 0.08)) / 0.42)
    card_prog = ease_out_cubic((t - (t_in + 0.28)) / 0.34)
    card_a = card_prog * out_a

    # Smooth anchor tracking across callout duration
    u = clamp01((t - t_in) / max(0.01, t_out - t_in))
    ax = anchor_start[0] + (anchor_end[0] - anchor_start[0]) * u
    ay = anchor_start[1] + (anchor_end[1] - anchor_start[1]) * u
    ex, ey = elbow
    cx, cy = card_pos
    card_h = 114

    # Reticle [ ● ] with subtle breathing pulse
    pulse = 1.0 + 0.08 * math.sin((t - t_in) * 5.0)
    r = 14.0 * pulse
    b = 6.0
    ra = int(235 * ret_a)
    white_ret = (248, 250, 252, ra)
    acc_ret = (*accent, int(255 * ret_a))
    for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        dr.line([(ax + dx * r, ay + dy * r), (ax + dx * (r - b), ay + dy * r)], fill=white_ret, width=2)
        dr.line([(ax + dx * r, ay + dy * r), (ax + dx * r, ay + dy * (r - b))], fill=white_ret, width=2)
    dr.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], fill=acc_ret)

    # Leader line
    end_x = (cx + card_w) if align_left_card else cx
    line_y = cy + 28
    # Start line from reticle edge toward elbow
    dir_x = 1.0 if ex >= ax else -1.0
    pts = [(ax + dir_x * (r + 3), ay), (ex, line_y), (end_x, line_y)]
    draw_polyline_progress(dr, pts, line_prog, (248, 250, 252, int(225 * out_a)), width=2)
    if line_prog > 0.94:
        dot_a = int(255 * clamp01((line_prog - 0.94) / 0.06) * out_a)
        dr.ellipse([end_x - 4, line_y - 4, end_x + 4, line_y + 4], fill=(*accent, dot_a))

    # Minimal Line card: translucent dark slate + crisp 3px left accent bar (NO outer box border!)
    if card_a > 0.01:
        slide = (1.0 - card_prog) * (-14.0 if align_left_card else 14.0)
        x0 = cx + slide
        y0 = cy
        # Frosted dark body
        dr.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=5, fill=(11, 16, 24, int(184 * card_a)))
        # Crisp 3px left accent bar (Minimal Line signature!)
        dr.rectangle([x0, y0, x0 + 4, y0 + card_h], fill=(*accent, int(255 * card_a)))
        # Subtle top hairline accent
        dr.line([(x0 + 4, y0), (x0 + card_w, y0)], fill=(255, 255, 255, int(28 * card_a)), width=1)

        # Monospace uppercase tag (clean text + micro dot, NO pill box!)
        tx = x0 + 18
        dr.ellipse([tx, y0 + 18, tx + 7, y0 + 25], fill=(*accent, int(255 * card_a)))
        dr.text((tx + 14, y0 + 13), tag, font=F_HUD_TAG, fill=(*accent, int(245 * card_a)))
        dr.text((tx, y0 + 38), title, font=F_HUD_TITLE, fill=(248, 250, 252, int(255 * card_a)))
        dr.text((tx, y0 + 78), sub, font=F_HUD_SUB, fill=(203, 213, 225, int(238 * card_a)))


def draw_lower_left_brand(dr: ImageDraw.ImageDraw, t: float, alpha: float) -> None:
    if alpha <= 0.01:
        return
    x, y = 72, 926
    a = alpha
    # Subtle soft backing gradient for guaranteed legibility on ESD mat
    dr.rounded_rectangle([x - 16, y - 14, x + 448, y + 104], radius=6, fill=(10, 14, 21, int(92 * a)))
    dr.rectangle([x, y, x + 44, y + 3], fill=(248, 250, 252, int(235 * a)))
    dr.text((x, y + 14), "USB-C PD Smart PSU", font=F_LL_TITLE, fill=(248, 250, 252, int(252 * a)))
    dr.text((x, y + 70), "OPEN HARDWARE · REV-B.2 · POCKET LAB POWER", font=F_LL_META, fill=(203, 213, 225, int(225 * a)))


def wrap_text(dr: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if dr.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_subtitle_id(dr: ImageDraw.ImageDraw, text: str, alpha: float) -> None:
    if alpha <= 0.01 or not text:
        return
    max_text_w = 720
    lines = wrap_text(dr, text, F_SUB, max_text_w)
    line_h = 31
    pad_x, pad_y = 24, 16
    box_w = int(max(dr.textlength(l, font=F_SUB) for l in lines)) + pad_x * 2 + 8
    box_h = len(lines) * line_h + pad_y * 2 - 4
    x1 = W - 72
    x0 = x1 - box_w
    y1 = H - 48
    y0 = y1 - box_h

    dr.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(10, 14, 22, int(218 * alpha)), outline=(148, 163, 184, int(75 * alpha)), width=1)
    # Matching Minimal Line cyan left micro-accent
    dr.rectangle([x0, y0 + 10, x0 + 3, y1 - 10], fill=(56, 189, 248, int(235 * alpha)))
    ty = y0 + pad_y - 2
    for l in lines:
        dr.text((x0 + pad_x, ty), l, font=F_SUB, fill=(248, 250, 252, int(252 * alpha)))
        ty += line_h


def make_qr_image() -> Image.Image:
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data("https://github.com/deenqtt/usbc-pd-smart-psu")
    qr.make(fit=True)
    return qr.make_image(fill_color="#0F172A", back_color="#FFFFFF").convert("RGBA").resize((172, 172), Image.NEAREST)


def draw_endcard(ov: Image.Image, dr: ImageDraw.ImageDraw, qr_img: Image.Image, t: float) -> None:
    """No-logo frosted end card with scannable GitHub QR (fades in smoothly over 25.55..26.25s)."""
    if t < 25.45:
        return
    a = ease_out_cubic((t - 25.45) / 0.65)
    # Dark atmospheric veil on top of blurred Shot 5
    veil = Image.new("RGBA", (W, H), (8, 12, 18, int(172 * a)))
    ov.alpha_composite(veil)

    a_txt = ease_out_cubic((t - 25.60) / 0.55)
    a_card = ease_out_cubic((t - 25.85) / 0.55)
    lift_txt = int((1.0 - a_txt) * 16)
    lift_card = int((1.0 - a_card) * 20)

    cx = W // 2
    # NO LOGO — clean architectural horizontal accent bar only
    if a_txt > 0.01:
        y_bar = 228 + lift_txt
        dr.rectangle([cx - 34, y_bar, cx + 34, y_bar + 3], fill=(248, 250, 252, int(235 * a_txt)))

        t1 = "USB-C PD Smart PSU"
        w1 = dr.textlength(t1, font=F_EC_TITLE)
        dr.text((cx - w1 / 2, y_bar + 24), t1, font=F_EC_TITLE, fill=(248, 250, 252, int(255 * a_txt)))

        t2 = "Pocket power, done right."
        w2 = dr.textlength(t2, font=F_EC_TAG)
        dr.text((cx - w2 / 2, y_bar + 124), t2, font=F_EC_TAG, fill=(203, 213, 225, int(242 * a_txt)))

        t3 = "OPEN HARDWARE  ·  REV-B.2  ·  CERN-OHL-S-2.0"
        w3 = dr.textlength(t3, font=F_EC_META)
        dr.text((cx - w3 / 2, y_bar + 174), t3, font=F_EC_META, fill=(125, 211, 252, int(235 * a_txt)))

    # Minimal-Line Frosted GitHub + QR CTA Card
    if a_card > 0.01:
        cw, ch = 840, 256
        x0 = cx - cw // 2
        y0 = 492 + lift_card
        dr.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=10, fill=(12, 17, 26, int(226 * a_card)), outline=(148, 163, 184, int(95 * a_card)), width=1)
        # Signature Minimal Line left accent bar
        dr.rectangle([x0, y0 + 18, x0 + 4, y0 + ch - 18], fill=(56, 189, 248, int(255 * a_card)))

        lx = x0 + 42
        dr.ellipse([lx, y0 + 42, lx + 8, y0 + 50], fill=(56, 189, 248, int(255 * a_card)))
        dr.text((lx + 16, y0 + 37), "OPEN SOURCE REPOSITORY", font=F_HUD_TAG, fill=(125, 211, 252, int(245 * a_card)))
        dr.text((lx, y0 + 74), "Schematics, Gerber & 3D Case", font=F_EC_CTA, fill=(248, 250, 252, int(255 * a_card)))
        dr.text((lx, y0 + 126), "github.com/deenqtt/usbc-pd-smart-psu", font=F_EC_URL, fill=(56, 189, 248, int(255 * a_card)))
        dr.text((lx, y0 + 172), "KiCad 9  ·  JLCPCB BOM/CPL  ·  Bambu Lab 3MF", font=F_EC_SPECS, fill=(148, 163, 184, int(238 * a_card)))

        # Divider line
        div_x = x0 + 575
        dr.line([(div_x, y0 + 28), (div_x, y0 + ch - 28)], fill=(148, 163, 184, int(75 * a_card)), width=1)

        # Real scannable QR code
        qx, qy = div_x + 48, y0 + 28
        dr.rounded_rectangle([qx - 8, qy - 8, qx + 180, qy + 180], radius=10, fill=(255, 255, 255, int(255 * a_card)))
        qr_a = qr_img.copy()
        if a_card < 0.99:
            alpha_band = qr_a.getchannel("A").point(lambda v: int(v * a_card))
            qr_a.putalpha(alpha_band)
        ov.alpha_composite(qr_a, (qx, qy))
        qt = "SCAN FOR GITHUB"
        qw = dr.textlength(qt, font=F_EC_QR_LBL)
        dr.text((qx + 86 - qw / 2, qy + 186), qt, font=F_EC_QR_LBL, fill=(148, 163, 184, int(240 * a_card)))


def render_overlay_frame(frame_idx: int, vo_timings: list[dict], qr_img: Image.Image) -> bytes:
    t = frame_idx / FPS
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    # Lower-left brand lockup on Shots 1..4 (fades in at 2.2s, out cleanly before Shot 5 at 23.2s)
    if 2.1 <= t <= 23.4:
        ll_a = window_alpha(t, 2.2, 23.3, 0.40, 0.35)
        draw_lower_left_brand(dr, t, ll_a)

    # Shot 1 (0–6s): USB-C PD Input anchored on J1 plug
    draw_minimal_hud_callout(
        dr, t, 2.35, 5.75,
        anchor_start=(745, 562), anchor_end=(712, 576),
        elbow=(595, 210), card_pos=(82, 138),
        tag="USB-C PD INPUT", title="5–20V · Up to 3A", sub="CH224A · 5A Fuse + SMBJ22A TVS",
        accent=(56, 189, 248), align_left_card=True, card_w=430,
    )

    # Shot 2 (6–12s): Live OLED + Safe Bench Output to DUT
    draw_minimal_hud_callout(
        dr, t, 7.35, 11.75,
        anchor_start=(430, 452), anchor_end=(458, 456),
        elbow=(335, 200), card_pos=(72, 128),
        tag="LIVE TELEMETRY", title='0.96" Dual-Color OLED', sub="Real-time V · A · W & OCP Limit",
        accent=(56, 189, 248), align_left_card=True, card_w=420,
    )
    draw_minimal_hud_callout(
        dr, t, 7.90, 11.75,
        anchor_start=(1525, 622), anchor_end=(1555, 618),
        elbow=(1370, 225), card_pos=(1412, 132),
        tag="SAFE BENCH OUTPUT", title="5–20V · Up to 60W", sub="Phoenix 5.08 mm · Clean Bring-Up",
        accent=(52, 211, 153), align_left_card=False, card_w=436,
    )

    # Shot 3 (12–16.5s): 0.4 ms Hardware e-Fuse Trip (appears right after 13.40s snap!)
    draw_minimal_hud_callout(
        dr, t, 13.55, 16.30,
        anchor_start=(518, 422), anchor_end=(535, 415),
        elbow=(675, 185), card_pos=(718, 120),
        tag="HARDWARE PROTECTION", title="0.4 ms e-Fuse Trip", sub="INA226 Latched Cutoff · Output Isolated",
        accent=(251, 146, 60), align_left_card=False, card_w=465,
    )

    # Shot 4 (16.5–23.5s): Exploded View — Bambu-Ready Shell + Rev-B.2 Dual -60V PCB
    draw_minimal_hud_callout(
        dr, t, 18.20, 22.15,
        anchor_start=(1055, 260), anchor_end=(1065, 268),
        elbow=(1228, 198), card_pos=(1404, 136),
        tag="ZERO-SUPPORT 3D CASE", title="Bambu-Ready Shell", sub="Parametric STL / 3MF · AMS Inlay",
        accent=(56, 189, 248), align_left_card=False, card_w=444,
    )
    draw_minimal_hud_callout(
        dr, t, 18.60, 22.15,
        anchor_start=(985, 622), anchor_end=(992, 626),
        elbow=(1208, 558), card_pos=(1404, 496),
        tag="REV-B.2 HARDWARE", title="Dual -60V e-Fuse PCB", sub="CH224A · INA226 · 5A Fuse · ESP32-C3",
        accent=(52, 211, 153), align_left_card=False, card_w=444,
    )

    # Shot 5 End Card (25.45..30.0s, No Logo + Scannable GitHub QR)
    draw_endcard(ov, dr, qr_img, t)

    # Indonesian Mute-Friendly Subtitle Bar (bottom-right, frame-locked to Charon VO!)
    for item in vo_timings:
        s_in = max(0.0, item["start"] - 0.15)
        s_out = item["end"] + 0.25
        # On Shot 5, let subtitle gracefully finish at 28.8s (readable even during end-card, or keep low & clear)
        if item["shot"] == 5:
            s_out = min(s_out, 25.45)  # fade cleanly right before blurred end-card takes center stage!
        sub_a = window_alpha(t, s_in, s_out, 0.22, 0.24)
        if sub_a > 0.01:
            draw_subtitle_id(dr, item["id"], sub_a)
            break

    # Opening 0.35s fade-in from black & closing 0.50s fade-out to black
    if t < 0.35:
        fa = 1.0 - ease_out_cubic(t / 0.35)
        ov.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * fa))))
    elif t > 29.50:
        fa = ease_in_out((t - 29.50) / 0.50)
        ov.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * fa))))

    return ov.tobytes()


def main() -> None:
    timings_data = json.loads((CHARON_DIR / "vo_timings_v3.json").read_text())
    vo_timings = timings_data["timings"]
    audio_wav = CHARON_DIR / "master_mix_v3_charon.wav"
    qr_img = make_qr_image()

    # Backup previous v2 master if present and not yet backed up
    prev_bak = RENDERS_DIR / "film_v2_prev.mp4"
    if FINAL_MP4.exists() and not prev_bak.exists():
        shutil.copy2(FINAL_MP4, prev_bak)

    # Build FFmpeg command:
    # Inputs 0..4: shot1.mp4 .. shot5.mp4 (shot5 extended +2.0s by cloning last calm frame)
    # Input 5: rawvideo RGBA 1920x1080 @ 30fps overlay stream piped from Python
    # Input 6: master_mix_v3_charon.wav (30.000s, 48kHz stereo, -16.0 LUFS)
    # Filtergraph also applies smooth blur crossfade on Shot 5 from t=25.25..26.05s for the end-card backdrop!
    fc = (
        "[0:v]setpts=PTS-STARTPTS[v0];"
        "[1:v]setpts=PTS-STARTPTS[v1];"
        "[2:v]setpts=PTS-STARTPTS[v2];"
        "[3:v]setpts=PTS-STARTPTS[v3];"
        "[4:v]tpad=stop_mode=clone:stop_duration=2.0,trim=duration=6.5,setpts=PTS-STARTPTS[v4];"
        "[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0,fps=30,format=yuva420p[base_sharp];"
        "[base_sharp]split=2[bs][bb];"
        "[bb]gblur=sigma=12:enable='gte(t,25.0)',fade=t=in:st=25.25:d=0.75:alpha=1[blur_fade];"
        "[bs][blur_fade]overlay=0:0:shortest=1:enable='gte(t,25.20)'[bg_graded];"
        "[bg_graded][5:v]overlay=0:0:shortest=1,format=yuv420p[vout]"
    )

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(RENDERS_DIR / "shot1.mp4"),
        "-i", str(RENDERS_DIR / "shot2.mp4"),
        "-i", str(RENDERS_DIR / "shot3.mp4"),
        "-i", str(RENDERS_DIR / "shot4.mp4"),
        "-i", str(RENDERS_DIR / "shot5.mp4"),
        "-thread_queue_size", "64", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(audio_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "6:a",
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
        "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        "-t", "30.000",
        str(FINAL_MP4),
    ]

    print(f"Streaming {TOTAL_FRAMES} Full HD 1080p RGBA HUD/Subtitle/EndCard frames into FFmpeg...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for fidx in range(TOTAL_FRAMES):
            proc.stdin.write(render_overlay_frame(fidx, vo_timings, qr_img))
            if (fidx + 1) % 150 == 0:
                print(f"  rendered {fidx + 1}/{TOTAL_FRAMES} frames ({(fidx + 1) / FPS:.1f}s)")
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg exited with code {rc}")
    print(f"OK Master written: {FINAL_MP4} ({FINAL_MP4.stat().st_size / 1e6:.2f} MB)")

    # Extract 7 QA frames + 3x2 contact sheet
    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa_points = [
        ("v3_01_usbc_hud.png", 3.6, "Shot 1 · 00:03.6 · USB-C PD Input HUD + Sub ID"),
        ("v3_02_live_dut.png", 9.4, "Shot 2 · 00:09.4 · Live OLED & DUT HUD + Sub ID"),
        ("v3_03_ocp_trip.png", 14.8, "Shot 3 · 00:14.8 · 0.4 ms e-Fuse Trip HUD + Sub ID"),
        ("v3_04_explode_hud.png", 20.0, "Shot 4 · 00:20.0 · Exploded Rev-B.2 HUD + Sub ID"),
        ("v3_05_hero_pull.png", 24.4, "Shot 5 · 00:24.4 · Connected Bench Hero + Sub ID"),
        ("v3_06_endcard_qr.png", 27.6, "Shot 5 · 00:27.6 · No-Logo GitHub QR End-Card"),
    ]
    tiles = []
    for fname, ts, cap in qa_points:
        p = QA_DIR / fname
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(FINAL_MP4), "-frames:v", "1", str(p)],
            check=True,
        )
        im = Image.open(p).convert("RGB").resize((640, 360), Image.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 326, 640, 360], fill=(10, 14, 22))
        dr.text((12, 333), cap, font=load_font("JetBrainsMono-Variable.ttf", 13, 500), fill=(226, 232, 240))
        tiles.append(im)

    sheet = Image.new("RGB", (1960, 820), (14, 18, 26))
    drs = ImageDraw.Draw(sheet)
    drs.text((20, 18), "USB-C PD SMART PSU (v3 FINAL) — 1080p · Font E (Chakra Petch) · Minimal Line HUD · Sub ID · Gemini Charon EN", font=load_font("ChakraPetch-SemiBold.ttf", 26), fill=(248, 250, 252))
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, 3)
        sheet.paste(tile, (20 + c * 646, 72 + r * 368))
    cs_path = RENDERS_DIR / "qa_contact_sheet_v3_final.png"
    sheet.save(cs_path)
    print(f"OK QA contact sheet: {cs_path}")


if __name__ == "__main__":
    main()
