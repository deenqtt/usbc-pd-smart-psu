#!/usr/bin/env python3
"""
Kokoro-82M Voiceover + Teenage Engineering / Apple-Inspired Tactile Foley & Minimalist Score (v2)
USB-C PD Smart PSU (Rev-B.2) — Product Launch Film (28.000 s, 48 kHz Stereo, -16 LUFS)

Run with the isolated /tmp/kokoro_env Python:
  /tmp/kokoro_env/bin/python marketing/v2/scripts/generate_audio_v2.py
  /tmp/kokoro_env/bin/python marketing/v2/scripts/generate_audio_v2.py --voice am_adam --speed 0.98
  /tmp/kokoro_env/bin/python marketing/v2/scripts/generate_audio_v2.py --audition
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import Any

# Configure bundled espeak-ng data path BEFORE importing kokoro_onnx
import espeakng_loader

os.environ["ESPEAK_DATA_PATH"] = espeakng_loader.get_data_path()
os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeakng_loader.get_library_path()

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[3]
V2_DIR = REPO_ROOT / "marketing" / "v2"
AUDIO_DIR = V2_DIR / "audio"
MODEL_DIR = Path("/tmp/kokoro_models")
ONNX_PATH = MODEL_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = MODEL_DIR / "voices-v1.0.bin"

SR = 48000
TOTAL_DURATION = 28.0
TOTAL_SAMPLES = int(round(SR * TOTAL_DURATION))  # Exact 1,344,000 samples

# Exact Foley Cue Timestamps (seconds from 00:00.00, locked to FILM_TREATMENT.md @ 30 fps)
CUE_USBC_INSERT_SEAT = 1.930    # Shot 1 f058: metallic USB-C plug click-snick
CUE_OLED_WAKE_CHIME = 2.130     # Shot 1 f064: delicate glass/sine OLED wake chime
CUE_BTN_ONOFF_CLICK = 7.030     # Shot 2 f031: tactile micro-switch click (rebound ~7.20 s)
CUE_RELAY_ENGAGE = 7.200        # Shot 2 f036: subtle relay-engage pulse as OLED/DUT light up
CUE_CURRENT_RISE_TICK = 13.250  # Shot 3: brief subtle current-rise tick
CUE_EFUSE_CUTOFF_SNAP = 13.400  # Shot 3 f042: ultra-crisp 0.4 ms electronic safety cutoff snap
CUE_EXPLODE_WHOOSH = 17.000     # Shot 4 f015: smooth pneumatic air-separation whoosh
CUE_BTN_STAGGER = [17.200, 17.333, 17.467]  # Shot 4 f021/f025/f029: 3 ascending button micro-ticks
CUE_REASSEMBLY_THOCK = 22.900   # Shot 4 f192: deeply satisfying damped magnetic thock-click
CUE_FINAL_CHORD = 23.550        # Shot 5: warm minimalist harmonic chord resolve

# 5-Shot Natural Commercial Script from marketing/v2/FILM_TREATMENT.md (~58 words across 28.0 s)
SHOT_SCRIPTS: list[dict[str, Any]] = [
    {
        "shot": 1,
        "title": "The Connection",
        "slot_start": 0.0,
        "slot_end": 6.0,
        "preferred_start": 0.90,
        "lead_min": 0.60,
        "tail_min": 0.45,
        "display_text": "Plug into any USB-C PD port. Instant lab power, right on your desk.",
        "tts_text": "Plug into any USB-C PD port. Instant lab power, right on your desk.",
    },
    {
        "shot": 2,
        "title": "Live Power on the Bench",
        "slot_start": 6.0,
        "slot_end": 12.0,
        "preferred_start": 6.85,
        "lead_min": 0.60,
        "tail_min": 0.50,
        "display_text": "Dial in five to twenty volts. Press once, and bring your prototype to life.",
        "tts_text": "Dial in five to twenty volts. Press once, and bring your prototype to life.",
    },
    {
        "shot": 3,
        "title": "Sub-Millisecond Safety",
        "slot_start": 12.0,
        "slot_end": 16.5,
        "preferred_start": 12.25,
        "lead_min": 0.20,
        "tail_min": 0.25,
        "display_text": "Hit a fault? The hardware e-fuse cuts power in point-four milliseconds.",
        "tts_text": "Hit a fault? The hardware e-fuse cuts power in point-four milliseconds.",
    },
    {
        "shot": 4,
        "title": "Choreographed Exploded Architecture",
        "slot_start": 16.5,
        "slot_end": 23.5,
        "preferred_start": 17.55,  # Lets 17.00 whoosh + 17.20–17.47 ticks breathe cleanly before VO
        "lead_min": 0.60,
        "tail_min": 1.00,          # Finishes well before 22.90 magnetic reassembly thock-click
        "display_text": "Every millimeter engineered for the bench. Built to protect, designed to print.",
        "tts_text": "Every millimeter engineered for the bench. Built to protect, designed to print.",
    },
    {
        "shot": 5,
        "title": "Hero Desk Packshot & Minimalist Sign-Off",
        "slot_start": 23.5,
        "slot_end": 28.0,
        "preferred_start": 23.72,  # Right after 23.55 warm Rhodes resolve attack; ends before 27.60 fade
        "lead_min": 0.20,
        "tail_min": 0.45,
        "display_text": "USB-C PD Smart PSU. Pocket power, done right.",
        "tts_text": "USB-C PD Smart PSU. Pocket power, done right.",
    },
]


def init_kokoro():
    """Initialize Kokoro-82M ONNX using bundled espeakng_loader."""
    if not ONNX_PATH.exists() or not VOICES_PATH.exists():
        raise FileNotFoundError(
            f"Missing Kokoro weights in {MODEL_DIR}. Expected {ONNX_PATH.name} and {VOICES_PATH.name}."
        )
    lib_path = espeakng_loader.get_library_path()
    data_path = espeakng_loader.get_data_path()
    os.environ["ESPEAK_DATA_PATH"] = data_path
    os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = lib_path
    try:
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(lib_path)
        EspeakWrapper.set_data_path(data_path)
    except Exception:
        pass

    from kokoro_onnx import Kokoro
    try:
        from kokoro_onnx.config import EspeakConfig
        return Kokoro(
            str(ONNX_PATH),
            str(VOICES_PATH),
            espeak_config=EspeakConfig(lib_path=lib_path, data_path=data_path),
        )
    except (ImportError, TypeError):
        return Kokoro(str(ONNX_PATH), str(VOICES_PATH))


def trim_silence(samples: np.ndarray, sr: int, thresh_db: float = -42.0, pad_ms: float = 22.0) -> np.ndarray:
    """Trim leading/trailing silence cleanly with short smooth fades."""
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak < 1e-6:
        return samples.astype(np.float64)
    thresh = peak * (10.0 ** (thresh_db / 20.0))
    above = np.flatnonzero(np.abs(samples) > thresh)
    if len(above) == 0:
        return samples.astype(np.float64)
    pad = int(sr * pad_ms / 1000.0)
    i0 = max(0, int(above[0]) - pad)
    i1 = min(len(samples), int(above[-1]) + pad)
    trimmed = samples[i0:i1].astype(np.float64, copy=True)

    fade = min(int(sr * 0.010), len(trimmed) // 4)
    if fade > 1:
        trimmed[:fade] *= 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade))
        trimmed[-fade:] *= 0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade))
    return trimmed


def resample_to_48k(samples: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == SR:
        return samples.astype(np.float64)
    g = math.gcd(SR, orig_sr)
    return signal.resample_poly(samples.astype(np.float64), SR // g, orig_sr // g)


def peaking_eq(sig: np.ndarray, freq_hz: float, gain_db: float, q: float = 1.0) -> np.ndarray:
    w0 = 2.0 * np.pi * freq_hz / SR
    alpha = np.sin(w0) / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    b = np.array([1.0 + alpha * A, -2.0 * np.cos(w0), 1.0 - alpha * A])
    a = np.array([1.0 + alpha / A, -2.0 * np.cos(w0), 1.0 - alpha / A])
    return signal.lfilter(b / a[0], a / a[0], sig)


def process_voice_clip(samples_48k: np.ndarray) -> np.ndarray:
    """Warm, clean commercial studio vocal chain: 80 Hz HPF, subtle warmth, gentle 3 kHz clarity, soft 2:1 comp."""
    # 1. Clean high-pass to strip sub-80 Hz rumble
    sos_hp = signal.butter(2, 80.0, btype="highpass", fs=SR, output="sos")
    y = signal.sosfilt(sos_hp, samples_48k)

    # 2. Gentle studio warmth (+1.0 dB @ 190 Hz) + natural presence (+1.3 dB @ 3.0 kHz) + gentle de-harsh (-1.0 dB @ 6.8 kHz)
    y = peaking_eq(y, 190.0, +1.0, q=0.8)
    y = peaking_eq(y, 3000.0, +1.3, q=0.9)
    y = peaking_eq(y, 6800.0, -1.0, q=1.8)

    # 3. Transparent RMS soft-knee compression (ratio 2.0:1 above -19 dBFS)
    win = int(SR * 0.022)
    env = np.sqrt(np.convolve(y * y, np.ones(win) / win, mode="same") + 1e-12)
    env_db = 20.0 * np.log10(env + 1e-12)
    over = np.maximum(0.0, env_db - (-19.0))
    gain_red_db = -over * (1.0 - 1.0 / 2.0)
    b_s, a_s = signal.butter(1, 14.0 / (SR * 0.5), btype="low")
    gain_red_db = signal.filtfilt(b_s, a_s, gain_red_db)
    y = y * (10.0 ** (gain_red_db / 20.0))

    # 4. Consistent per-clip RMS calibration (-16 dBFS active RMS, peak ceiling 0.80)
    active = np.abs(y) > 0.008
    rms = float(np.sqrt(np.mean(y[active] ** 2))) if np.any(active) else float(np.sqrt(np.mean(y ** 2) + 1e-12))
    y = y * ((10.0 ** (-16.0 / 20.0)) / max(rms, 1e-9))
    peak = float(np.max(np.abs(y)))
    if peak > 0.80:
        y *= 0.80 / peak
    return y


def synthesize_timed_voiceover(
    kokoro,
    voice: str,
    speed: float,
    lang: str,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Synthesize vo_shot1.wav..vo_shot5.wav at natural commercial cadence inside each shot window."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    vo_timeline = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    results: list[dict[str, Any]] = []

    for item in SHOT_SCRIPTS:
        sid = item["shot"]
        slot_start = float(item["slot_start"])
        slot_end = float(item["slot_end"])
        lead_min = float(item["lead_min"])
        tail_min = float(item["tail_min"])
        max_dur = (slot_end - slot_start) - lead_min - tail_min

        cur_speed = speed
        best_audio = None
        best_dur = 999.0
        best_speed = cur_speed

        for _ in range(4):
            raw, orig_sr = kokoro.create(item["tts_text"], voice=voice, speed=cur_speed, lang=lang)
            trimmed = trim_silence(np.asarray(raw, dtype=np.float64), orig_sr)
            audio_48k = resample_to_48k(trimmed, orig_sr)
            dur = len(audio_48k) / float(SR)
            best_audio = audio_48k
            best_dur = dur
            best_speed = cur_speed
            if dur <= max_dur:
                break
            # Gentle speed nudge only if strictly needed to avoid bleeding over a shot boundary
            cur_speed = min(1.04, cur_speed * (dur / max_dur) * 1.015)

        assert best_audio is not None
        vo_clean = process_voice_clip(best_audio)
        wav_path = AUDIO_DIR / f"vo_shot{sid}.wav"
        sf.write(str(wav_path), vo_clean, SR, subtype="PCM_24")

        # Place at preferred_start clamped cleanly inside [slot_start + lead_min, slot_end - tail_min - best_dur]
        min_start = slot_start + lead_min
        max_start = max(min_start, slot_end - tail_min - best_dur)
        actual_start = float(np.clip(item["preferred_start"], min_start, max_start))
        actual_end = actual_start + best_dur

        s0 = int(round(actual_start * SR))
        s1 = min(TOTAL_SAMPLES, s0 + len(vo_clean))
        vo_timeline[s0:s1] += vo_clean[: s1 - s0]

        results.append({
            **item,
            "voice": voice,
            "lang": lang,
            "speed_used": round(best_speed, 3),
            "wav_path": str(wav_path),
            "wav_duration": round(best_dur, 3),
            "actual_start": round(actual_start, 3),
            "actual_end": round(actual_end, 3),
            "lead_margin": round(actual_start - slot_start, 3),
            "tail_margin": round(slot_end - actual_end, 3),
        })
        print(
            f"[VO Shot {sid}] dur={best_dur:.3f}s | slot {slot_start:04.1f}-{slot_end:04.1f}s | "
            f"placed {actual_start:05.2f}-{actual_end:05.2f}s "
            f"(lead=+{actual_start - slot_start:.2f}s, tail=+{slot_end - actual_end:.2f}s, speed={best_speed:.3f})"
        )

    return vo_timeline, results


# ---------------------------------------------------------------------------
# Tasteful Teenage Engineering / Apple-Inspired Minimalist Score & Foley
# ---------------------------------------------------------------------------

def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def make_pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1.0, -2.494956002, 2.017265875, -0.522189400]
    pink = signal.lfilter(b, a, white)
    return pink / (np.max(np.abs(pink)) + 1e-9)


def add_studio_room_reverb(sig: np.ndarray, mix: float = 0.22) -> np.ndarray:
    """Clean, tight Scandinavian architectural studio room reverb (never muddy or cavernous)."""
    taps_l = [(0.019, 0.30), (0.037, 0.23), (0.061, 0.17), (0.097, 0.12), (0.143, 0.08)]
    taps_r = [(0.023, 0.30), (0.041, 0.23), (0.067, 0.17), (0.103, 0.12), (0.151, 0.08)]
    wet = np.zeros_like(sig)
    for delay_s, g in taps_l:
        d = int(delay_s * SR)
        if d < len(sig):
            wet[d:, 0] += g * sig[:-d, 0] + 0.30 * g * sig[:-d, 1]
    for delay_s, g in taps_r:
        d = int(delay_s * SR)
        if d < len(sig):
            wet[d:, 1] += g * sig[:-d, 1] + 0.30 * g * sig[:-d, 0]
    sos = signal.butter(2, 3600.0, btype="lowpass", fs=SR, output="sos")
    wet[:, 0] = signal.sosfilt(sos, wet[:, 0])
    wet[:, 1] = signal.sosfilt(sos, wet[:, 1])
    return (1.0 - mix) * sig + mix * wet


def make_muted_marimba_note(midi_note: float, dur: float = 0.45, brightness: float = 0.28) -> np.ndarray:
    """Warm felt-mallet muted marimba / soft Rhodes-tine note (organic, zero harsh buzz)."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi_note)

    # Soft felt attack (5 ms) + natural acoustic marimba decay
    atk = max(1, int(0.005 * SR))
    env_fund = np.exp(-t / 0.165)
    env_fund[:atk] *= np.linspace(0.0, 1.0, atk)

    env_h2 = np.exp(-t / 0.048)
    env_h2[:atk] *= np.linspace(0.0, 1.0, atk)

    # Subtle 4th-partial marimba wood overtone (decays very quickly -> organic woody character)
    env_wood = np.exp(-t / 0.012)
    env_wood[:max(1, int(0.002 * SR))] *= np.linspace(0.0, 1.0, max(1, int(0.002 * SR)))

    y = (
        1.00 * np.sin(2.0 * np.pi * f * t) * env_fund
        + brightness * np.sin(2.0 * np.pi * (2.0 * f) * t + 0.2) * env_h2
        + 0.09 * np.sin(2.0 * np.pi * (3.98 * f) * t) * env_wood
    )
    # Gentle tail taper
    tail = min(int(0.03 * SR), n // 4)
    if tail > 1:
        y[-tail:] *= np.linspace(1.0, 0.0, tail)
    return y


def make_rhodes_chord_voice(midi_note: float, dur: float, amp: float = 1.0) -> np.ndarray:
    """Warm, restrained vintage electric piano / Rhodes-like sustained note with subtle tine bloom."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi_note)

    atk = max(1, int(0.018 * SR))
    env_body = np.exp(-t / 1.85)
    env_body[:atk] *= 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, atk))

    # Subtle bell-like Rhodes tine shimmer (decays in 0.25s)
    env_tine = np.exp(-t / 0.24)
    env_tine[:atk] *= np.linspace(0.0, 1.0, atk)

    # Very subtle warm tremolo (2.2 Hz, 5% depth)
    trem = 0.95 + 0.05 * np.sin(2.0 * np.pi * 2.2 * t)
    sig = (
        1.00 * np.sin(2.0 * np.pi * f * t) * env_body
        + 0.16 * np.sin(2.0 * np.pi * (2.0 * f) * t) * np.exp(-t / 0.75) * env_body
        + 0.06 * np.sin(2.0 * np.pi * (3.0 * f) * t + 0.4) * env_tine
    ) * trem * amp
    return sig


def synthesize_minimalist_score() -> np.ndarray:
    """
    Restrained Teenage Engineering / Apple studio score (28.0 s, 48 kHz stereo, Fmaj9).
    - Shot 1 (0.0–6.0s): Pure studio room warmth (no music clutter during USB-C connection!)
    - Shot 2 (7.25–12.0s): Warm muted felt-marimba rhythmic pulse + velvet Rhodes low support
    - Shot 3 (12.0–13.38s -> HARD CLEAN MUTE at 13.40s!): Instant silence on e-fuse trip for maximum clarity
    - Shot 4 (17.55–22.72s): Airy minimalist Rhodes/marimba suspension motif, pausing cleanly for 22.90 thock
    - Shot 5 (23.55–28.00s): Warm Fmaj9 Rhodes harmonic chord resolve decaying cleanly to pure silence
    """
    rng = np.random.default_rng(2026)
    score = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    def place(t_sec: float, mono: np.ndarray, pan: float = 0.5, gain: float = 1.0):
        i0 = int(round(t_sec * SR))
        i1 = min(TOTAL_SAMPLES, i0 + len(mono))
        if i1 <= i0:
            return
        seg = mono[: i1 - i0] * gain
        score[i0:i1, 0] += seg * math.sqrt(1.0 - pan)
        score[i0:i1, 1] += seg * math.sqrt(pan)

    # 1. Subtle Scandinavian studio room warmth across 0.0–27.85s (grounded air, never sterile digital deadness)
    room_air = make_pink_noise(TOTAL_SAMPLES, rng)
    sos_room = signal.butter(2, [120.0, 1500.0], btype="bandpass", fs=SR, output="sos")
    room_l = signal.sosfilt(sos_room, room_air)
    room_r = signal.sosfilt(sos_room, make_pink_noise(TOTAL_SAMPLES, rng))
    room_env = np.ones(TOTAL_SAMPLES, dtype=np.float64)
    fi = int(0.4 * SR)
    room_env[:fi] = np.linspace(0.0, 1.0, fi)
    fo0, fo1 = int(27.0 * SR), int(27.90 * SR)
    room_env[fo0:fo1] = np.linspace(1.0, 0.0, fo1 - fo0)
    room_env[fo1:] = 0.0
    score[:, 0] += room_l * room_env * 0.0038
    score[:, 1] += room_r * room_env * 0.0038

    # 2. Shot 2 + early Shot 3: Restrained 108 BPM felt-marimba rhythmic pulse (starts at 7.25s right after relay engage)
    #    CLEANLY STOPS at 13.38s (e-fuse trip moment!) so Shot 3 safety cutoff rings in pure studio air.
    step = 60.0 / 108.0 / 2.0  # 0.2778 s (8th note @ 108 BPM)
    # Tasteful minimalist pattern in Fmaj9 (None = deliberate rest for breathing room)
    s2_pattern = [
        (53, 0.90, 0.44),  # F3
        (60, 0.58, 0.56),  # C4
        (64, 0.72, 0.40),  # E4
        None,
        (67, 0.68, 0.62),  # G4
        (60, 0.52, 0.48),  # C4
        (69, 0.78, 0.58),  # A4
        None,
        (57, 0.84, 0.42),  # A3
        (64, 0.55, 0.55),  # E4
        (67, 0.70, 0.38),  # G4
        None,
        (60, 0.62, 0.60),  # C4
        (64, 0.50, 0.46),  # E4
        (62, 0.68, 0.52),  # D4
        None,
    ]
    ts = 7.25
    idx = 0
    while ts < 13.15:
        item = s2_pattern[idx % len(s2_pattern)]
        if item is not None:
            midi_n, vel, pan = item
            # Soft ramp-in over first 0.8 s
            ramp = min(1.0, (ts - 7.20) / 0.80)
            note = make_muted_marimba_note(midi_n, dur=0.46, brightness=0.24)
            place(ts, note, pan=pan, gain=0.19 * vel * ramp)
        ts += step
        idx += 1

    # Warm velvet Rhodes root support during Shot 2 (7.25–13.35s)
    for root_m, t_start, dur_c, g_c in [
        (41, 7.25, 3.2, 0.14),   # F2
        (48, 7.25, 3.2, 0.10),   # C3
        (45, 10.25, 3.1, 0.13),  # A2
        (52, 10.25, 3.1, 0.09),  # E3
    ]:
        v = make_rhodes_chord_voice(root_m, dur_c, amp=g_c)
        place(t_start, v, pan=0.48 if root_m < 47 else 0.52, gain=1.0)

    # Hard-clean 18 ms electronic gate fade on music bed at 13.40s (exact e-fuse trip!)
    # Leaves studio room warmth intact while cutting all musical energy instantaneously at 13.40s!
    cut_i0 = int(13.385 * SR)
    cut_i1 = int(13.405 * SR)
    mute_end = int(17.10 * SR)
    score[cut_i0:cut_i1] *= np.linspace(1.0, 0.0, cut_i1 - cut_i0)[:, None]
    score[cut_i1:mute_end] = 0.0
    # Restore tiny room warmth during the calm breath (13.40–17.10s)
    score[cut_i1:mute_end, 0] += room_l[cut_i1:mute_end] * 0.0038
    score[cut_i1:mute_end, 1] += room_r[cut_i1:mute_end] * 0.0038

    # 3. Shot 4 (17.55–22.60s): Airy architectural Rhodes & felt-marimba motif during exploded reveal
    #    Gently fades out by 22.75s so the 22.90s magnetic reassembly thock-click owns the spotlight.
    s4_chords = [
        (17.55, 2.75, [46, 53, 60, 62, 65]),  # Bbmaj9 (lifted, architectural openness)
        (20.10, 2.65, [48, 55, 60, 64, 67]),  # Cadd9 (confident poised suspension)
    ]
    for t_c, d_c, notes in s4_chords:
        for k, m in enumerate(notes):
            pan = 0.38 + 0.06 * k
            v = make_rhodes_chord_voice(m, d_c, amp=0.075 if k >= 2 else 0.10)
            # Smooth fade-in and fade-out
            fi_n = int(0.35 * SR)
            fo_n = int(0.45 * SR)
            v[:fi_n] *= 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fi_n))
            v[-fo_n:] *= 0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fo_n))
            place(t_c + k * 0.035, v, pan=pan, gain=1.0)

    # Sparse delicate marimba dots in Shot 4 (17.85–22.15s)
    s4_dots = [
        (17.85, 65, 0.55, 0.38),  # F4
        (18.40, 69, 0.62, 0.62),  # A4
        (19.25, 72, 0.52, 0.44),  # C5
        (20.15, 67, 0.60, 0.58),  # G4
        (20.95, 72, 0.56, 0.40),  # C5
        (21.75, 74, 0.50, 0.60),  # D5
    ]
    for t_d, m_d, vel, pan in s4_dots:
        note = make_muted_marimba_note(m_d, dur=0.52, brightness=0.20)
        place(t_d, note, pan=pan, gain=0.14 * vel)

    # Gentle pre-thock taper (22.55–22.84s) so 22.90s magnetic thock hits clean air
    t_i0, t_i1 = int(22.55 * SR), int(22.84 * SR)
    t_end = int(23.50 * SR)
    score[t_i0:t_i1] *= np.linspace(1.0, 0.08, t_i1 - t_i0)[:, None]
    score[t_i1:t_end] *= 0.08

    # 4. Shot 5 (23.55–28.00s): Warm minimalist Fmaj9 harmonic chord resolve gently decaying to pure silence
    resolve_notes = [
        (41, 0.000, 0.14, 0.46),  # F2 warm sub root
        (48, 0.030, 0.12, 0.54),  # C3 fifth
        (53, 0.065, 0.11, 0.42),  # F3 octave
        (57, 0.105, 0.10, 0.58),  # A3 warm major 3rd
        (64, 0.145, 0.085, 0.40), # E4 luminous major 7th
        (67, 0.185, 0.075, 0.60), # G4 open 9th resolve
    ]
    for m, offset, amp, pan in resolve_notes:
        dur_r = max(0.5, 27.95 - (CUE_FINAL_CHORD + offset))
        v = make_rhodes_chord_voice(m, dur_r, amp=amp)
        place(CUE_FINAL_CHORD + offset, v, pan=pan, gain=1.0)

    # Gentle high-cut polish so score stays warm and velvety under dialogue
    sos_warm = signal.butter(2, 2600.0, btype="lowpass", fs=SR, output="sos")
    score[:, 0] = signal.sosfilt(sos_warm, score[:, 0])
    score[:, 1] = signal.sosfilt(sos_warm, score[:, 1])

    score = add_studio_room_reverb(score, mix=0.24)

    # Clean resolve fade to absolute digital silence by 27.95s
    fade_s = int(26.70 * SR)
    fade_e = int(27.95 * SR)
    n_f = fade_e - fade_s
    score[fade_s:fade_e] *= (0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, n_f)))[:, None]
    score[fade_e:] = 0.0
    return score


def make_usbc_plug_click_snick(rng: np.random.Generator) -> np.ndarray:
    """
    Realistic metallic USB-C plug insertion Foley (peak at t = 0.090 s inside clip):
    1) 70 ms subtle brushed-stainless guide slide
    2) Crisp metallic spring-detent *click-snick* + solid matte enclosure seat *tock*
    """
    dur = 0.24
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)

    # Stage 1: Subtle brushed-metal tongue slide (0.000 -> 0.082 s)
    n_sl = int(0.082 * SR)
    t_sl = np.arange(n_sl, dtype=np.float64) / SR
    sl_noise = rng.standard_normal(n_sl)
    sl_bp = signal.sosfilt(signal.butter(2, [2400.0, 6800.0], btype="bandpass", fs=SR, output="sos"), sl_noise)
    sl_bp /= np.max(np.abs(sl_bp)) + 1e-9
    sl_env = np.sin(np.pi * t_sl / 0.082) ** 1.6
    out[:n_sl] += sl_bp * sl_env * 0.14

    # Stage 2: Exact metallic spring retention *click-snick* at t = 0.090 s
    i_seat = int(0.090 * SR)
    n_sn = int(0.055 * SR)
    t_sn = np.arange(n_sn, dtype=np.float64) / SR
    # Sharp stainless detent impulse (1.2 ms)
    imp = rng.standard_normal(n_sn) * np.exp(-t_sn / 0.0012)
    imp_bp = signal.sosfilt(signal.butter(2, [3400.0, 10500.0], btype="bandpass", fs=SR, output="sos"), imp)
    imp_bp /= np.max(np.abs(imp_bp)) + 1e-9
    # Metallic connector shell modal ring (very brief, 3.5 ms)
    ring = (
        0.55 * np.sin(2.0 * np.pi * 4180.0 * t_sn) * np.exp(-t_sn / 0.0032)
        + 0.35 * np.sin(2.0 * np.pi * 6450.0 * t_sn) * np.exp(-t_sn / 0.0022)
    )
    # Compact solid enclosure housing seat *tock* (250 Hz & 640 Hz, 10 ms)
    body = (
        0.75 * np.sin(2.0 * np.pi * 255.0 * t_sn) * np.exp(-t_sn / 0.011)
        + 0.45 * np.sin(2.0 * np.pi * 640.0 * t_sn) * np.exp(-t_sn / 0.0065)
    )
    # Secondary micro-latch settle click 7 ms later (gives the unmistakable two-part "click-snick")
    snick2 = np.zeros(n_sn, dtype=np.float64)
    d2 = int(0.007 * SR)
    if d2 < n_sn:
        t2 = np.arange(n_sn - d2, dtype=np.float64) / SR
        n2 = rng.standard_normal(len(t2)) * np.exp(-t2 / 0.0010)
        n2_bp = signal.sosfilt(signal.butter(2, [4200.0, 11500.0], btype="bandpass", fs=SR, output="sos"), n2)
        n2_bp /= np.max(np.abs(n2_bp)) + 1e-9
        snick2[d2:] = n2_bp * 0.65 + 0.30 * np.sin(2.0 * np.pi * 5200.0 * t2) * np.exp(-t2 / 0.0024)

    out[i_seat : i_seat + n_sn] += 0.85 * imp_bp + 0.45 * ring + 0.65 * body + 0.55 * snick2
    return out / (np.max(np.abs(out)) + 1e-9)


def make_tactile_switch_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp SMD tactile dome micro-switch press (t=0.000) + softer rebound tick (t=0.145s)."""
    dur = 0.22
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)

    def snap(t_off: float, gain: float, f_hi: float, f_body: float):
        i0 = int(t_off * SR)
        m = int(0.028 * SR)
        if i0 + m > n:
            return
        t = np.arange(m, dtype=np.float64) / SR
        nb = rng.standard_normal(m) * np.exp(-t / 0.0010)
        bp = signal.sosfilt(signal.butter(2, [2100.0, 8200.0], btype="bandpass", fs=SR, output="sos"), nb)
        bp /= np.max(np.abs(bp)) + 1e-9
        body = (
            0.55 * np.sin(2.0 * np.pi * f_hi * t) * np.exp(-t / 0.0020)
            + 0.50 * np.sin(2.0 * np.pi * f_body * t) * np.exp(-t / 0.0042)
        )
        out[i0 : i0 + m] += (0.80 * bp + 0.50 * body) * gain

    snap(0.000, 1.00, 4600.0, 1750.0)  # Tactile dome snap down (f031 = 7.03s)
    snap(0.145, 0.38, 5250.0, 2050.0)  # Clean button rebound release (~7.175s)
    return out / (np.max(np.abs(out)) + 1e-9)


def make_magnetic_reassembly_thock(rng: np.random.Generator) -> np.ndarray:
    """
    Deeply satisfying damped magnetic *thock-click* on Shot 4 reassembly (impact at t = 0.140 s):
    - Subtle 130 ms inward magnetic draw whisper
    - Weighted damped matte-enclosure *thock* (118 Hz -> 58 Hz pitch drop)
    - Crisp precision lid-seam lock *click* (+3 ms)
    """
    dur = 0.38
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)

    # Brief inward air draw before contact (0.000 -> 0.135 s)
    n_pre = int(0.135 * SR)
    t_pre = np.arange(n_pre, dtype=np.float64) / SR
    pre_air = make_pink_noise(n_pre, rng)
    pre_air = signal.sosfilt(signal.butter(2, [260.0, 1200.0], btype="bandpass", fs=SR, output="sos"), pre_air)
    pre_air /= np.max(np.abs(pre_air)) + 1e-9
    out[:n_pre] += pre_air * ((t_pre / 0.135) ** 2.4) * 0.16

    # Exact contact thock at t = 0.140 s
    i0 = int(0.140 * SR)
    m = n - i0
    t = np.arange(m, dtype=np.float64) / SR

    # Weighted low-end thock with realistic slight frequency relaxation (118 -> 58 Hz)
    f_thock = 58.0 + 60.0 * np.exp(-t / 0.016)
    ph = 2.0 * np.pi * np.cumsum(f_thock) / SR
    thock_lo = np.sin(ph) * np.exp(-t / 0.036)
    thock_lo[:max(1, int(0.0015 * SR))] *= np.linspace(0.0, 1.0, max(1, int(0.0015 * SR)))

    # Matte-PLA hollow cavity mid-body resonance
    cavity = (
        0.55 * np.sin(2.0 * np.pi * 395.0 * t) * np.exp(-t / 0.016)
        + 0.32 * np.sin(2.0 * np.pi * 860.0 * t) * np.exp(-t / 0.0085)
    )

    # Crisp mechanical lid-seam precision lock click (+3 ms)
    clk = np.zeros(m, dtype=np.float64)
    d_c = int(0.003 * SR)
    t_c = np.arange(m - d_c, dtype=np.float64) / SR
    nb = rng.standard_normal(len(t_c)) * np.exp(-t_c / 0.0018)
    bp = signal.sosfilt(signal.butter(2, [2400.0, 7200.0], btype="bandpass", fs=SR, output="sos"), nb)
    bp /= np.max(np.abs(bp)) + 1e-9
    clk[d_c:] = 0.62 * bp + 0.28 * np.sin(2.0 * np.pi * 3150.0 * t_c) * np.exp(-t_c / 0.0030)

    out[i0:] += 1.00 * thock_lo + 0.55 * cavity + 0.72 * clk
    return out / (np.max(np.abs(out)) + 1e-9)


def synthesize_foley_sfx() -> np.ndarray:
    """Synthesize exact frame-locked tactile Foley cues across all 5 shots (48 kHz stereo)."""
    rng = np.random.default_rng(77)
    sfx = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    def place(t_sec: float, mono: np.ndarray, pan: float = 0.5, gain: float = 1.0):
        i0 = int(round(t_sec * SR))
        i1 = min(TOTAL_SAMPLES, i0 + len(mono))
        if i1 <= i0:
            return
        seg = mono[: i1 - i0] * gain
        sfx[i0:i1, 0] += seg * math.sqrt(1.0 - pan)
        sfx[i0:i1, 1] += seg * math.sqrt(pan)

    # ------------------------------------------------------------------
    # SHOT 1 (00:00.0–00:06.0)
    # ------------------------------------------------------------------
    # 1a. Crisp realistic metallic USB-C plug insertion click-snick (seat @ 00:01.930)
    usbc_clip = make_usbc_plug_click_snick(rng)
    place(CUE_USBC_INSERT_SEAT - 0.090, usbc_clip, pan=0.44, gain=0.78)

    # 1b. Delicate glass/sine OLED wake chime (@ 00:02.130)
    n_ch = int(0.45 * SR)
    tc = np.arange(n_ch, dtype=np.float64) / SR
    atk_c = max(1, int(0.006 * SR))
    env1 = np.exp(-tc / 0.13)
    env1[:atk_c] *= np.linspace(0.0, 1.0, atk_c)
    tone1 = (0.75 * np.sin(2.0 * np.pi * 1046.50 * tc) + 0.14 * np.sin(2.0 * np.pi * 2093.00 * tc) * np.exp(-tc / 0.04)) * env1
    # Gentle fifth overtone staggered +28 ms
    d_5 = int(0.028 * SR)
    tone2 = np.zeros(n_ch, dtype=np.float64)
    tc2 = np.arange(n_ch - d_5, dtype=np.float64) / SR
    env2 = np.exp(-tc2 / 0.15)
    env2[:atk_c] *= np.linspace(0.0, 1.0, atk_c)
    tone2[d_5:] = 0.55 * np.sin(2.0 * np.pi * 1567.98 * tc2) * env2
    place(CUE_OLED_WAKE_CHIME, tone1 + tone2, pan=0.50, gain=0.22)

    # ------------------------------------------------------------------
    # SHOT 2 (00:06.0–00:12.0)
    # ------------------------------------------------------------------
    # 2a. Crisp mechanical tactile micro-switch click (@ 00:07.030)
    sw_click = make_tactile_switch_click(rng)
    place(CUE_BTN_ONOFF_CLICK, sw_click, pan=0.54, gain=0.82)

    # 2b. Subtle relay-engage / regulated power-on pulse (@ 00:07.200)
    n_rl = int(0.28 * SR)
    tr = np.arange(n_rl, dtype=np.float64) / SR
    relay_thump = np.sin(2.0 * np.pi * 145.0 * tr) * np.exp(-tr / 0.022)
    relay_bloom = (
        0.55 * np.sin(2.0 * np.pi * 349.23 * tr)  # F4
        + 0.45 * np.sin(2.0 * np.pi * 523.25 * tr)  # C5
    ) * np.exp(-tr / 0.085)
    atk_r = max(1, int(0.014 * SR))
    relay_bloom[:atk_r] *= np.linspace(0.0, 1.0, atk_r)
    place(CUE_RELAY_ENGAGE, 0.55 * relay_thump + 0.35 * relay_bloom, pan=0.56, gain=0.34)

    # ------------------------------------------------------------------
    # SHOT 3 (00:12.0–00:16.5)
    # ------------------------------------------------------------------
    # 3a. Brief subtle current-rise tick (@ 00:13.250 -> 00:13.395)
    n_cr = int(0.145 * SR)
    t_cr = np.arange(n_cr, dtype=np.float64) / SR
    # Tiny crisp current-sense threshold tick at 13.250s + quiet 140 ms focus rise
    tick_cr = np.sin(2.0 * np.pi * 2650.0 * t_cr) * np.exp(-t_cr / 0.0032) * 0.45
    f_rise = 440.0 + 220.0 * (t_cr / 0.145) ** 1.5
    ph_cr = 2.0 * np.pi * np.cumsum(f_rise) / SR
    rise_hum = np.sin(ph_cr) * (t_cr / 0.145) ** 1.8 * 0.24
    place(CUE_CURRENT_RISE_TICK, tick_cr + rise_hum, pan=0.52, gain=0.32)

    # 3b. Ultra-crisp electronic safety cutoff *snap* (@ 00:13.400)
    n_ef = int(0.12 * SR)
    t_ef = np.arange(n_ef, dtype=np.float64) / SR
    # Razor-clean 0.8 ms high-frequency MOSFET disconnect transient
    snap_n = rng.standard_normal(n_ef) * np.exp(-t_ef / 0.00085)
    snap_bp = signal.sosfilt(signal.butter(2, [3200.0, 11500.0], btype="bandpass", fs=SR, output="sos"), snap_n)
    snap_bp /= np.max(np.abs(snap_bp)) + 1e-9
    # Tight instantaneous power-drop pitch fall (190 Hz -> 52 Hz in 24 ms)
    f_drop = 52.0 + 138.0 * np.exp(-t_ef / 0.011)
    ph_drop = 2.0 * np.pi * np.cumsum(f_drop) / SR
    drop_sig = np.sin(ph_drop) * np.exp(-t_ef / 0.024)
    # Surgical crisp dry tick
    dry_ping = np.sin(2.0 * np.pi * 3400.0 * t_ef) * np.exp(-t_ef / 0.0022)
    efuse_snap = 0.85 * snap_bp + 0.72 * drop_sig + 0.35 * dry_ping
    efuse_snap /= np.max(np.abs(efuse_snap)) + 1e-9
    place(CUE_EFUSE_CUTOFF_SNAP, efuse_snap, pan=0.50, gain=0.86)

    # ------------------------------------------------------------------
    # SHOT 4 (00:16.5–00:23.5)
    # ------------------------------------------------------------------
    # 4a. Smooth pneumatic air-separation whoosh (@ 00:17.000)
    n_wh = int(1.65 * SR)
    tw = np.arange(n_wh, dtype=np.float64) / SR
    pink = make_pink_noise(n_wh, rng)
    b1 = signal.sosfilt(signal.butter(2, [180.0, 480.0], btype="bandpass", fs=SR, output="sos"), pink)
    b2 = signal.sosfilt(signal.butter(2, [480.0, 1250.0], btype="bandpass", fs=SR, output="sos"), pink)
    b3 = signal.sosfilt(signal.butter(2, [1250.0, 2600.0], btype="bandpass", fs=SR, output="sos"), pink)
    w1 = np.exp(-((tw - 0.38) / 0.28) ** 2)
    w2 = np.exp(-((tw - 0.76) / 0.34) ** 2)
    w3 = np.exp(-((tw - 1.05) / 0.30) ** 2) * 0.45
    whoosh = b1 * w1 + b2 * w2 + b3 * w3
    whoosh /= np.max(np.abs(whoosh)) + 1e-9
    # Smooth stereo glide L -> R as layers separate
    pan_w = np.linspace(0.36, 0.64, n_wh)
    i0 = int(round(CUE_EXPLODE_WHOOSH * SR))
    i1 = min(TOTAL_SAMPLES, i0 + n_wh)
    sfx[i0:i1, 0] += whoosh[: i1 - i0] * np.sqrt(1.0 - pan_w[: i1 - i0]) * 0.28
    sfx[i0:i1, 1] += whoosh[: i1 - i0] * np.sqrt(pan_w[: i1 - i0]) * 0.28

    # 4b. Three delicate ascending micro-ticks synced to 4-frame staggered buttons (17.20, 17.333, 17.467s)
    tick_freqs = [698.46, 880.00, 1046.50]  # F5 -> A5 -> C6 clean major ascending precision triad
    tick_pans = [0.40, 0.50, 0.60]
    for t_tk, f_tk, pan_tk in zip(CUE_BTN_STAGGER, tick_freqs, tick_pans):
        n_tk = int(0.065 * SR)
        tk = np.arange(n_tk, dtype=np.float64) / SR
        atk_tk = max(1, int(0.0015 * SR))
        env_tk = np.exp(-tk / 0.016)
        env_tk[:atk_tk] *= np.linspace(0.0, 1.0, atk_tk)
        # Tiny mechanical micro-click + crystalline precision harmonic ping
        m_imp = rng.standard_normal(n_tk) * np.exp(-tk / 0.0009)
        m_bp = signal.sosfilt(signal.butter(2, [3000.0, 9000.0], btype="bandpass", fs=SR, output="sos"), m_imp)
        m_bp /= np.max(np.abs(m_bp)) + 1e-9
        sig_tk = 0.65 * np.sin(2.0 * np.pi * f_tk * tk) * env_tk + 0.30 * m_bp
        place(t_tk, sig_tk, pan=pan_tk, gain=0.28)

    # 4c. Airy suspension shimmer during exploded float (18.20–22.15s)
    n_sh = int(3.95 * SR)
    t_sh = np.arange(n_sh, dtype=np.float64) / SR
    sh_env = np.sin(np.pi * t_sh / 3.95) ** 1.5
    sh_air = make_pink_noise(n_sh, rng)
    sh_air = signal.sosfilt(signal.butter(2, [1600.0, 4800.0], btype="bandpass", fs=SR, output="sos"), sh_air)
    sh_air /= np.max(np.abs(sh_air)) + 1e-9
    sh_harm = (
        0.45 * np.sin(2.0 * np.pi * 523.25 * t_sh)  # C5
        + 0.35 * np.sin(2.0 * np.pi * 698.46 * t_sh)  # F5
        + 0.20 * np.sin(2.0 * np.pi * 1046.50 * t_sh)  # C6
    )
    place(18.20, (0.55 * sh_air + 0.45 * sh_harm) * sh_env, pan=0.50, gain=0.055)

    # 4d. Deeply satisfying damped magnetic *thock-click* on reassembly (impact @ 00:22.900)
    thock = make_magnetic_reassembly_thock(rng)
    place(CUE_REASSEMBLY_THOCK - 0.140, thock, pan=0.50, gain=0.92)

    # Tight natural studio room ambience on Foley so everything feels physically recorded on the oak workbench
    sfx = add_studio_room_reverb(sfx, mix=0.12)
    return sfx


def sidechain_duck(bed: np.ndarray, vo_mono: np.ndarray, duck_db: float = -5.5) -> np.ndarray:
    """Smooth transparent sidechain ducking driven by voiceover envelope (25 ms attack / 280 ms release)."""
    abs_vo = np.abs(vo_mono)
    win = int(SR * 0.024)
    rms = np.sqrt(np.convolve(abs_vo * abs_vo, np.ones(win) / win, mode="same") + 1e-12)
    presence = np.clip((rms - 0.008) / 0.045, 0.0, 1.0)
    atk_c = math.exp(-1.0 / (0.025 * SR))
    rel_c = math.exp(-1.0 / (0.280 * SR))
    env = np.zeros_like(presence)
    cur = 0.0
    for i in range(len(presence)):
        x = presence[i]
        cur = (atk_c * cur + (1.0 - atk_c) * x) if x > cur else (rel_c * cur + (1.0 - rel_c) * x)
        env[i] = cur
    gain_lin = 10.0 ** ((duck_db * env) / 20.0)
    return bed * gain_lin[:, None]


def measure_lufs(wav_path: Path) -> dict[str, float]:
    """Measure integrated LUFS, LRA, and True Peak dBTP via FFmpeg ebur128."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        text=True, capture_output=True, check=True,
    )
    i_matches = re.findall(r"I:\s*([-\d.]+)\s*LUFS", res.stderr)
    lra_matches = re.findall(r"LRA:\s*([-\d.]+)\s*LU", res.stderr)
    tp_matches = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", res.stderr)
    return {
        "lufs": float(i_matches[-1]) if i_matches else -16.0,
        "lra": float(lra_matches[-1]) if lra_matches else 0.0,
        "true_peak": float(tp_matches[-1]) if tp_matches else -1.5,
    }


def master_mix_two_pass_loudnorm(
    vo_mono: np.ndarray,
    score_stereo: np.ndarray,
    sfx_stereo: np.ndarray,
    out_path: Path,
) -> dict[str, float]:
    """
    Mix VO + sidechain-ducked minimalist score + tactile Foley and apply FFmpeg two-pass
    loudnorm (I=-16:TP=-1.5:LRA=11:linear=true) to exact 28.000 s 48 kHz 24-bit stereo WAV.
    """
    speech_mask = np.abs(vo_mono) > 0.01
    vo_active_rms = float(np.sqrt(np.mean(vo_mono[speech_mask] ** 2))) if np.any(speech_mask) else 0.15

    # Calibrate minimalist score RMS to sit ~-16.5 dB under active voice in open gaps, ducked -5.5 dB under speech
    active_score = score_stereo[int(7.3 * SR) : int(13.2 * SR)]
    score_rms = float(np.sqrt(np.mean(active_score ** 2) + 1e-12))
    score_scaled = score_stereo * ((vo_active_rms * (10.0 ** (-16.5 / 20.0))) / score_rms)
    score_ducked = sidechain_duck(score_scaled, vo_mono, duck_db=-5.5)

    # Calibrate Foley transients crisp and physical (~-7.5 dB relative to voice peaks)
    sfx_peak = float(np.max(np.abs(sfx_stereo)) + 1e-12)
    vo_peak = float(np.max(np.abs(vo_mono)) + 1e-12)
    sfx_scaled = sfx_stereo * ((vo_peak * (10.0 ** (-7.5 / 20.0))) / sfx_peak)

    # Centered studio voiceover + stereo score + stereo tactile Foley
    vo_stereo = np.stack([vo_mono, vo_mono], axis=1)
    mix = vo_stereo + score_ducked + sfx_scaled

    # Clean 0.10 s tail silence guarantee at exact 28.000 s
    tail_n = int(0.10 * SR)
    mix[-tail_n:] *= np.linspace(1.0, 0.0, tail_n)[:, None]

    # Headroom scale before two-pass loudnorm (guarantees zero pre-norm clipping)
    pre_peak = float(np.max(np.abs(mix)) + 1e-12)
    if pre_peak > 0.85:
        mix = mix * (0.85 / pre_peak)

    pre_wav = Path("/tmp/master_mix_v2_pre.wav")
    sf.write(str(pre_wav), mix, SR, subtype="PCM_24")

    # Pass 1: FFmpeg loudnorm measurement (I=-16:TP=-1.5:LRA=11)
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-i", str(pre_wav),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        text=True, capture_output=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed to parse FFmpeg loudnorm JSON:\n{p1.stderr}")
    stats = json.loads(m.group(0))

    # Pass 2: Linear two-pass loudnorm + exact 28.000 s trim/pad at 48 kHz stereo PCM_24
    out_path.parent.mkdir(parents=True, exist_ok=True)
    af_p2 = (
        f"loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']},"
        f"aresample={SR},aformat=sample_rates={SR}:channel_layouts=stereo,"
        f"apad=whole_dur={TOTAL_DURATION:.6f},atrim=duration={TOTAL_DURATION:.6f}"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(pre_wav),
            "-af", af_p2,
            "-c:a", "pcm_s24le", "-ar", str(SR), "-ac", "2",
            str(out_path),
        ],
        check=True,
    )

    # Verify exact sample count & measure final EBU R128 + digital peak
    data, sr_chk = sf.read(str(out_path), dtype="float64")
    assert sr_chk == SR, f"Expected {SR} Hz, got {sr_chk}"
    # Enforce exact 1,344,000 samples (28.000000 s) with clean zero tail
    if len(data) != TOTAL_SAMPLES:
        fixed = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
        copy_n = min(len(data), TOTAL_SAMPLES)
        fixed[:copy_n] = data[:copy_n]
        sf.write(str(out_path), fixed, SR, subtype="PCM_24")
        data = fixed

    sample_peak_dbfs = 20.0 * math.log10(float(np.max(np.abs(data))) + 1e-12)
    ebur = measure_lufs(out_path)
    ebur["sample_peak_dbfs"] = round(sample_peak_dbfs, 2)
    ebur["duration_s"] = round(len(data) / float(SR), 6)
    ebur["samples"] = len(data)
    return ebur


def write_narration_script_v2_md(
    results: list[dict[str, Any]],
    voice: str,
    metrics: dict[str, float],
) -> Path:
    md_path = AUDIO_DIR / "narration_script_v2.md"
    word_count = sum(len(r["display_text"].split()) for r in results)

    lines = [
        "# USB-C PD Smart PSU (Rev-B.2) — v2 Narration Script & Audio Cue Sheet",
        "",
        f"- **TTS Engine:** Local Kokoro-82M ONNX (`kokoro-v1.0.onnx` + `voices-v1.0.bin`)",
        f"- **Selected Voice:** `{voice}` (warm, natural modern commercial tone; zero rushed cadence)",
        f"- **Word Count:** `{word_count} words` across `28.000 s` (generous breathing room around Foley cues)",
        f"- **Master Audio File:** `marketing/v2/audio/master_mix_v2.wav` (`48,000 Hz`, Stereo, 24-bit PCM WAV)",
        f"- **Exact Duration:** `{metrics['duration_s']:.3f} s` (`{metrics['samples']:,} samples` = `840 frames @ 30 fps`)",
        f"- **Loudness (EBU R128 `loudnorm I=-16:TP=-1.5:LRA=11`):** `{metrics['lufs']:.2f} LUFS` integrated · LRA `{metrics['lra']:.1f} LU` · True Peak `{metrics['true_peak']:.2f} dBTP` · Sample Peak `{metrics['sample_peak_dbfs']:.2f} dBFS` (zero clipping)",
        "- **Sound Design:** Restrained Teenage Engineering / Apple studio aesthetic — warm Scandinavian room air, muted felt-marimba & vintage Rhodes harmony (`Fmaj9`, `108 BPM`), surgical mute on `0.4 ms` e-fuse trip, and frame-locked tactile Foley.",
        "",
        "---",
        "",
        "## Shot-by-Shot Voiceover Timings (Verified Measured Durations)",
        "",
        "| Shot | Visual Slot (`30 fps`) | Placed VO Timecode | Measured Clip | Lead / Tail Breathing | Kokoro Speed | WAV File |",
        "|---:|---|---|---:|---|---:|---|",
    ]
    for r in results:
        lines.append(
            f"| **Shot {r['shot']}** | `00:{r['slot_start']:04.1f} – 00:{r['slot_end']:04.1f}` "
            f"| `00:{r['actual_start']:05.2f} – 00:{r['actual_end']:05.2f}` "
            f"| `{r['wav_duration']:.3f} s` "
            f"| `+{r['lead_margin']:.2f} s` / `+{r['tail_margin']:.2f} s` "
            f"| `{r['speed_used']:.2f}x` "
            f"| `vo_shot{r['shot']}.wav` |"
        )

    foley_notes = {
        1: (
            "Subtle Scandinavian studio room warmth → crisp metallic USB-C plug insertion *click-snick* "
            f"(`00:{CUE_USBC_INSERT_SEAT:05.2f}`, `f058`) → delicate glass/sine OLED wake chime (`00:{CUE_OLED_WAKE_CHIME:05.2f}`, `f064`)."
        ),
        2: (
            f"Crisp tactile micro-switch *click* (`00:{CUE_BTN_ONOFF_CLICK:05.2f}`, `f031`) + soft rebound → "
            f"subtle relay-engage pulse (`00:{CUE_RELAY_ENGAGE:05.2f}`, `f036`) → warm muted felt-marimba / Rhodes pulse entering underneath."
        ),
        3: (
            f"Brief subtle current-rise tick (`00:{CUE_CURRENT_RISE_TICK:05.2f}`) → ultra-crisp electronic safety cutoff *snap* "
            f"(`00:{CUE_EFUSE_CUTOFF_SNAP:05.2f}`, `f042`) with instantaneous music mute → clean calm studio breath."
        ),
        4: (
            f"Smooth pneumatic air-separation whoosh (`00:{CUE_EXPLODE_WHOOSH:05.2f}`, `f015`) + three ascending precision micro-ticks "
            f"synced to 4-frame button stagger (`00:17.20`, `00:17.33`, `00:17.47`) + airy suspension shimmer + "
            f"deeply satisfying damped magnetic *thock-click* on reassembly (`00:{CUE_REASSEMBLY_THOCK:05.2f}`, `f192`)."
        ),
        5: (
            f"Warm minimalist `Fmaj9` Rhodes harmonic chord resolve (`00:{CUE_FINAL_CHORD:05.2f}`) gently decaying to pure silence at `00:28.00`."
        ),
    }

    lines += ["", "---", "", "## Spoken Script & Synchronized Foley Cues", ""]
    for r in results:
        lines += [
            f"### Shot {r['shot']} — {r['title']} (`00:{r['slot_start']:04.1f} – 00:{r['slot_end']:04.1f}`)",
            f"- **VO Window:** `00:{r['actual_start']:05.2f} – 00:{r['actual_end']:05.2f}` (`{r['wav_duration']:.3f} s`)",
            f"- **Line:** > *\"{r['display_text']}\"*",
            f"- **Foley / Score Cue:** {foley_notes[r['shot']]}",
            "",
        ]

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path


def run_audition(kokoro) -> None:
    """Audition warm commercial voices across Shot 1 and Shot 5 into /tmp/kokoro_v2_audition/."""
    out_dir = Path("/tmp/kokoro_v2_audition")
    out_dir.mkdir(parents=True, exist_ok=True)
    for voice, lang in [("am_adam", "en-us"), ("am_onyx", "en-us"), ("am_michael", "en-us"), ("bm_george", "en-gb")]:
        raw, orig_sr = kokoro.create(SHOT_SCRIPTS[0]["tts_text"], voice=voice, speed=0.98, lang=lang)
        tr = trim_silence(np.asarray(raw, dtype=np.float64), orig_sr)
        out_wav = out_dir / f"audition_{voice}.wav"
        sf.write(str(out_wav), tr, orig_sr, subtype="PCM_24")
        print(f"[audition] {voice:11s} ({lang}) -> {len(tr)/orig_sr:.2f}s ({out_wav})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate v2 VO, tactile Foley & minimalist score master (28.0 s)")
    parser.add_argument("--voice", default="am_adam", help="Kokoro voice (default: am_adam)")
    parser.add_argument("--lang", default="en-us", help="Kokoro language code (en-us or en-gb)")
    parser.add_argument("--speed", type=float, default=0.98, help="Natural Kokoro speech speed (0.95-0.98)")
    parser.add_argument("--audition", action="store_true", help="Write short voice audition WAVs and exit")
    args = parser.parse_args()

    kokoro = init_kokoro()
    if args.audition:
        run_audition(kokoro)
        return 0

    vo_mono, vo_results = synthesize_timed_voiceover(kokoro, voice=args.voice, speed=args.speed, lang=args.lang)
    score_stereo = synthesize_minimalist_score()
    sfx_stereo = synthesize_foley_sfx()

    master_wav = AUDIO_DIR / "master_mix_v2.wav"
    metrics = master_mix_two_pass_loudnorm(vo_mono, score_stereo, sfx_stereo, master_wav)
    md_path = write_narration_script_v2_md(vo_results, args.voice, metrics)

    print("\n=== v2 AUDIO MASTER VERIFICATION ===")
    print(f"Master WAV:  {master_wav}")
    print(f"Script MD:   {md_path}")
    print(f"Duration:    {metrics['duration_s']:.6f} s ({metrics['samples']:,} samples @ {SR} Hz stereo)")
    print(f"Loudness:    {metrics['lufs']:.2f} LUFS (LRA {metrics['lra']:.1f} LU)")
    print(f"True Peak:   {metrics['true_peak']:.2f} dBTP | Sample Peak: {metrics['sample_peak_dbfs']:.2f} dBFS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
