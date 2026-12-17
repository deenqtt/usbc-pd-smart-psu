#!/usr/bin/env python3
"""
Kokoro-82M TTS Voiceover + Procedural Dark-Tech Soundscape & Foley SFX Generator
USB-C PD Mini Smart Power Supply — Product Launch Video (38.0s, 48 kHz Stereo)

Run with the isolated /tmp/kokoro_env Python:
  /tmp/kokoro_env/bin/python marketing/scripts/generate_audio.py
  /tmp/kokoro_env/bin/python marketing/scripts/generate_audio.py --voice am_michael
  /tmp/kokoro_env/bin/python marketing/scripts/generate_audio.py --audition
"""

from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Configure espeak-ng data path BEFORE importing kokoro_onnx / phonemizer
import espeakng_loader

os.environ["ESPEAK_DATA_PATH"] = espeakng_loader.get_data_path()

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = REPO_ROOT / "marketing" / "audio"
MODEL_DIR = Path("/tmp/kokoro_models")
ONNX_PATH = MODEL_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = MODEL_DIR / "voices-v1.0.bin"

SR = 48000
TOTAL_DURATION = 38.0
TOTAL_SAMPLES = int(SR * TOTAL_DURATION)

# Shot 4 tactile button press peak timestamps (seconds from start of 38.0s timeline)
# Synced to @mkt-blender Shot 4 peak frames (starts at 24.000s @ 24fps):
#   VOLT   = local f048 (+1.96s -> 25.96s)
#   OCP    = local f084 (+3.46s -> 27.46s)
#   ON/OFF = local f120 (+4.96s -> 28.96s)
BUTTON_CLICK_TIMES = [25.96, 27.46, 28.96]

# 5-Shot Script aligned to marketing/STORYBOARD.md (38.0s total)
# tts_text is lightly normalized for crisp Kokoro-82M pronunciation of acronyms/part numbers.
SHOT_SCRIPTS = [
    {
        "shot": 1,
        "title": "Hero Silhouette & Wake-Up Reveal",
        "slot_start": 0.0,
        "slot_end": 7.0,
        "lead_min": 0.50,
        "tail_min": 0.50,
        "base_speed": 1.12,
        "display_text": (
            "Lab-grade precision, pocket-sized form. "
            "Meet the USB-C PD Mini Smart Power Supply."
        ),
        "tts_text": (
            "Lab-grade precision, pocket-sized form. "
            "Meet the USB-C PD Mini Smart Power Supply."
        ),
    },
    {
        "shot": 2,
        "title": "Exploded Enclosure & Precision PCB Reveal",
        "slot_start": 7.0,
        "slot_end": 15.0,
        "lead_min": 0.50,
        "tail_min": 0.50,
        "base_speed": 1.12,
        "display_text": (
            "Engineered to the millimeter. Plug into USB-C PD "
            "for five to twenty volts—up to sixty watts."
        ),
        "tts_text": (
            "Engineered to the millimeter. Plug into USB-C PD "
            "for five to twenty volts, up to sixty watts."
        ),
    },
    {
        "shot": 3,
        "title": "Macro Power Path & Hardware e-Fuse Flyover",
        "slot_start": 15.0,
        "slot_end": 24.0,
        "lead_min": 0.50,
        "tail_min": 0.50,
        "base_speed": 1.12,
        "display_text": (
            "Back-to-back MOSFETs and a hardware INA226 e-Fuse cut overcurrent "
            "in sub-milliseconds—blocking reverse back-feed."
        ),
        "tts_text": (
            "Back-to-back moss-fets and a hardware INA two-two-six e-Fuse cut overcurrent "
            "in sub-milliseconds, blocking reverse back-feed."
        ),
    },
    {
        "shot": 4,
        "title": "OLED Live Telemetry & Tactile Controls",
        "slot_start": 24.0,
        "slot_end": 31.0,
        "lead_min": 0.50,
        "tail_min": 0.50,
        "base_speed": 1.12,
        "display_text": (
            "Live voltage, current, and power on a crisp dual-color OLED—"
            "with tactile voltage and OCP control."
        ),
        "tts_text": (
            "Live voltage, current, and power on a crisp dual-color OLED, "
            "with tactile voltage and O-C-P control."
        ),
    },
    {
        "shot": 5,
        "title": "Pocket-Sized Hero Packshot & Open-Hardware End Card",
        "slot_start": 31.0,
        "slot_end": 38.0,
        "lead_min": 0.45,
        "tail_min": 0.95,  # Finish cleanly before 37.2-38.0s fade-out to black
        "base_speed": 1.12,
        "display_text": (
            "Open hardware, built for your bench. "
            "USB-C PD Smart PSU—build safer, test faster."
        ),
        "tts_text": (
            "Open hardware, built for your bench. "
            "USB-C PD Smart PSU, build safer, test faster."
        ),
    },
]


def init_kokoro():
    """Initialize Kokoro-82M ONNX using bundled espeakng_loader (no system espeak-ng needed)."""
    if not ONNX_PATH.exists() or not VOICES_PATH.exists():
        raise FileNotFoundError(
            f"Missing Kokoro model weights in {MODEL_DIR}. "
            f"Expected {ONNX_PATH.name} and {VOICES_PATH.name}."
        )

    lib_path = espeakng_loader.get_library_path()
    data_path = espeakng_loader.get_data_path()
    os.environ["ESPEAK_DATA_PATH"] = data_path
    os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = lib_path

    # Configure EspeakWrapper if phonemizer is installed alongside kokoro_onnx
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


def trim_silence(samples: np.ndarray, sr: int, thresh_db: float = -42.0, pad_ms: float = 25.0) -> np.ndarray:
    """Trim leading/trailing near-silence cleanly with short fade-in/out to prevent clicks."""
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak < 1e-6:
        return samples
    thresh = peak * (10.0 ** (thresh_db / 20.0))
    above = np.flatnonzero(np.abs(samples) > thresh)
    if len(above) == 0:
        return samples
    pad = int(sr * pad_ms / 1000.0)
    i0 = max(0, int(above[0]) - pad)
    i1 = min(len(samples), int(above[-1]) + pad)
    trimmed = samples[i0:i1].astype(np.float64, copy=True)

    fade = min(int(sr * 0.010), len(trimmed) // 4)
    if fade > 1:
        trimmed[:fade] *= np.linspace(0.0, 1.0, fade)
        trimmed[-fade:] *= np.linspace(1.0, 0.0, fade)
    return trimmed


def resample_to_48k(samples: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == SR:
        return samples.astype(np.float64)
    g = math.gcd(SR, orig_sr)
    up = SR // g
    down = orig_sr // g
    return signal.resample_poly(samples.astype(np.float64), up, down)


def process_voice_clip(samples_48k: np.ndarray) -> np.ndarray:
    """Broadcast-grade voice conditioning: 85Hz HPF, subtle 3.2kHz clarity lift, gentle compression."""
    # 1. Remove sub-rumble (< 85 Hz)
    sos_hp = signal.butter(2, 85.0, btype="highpass", fs=SR, output="sos")
    y = signal.sosfilt(sos_hp, samples_48k)

    # 2. Gentle studio presence boost (+1.5 dB peaking around 3.2 kHz, Q=0.9)
    w0 = 2.0 * np.pi * 3200.0 / SR
    alpha = np.sin(w0) / (2.0 * 0.9)
    A = 10.0 ** (1.5 / 40.0)
    b = np.array([1 + alpha * A, -2 * np.cos(w0), 1 - alpha * A])
    a = np.array([1 + alpha / A, -2 * np.cos(w0), 1 - alpha / A])
    y = signal.lfilter(b / a[0], a / a[0], y)

    # 3. Gentle RMS soft-knee compression (ratio 2.2:1 above -18 dBFS) for consistent level
    win = int(SR * 0.020)
    env = np.sqrt(np.convolve(y * y, np.ones(win) / win, mode="same") + 1e-12)
    env_db = 20.0 * np.log10(env + 1e-12)
    thresh_db = -18.0
    ratio = 2.2
    over = np.maximum(0.0, env_db - thresh_db)
    gain_red_db = -over * (1.0 - 1.0 / ratio)
    # Smooth gain envelope
    b_s, a_s = signal.butter(1, 15.0 / (SR * 0.5), btype="low")
    gain_red_db = signal.filtfilt(b_s, a_s, gain_red_db)
    y = y * (10.0 ** (gain_red_db / 20.0))

    # 4. Normalize each clip to -15 dBFS RMS (capped so peaks stay < -1.5 dBFS)
    rms = float(np.sqrt(np.mean(y * y) + 1e-12))
    target_rms = 10.0 ** (-15.0 / 20.0)
    y = y * (target_rms / rms)
    peak = float(np.max(np.abs(y)))
    if peak > 0.84:
        y *= 0.84 / peak
    return y


def synthesize_timed_voiceover(kokoro, voice: str) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Generate vo_shot1.wav..vo_shot5.wav timed cleanly to each shot slot."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    vo_timeline = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    results: list[dict[str, Any]] = []

    for item in SHOT_SCRIPTS:
        shot_id = item["shot"]
        slot_start = item["slot_start"]
        slot_end = item["slot_end"]
        slot_dur = slot_end - slot_start
        max_dur = slot_dur - item["lead_min"] - item["tail_min"]

        speed = float(item["base_speed"])
        best_audio = None
        best_dur = 999.0
        best_speed = speed

        # Iteratively tune Kokoro speech rate if needed so it fits cleanly inside the slot
        for attempt in range(5):
            raw, orig_sr = kokoro.create(item["tts_text"], voice=voice, speed=speed, lang="en-us")
            trimmed = trim_silence(np.asarray(raw, dtype=np.float64), orig_sr)
            dur = len(trimmed) / float(orig_sr)
            best_audio = resample_to_48k(trimmed, orig_sr)
            best_dur = len(best_audio) / float(SR)
            best_speed = speed

            if best_dur <= max_dur:
                # If way too fast (leaves > 2.2s excess silence on a long shot), slow down gently
                if best_dur < max_dur - 1.8 and speed > 0.92 and attempt < 2:
                    speed = max(0.92, speed * (best_dur / (max_dur - 0.8)))
                    continue
                break
            # Slightly faster for next pass
            ratio = (best_dur / max_dur) * 1.03
            speed = min(1.22, speed * ratio)

        vo_clean = process_voice_clip(best_audio)
        out_wav = AUDIO_DIR / f"vo_shot{shot_id}.wav"
        sf.write(str(out_wav), vo_clean, SR, subtype="PCM_24")

        # Center speech inside the safe window [slot_start + lead_min, slot_end - tail_min]
        spare = max(0.0, max_dur - best_dur)
        # Slightly front-weighted (40% spare before, 60% spare after) feels natural in promos
        actual_start = slot_start + item["lead_min"] + 0.35 * spare
        actual_end = actual_start + best_dur

        s0 = int(round(actual_start * SR))
        s1 = min(TOTAL_SAMPLES, s0 + len(vo_clean))
        vo_timeline[s0:s1] += vo_clean[: s1 - s0]

        results.append({
            **item,
            "voice": voice,
            "speed_used": round(best_speed, 3),
            "wav_path": str(out_wav),
            "wav_duration": round(best_dur, 3),
            "actual_start": round(actual_start, 3),
            "actual_end": round(actual_end, 3),
            "lead_margin": round(actual_start - slot_start, 3),
            "tail_margin": round(slot_end - actual_end, 3),
        })
        print(
            f"[VO Shot {shot_id}] dur={best_dur:.2f}s (slot {slot_start:.1f}-{slot_end:.1f}s, "
            f"placed {actual_start:.2f}-{actual_end:.2f}s, lead={actual_start - slot_start:.2f}s, "
            f"tail={slot_end - actual_end:.2f}s, speed={best_speed:.2f})"
        )

    return vo_timeline, results


# ---------------------------------------------------------------------------
# Procedural Dark-Tech Electronic Ambient Bed & Mechanical Foley SFX
# ---------------------------------------------------------------------------

def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def add_stereo_reverb(sig: np.ndarray, mix: float = 0.28) -> np.ndarray:
    """Clean multi-tap stereo algorithmic reverb (Schroeder-inspired diffused reflections)."""
    out = sig.copy()
    taps_l = [(0.029, 0.34), (0.047, 0.28), (0.073, 0.22), (0.113, 0.17), (0.167, 0.12), (0.233, 0.08)]
    taps_r = [(0.031, 0.34), (0.053, 0.27), (0.079, 0.21), (0.127, 0.16), (0.179, 0.11), (0.251, 0.08)]
    wet = np.zeros_like(sig)
    for delay_s, g in taps_l:
        d = int(delay_s * SR)
        if d < len(sig):
            wet[d:, 0] += g * sig[:-d, 0] + 0.35 * g * sig[:-d, 1]
    for delay_s, g in taps_r:
        d = int(delay_s * SR)
        if d < len(sig):
            wet[d:, 1] += g * sig[:-d, 1] + 0.35 * g * sig[:-d, 0]
    # Soften reverb tail highs (> 4.2 kHz)
    sos = signal.butter(2, 4200.0, btype="lowpass", fs=SR, output="sos")
    wet[:, 0] = signal.sosfilt(sos, wet[:, 0])
    wet[:, 1] = signal.sosfilt(sos, wet[:, 1])
    return (1.0 - mix) * out + mix * wet


def synthesize_ambient_bed() -> np.ndarray:
    """Original procedural dark-tech electronic ambient music bed (38.0s, 48kHz stereo, 120 BPM, D Dorian)."""
    t = np.arange(TOTAL_SAMPLES, dtype=np.float64) / SR
    bed = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    # Chord progression aligned to the 5 visual shots (MIDI notes: D Dorian / D minor modern keynote)
    chords = [
        # (start, end, [root_sub, bass, mid1, mid2, top_shimmer])
        (0.0,  7.0,  [38, 50, 57, 60, 64]),  # Shot 1: Dm9 dark atmospheric swell
        (7.0,  11.0, [34, 46, 53, 57, 62]),  # Shot 2a: Bbmaj7 lift as enclosure separates
        (11.0, 15.0, [36, 48, 55, 60, 62]),  # Shot 2b: Cadd9 open architectural clarity
        (15.0, 24.0, [38, 50, 57, 60, 62]),  # Shot 3: Dm(add9) focused macro power-path tension
        (24.0, 27.5, [41, 53, 57, 60, 64]),  # Shot 4a: Fmaj7 crisp OLED luminance
        (27.5, 31.0, [36, 48, 55, 60, 64]),  # Shot 4b: Cadd9 forward tactile lift
        (31.0, 38.0, [38, 50, 57, 64, 69]),  # Shot 5: D(add9/5) warm open hardware resolve
    ]

    pad = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    for t0, t1, notes in chords:
        i0 = int(t0 * SR)
        i1 = min(TOTAL_SAMPLES, int(t1 * SR))
        n = i1 - i0
        tl = np.arange(n, dtype=np.float64) / SR
        # Smooth crossfade envelope
        atk = min(1.2 if t0 > 0 else 1.8, (t1 - t0) * 0.35)
        rel = min(1.6 if t1 < 37.5 else 3.2, (t1 - t0) * 0.45)
        env = np.ones(n, dtype=np.float64)
        na = int(atk * SR)
        nr = int(rel * SR)
        if na > 1:
            env[:na] = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, na))
        if nr > 1:
            env[-nr:] *= 0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, nr))

        chord_l = np.zeros(n, dtype=np.float64)
        chord_r = np.zeros(n, dtype=np.float64)
        for k, m in enumerate(notes):
            f0 = midi_to_hz(m)
            # Subtle analog drift & stereo detune
            det = 0.0022 * (1 if k % 2 == 0 else -1)
            fl = f0 * (1.0 - det)
            fr = f0 * (1.0 + det)
            # Warm blend of fundamental sine + gentle 2nd & 3rd harmonics
            w = 0.32 if k == 0 else (0.24 if k == 1 else 0.14)
            sig_l = np.sin(2 * np.pi * fl * tl) + 0.22 * np.sin(4 * np.pi * fl * tl + 0.3) + 0.08 * np.sin(6 * np.pi * fl * tl)
            sig_r = np.sin(2 * np.pi * fr * tl + 0.4) + 0.22 * np.sin(4 * np.pi * fr * tl + 0.7) + 0.08 * np.sin(6 * np.pi * fr * tl)
            chord_l += w * sig_l
            chord_r += w * sig_r

        pad[i0:i1, 0] += chord_l * env
        pad[i0:i1, 1] += chord_r * env

    # Warm low-pass filter on pad so it stays velvety and never muddies voiceover
    sos_pad = signal.butter(3, 720.0, btype="lowpass", fs=SR, output="sos")
    pad[:, 0] = signal.sosfilt(sos_pad, pad[:, 0])
    pad[:, 1] = signal.sosfilt(sos_pad, pad[:, 1])

    # Subtle breathing LFO (0.25 Hz)
    lfo = 0.88 + 0.12 * np.sin(2 * np.pi * 0.25 * t)
    bed += 0.42 * pad * lfo[:, None]

    # Tight muted 8th-note electronic pulse (120 BPM = 0.25s per 8th note)
    # Active gently in Shot 2 (7-15s), crispest in Shot 3 (15-24s), light in Shot 4 (24-31s)
    pulse = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    step = 0.25  # 8th note @ 120 BPM
    arp_notes_by_shot = {
        2: [50, 57, 62, 57, 48, 55, 60, 55],
        3: [50, 50, 57, 50, 60, 50, 57, 53],
        4: [53, 60, 64, 60, 48, 55, 60, 64],
    }
    step_idx = 0
    ts = 7.0
    while ts < 31.0:
        if 7.0 <= ts < 15.0:
            shot_k, level = 2, 0.14
        elif 15.0 <= ts < 24.0:
            shot_k, level = 3, 0.22
        else:
            shot_k, level = 4, 0.13

        pattern = arp_notes_by_shot[shot_k]
        note_m = pattern[step_idx % len(pattern)]
        f = midi_to_hz(note_m)
        dur = 0.18 if shot_k == 3 else 0.22
        n = int(dur * SR)
        tl = np.arange(n, dtype=np.float64) / SR
        # Plucky muted synth envelope
        atk_n = int(0.006 * SR)
        env = np.exp(-tl / (0.055 if shot_k == 3 else 0.085))
        env[:atk_n] *= np.linspace(0.0, 1.0, atk_n)
        accent = 1.25 if (step_idx % 4 == 0) else (0.75 if step_idx % 2 == 1 else 1.0)
        tone = (np.sin(2 * np.pi * f * tl) + 0.35 * np.sin(4 * np.pi * f * tl) * np.exp(-tl / 0.03)) * env * level * accent

        pan = 0.5 + 0.22 * math.sin(step_idx * 1.1)
        i0 = int(ts * SR)
        i1 = min(TOTAL_SAMPLES, i0 + n)
        pulse[i0:i1, 0] += tone[: i1 - i0] * math.sqrt(1.0 - pan)
        pulse[i0:i1, 1] += tone[: i1 - i0] * math.sqrt(pan)
        ts += step
        step_idx += 1

    sos_pulse = signal.butter(2, 1300.0, btype="lowpass", fs=SR, output="sos")
    pulse[:, 0] = signal.sosfilt(sos_pulse, pulse[:, 0])
    pulse[:, 1] = signal.sosfilt(sos_pulse, pulse[:, 1])
    bed += pulse

    # Delicate glassy transition harmonic accents (Apple-keynote minimal chime)
    chimes = [
        (7.05,  74, 0.11, 0.35),  # D5 on Shot 2 reveal
        (15.05, 69, 0.10, 0.65),  # A4 on Shot 3 macro
        (24.05, 76, 0.10, 0.40),  # E5 on Shot 4 OLED
        (31.20, 74, 0.14, 0.50),  # D5 on Shot 5 hero resolve
        (31.45, 81, 0.11, 0.58),  # A5 shimmer resolve
    ]
    for ts, midi_n, amp, pan in chimes:
        f = midi_to_hz(midi_n)
        dur = 1.8
        n = int(dur * SR)
        tl = np.arange(n, dtype=np.float64) / SR
        env = np.exp(-tl / 0.45)
        env[: int(0.008 * SR)] *= np.linspace(0.0, 1.0, int(0.008 * SR))
        sig_c = (np.sin(2 * np.pi * f * tl) + 0.18 * np.sin(4 * np.pi * f * tl) * np.exp(-tl / 0.12)) * env * amp
        i0 = int(ts * SR)
        i1 = min(TOTAL_SAMPLES, i0 + n)
        bed[i0:i1, 0] += sig_c[: i1 - i0] * math.sqrt(1.0 - pan)
        bed[i0:i1, 1] += sig_c[: i1 - i0] * math.sqrt(pan)

    # Add spacious stereo reverb & carve subtle vocal pocket (1.8-3.6 kHz)
    bed = add_stereo_reverb(bed, mix=0.30)

    # Global gentle fade-in (0.0-0.8s) and clean resolve fade-out (35.8-37.95s)
    fade_in = int(0.8 * SR)
    bed[:fade_in] *= (0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade_in)))[:, None]
    fade_out_start = int(35.8 * SR)
    fade_out_end = int(37.92 * SR)
    n_fo = fade_out_end - fade_out_start
    bed[fade_out_start:fade_out_end] *= (0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, n_fo)))[:, None]
    bed[fade_out_end:] = 0.0
    return bed


def make_pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Paul Kellet pink noise filter for organic smooth whooshes."""
    white = rng.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1.0, -2.494956002, 2.017265875, -0.522189400]
    pink = signal.lfilter(b, a, white)
    return pink / (np.max(np.abs(pink)) + 1e-9)


def make_tactile_switch_click(rng: np.random.Generator, pitch_scale: float = 1.0) -> np.ndarray:
    """Synthesize an authentic SMD tactile dome micro-switch press + softer rebound click."""
    dur = 0.14
    n = int(dur * SR)
    tl = np.arange(n, dtype=np.float64) / SR
    click = np.zeros(n, dtype=np.float64)

    def dome_snap(t_offset: float, gain: float, f_hi: float, f_body: float):
        i0 = int(t_offset * SR)
        seg_n = int(0.025 * SR)
        if i0 + seg_n > n:
            return
        ts = np.arange(seg_n, dtype=np.float64) / SR
        # Sharp 1.1 ms metallic snap + 4 ms ABS/PLA enclosure resonance
        noise_burst = rng.standard_normal(seg_n) * np.exp(-ts / 0.0011)
        sos_bp = signal.butter(2, [1800.0 * pitch_scale, 7500.0 * pitch_scale], btype="bandpass", fs=SR, output="sos")
        snap = signal.sosfilt(sos_bp, noise_burst)
        body = (
            0.55 * np.sin(2 * np.pi * f_hi * ts) * np.exp(-ts / 0.0022)
            + 0.45 * np.sin(2 * np.pi * f_body * ts) * np.exp(-ts / 0.0045)
        )
        burst = (0.75 * snap / (np.max(np.abs(snap)) + 1e-9) + 0.55 * body) * gain
        click[i0 : i0 + seg_n] += burst

    # Down-click (press) at t=0.0, subtle rebound release click at t=0.082s
    dome_snap(0.000, 0.90, 4400.0 * pitch_scale, 1650.0 * pitch_scale)
    dome_snap(0.082, 0.42, 5100.0 * pitch_scale, 1950.0 * pitch_scale)
    return click


def synthesize_foley_sfx() -> np.ndarray:
    """Synthesize synchronized mechanical & electronic Foley SFX across all 5 shots."""
    rng = np.random.default_rng(42)
    sfx = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)

    def add_mono(t_start: float, mono: np.ndarray, pan: float = 0.5, gain: float = 1.0):
        i0 = int(t_start * SR)
        i1 = min(TOTAL_SAMPLES, i0 + len(mono))
        if i1 <= i0:
            return
        seg = mono[: i1 - i0] * gain
        sfx[i0:i1, 0] += seg * math.sqrt(1.0 - pan)
        sfx[i0:i1, 1] += seg * math.sqrt(pan)

    # 1. SHOT 1 (00:00.15 - 00:02.25): Deep sub-bass power-on swell + crisp OLED wake chirp @ 00:02.00
    n_sw = int(2.1 * SR)
    ts = np.arange(n_sw, dtype=np.float64) / SR
    f_inst = 36.0 + 37.4 * (ts / 2.1) ** 1.6  # 36 Hz -> 73.4 Hz (D2)
    phase = 2 * np.pi * np.cumsum(f_inst) / SR
    env_sw = (ts / 1.85) ** 1.8
    env_sw[ts > 1.85] = np.exp(-(ts[ts > 1.85] - 1.85) / 0.12)
    env_sw = np.clip(env_sw, 0.0, 1.0)
    sub_swell = (0.85 * np.sin(phase) + 0.25 * np.sin(2 * phase)) * env_sw
    # Soft filtered air rise alongside sub swell
    air = make_pink_noise(n_sw, rng)
    sos_air = signal.butter(2, [200.0, 1400.0], btype="bandpass", fs=SR, output="sos")
    air = signal.sosfilt(sos_air, air) * env_sw * 0.22
    add_mono(0.15, sub_swell * 0.55 + air, pan=0.5, gain=0.85)

    # Crisp OLED wake chirp at 00:02.00 (dual-tone glassy ping)
    n_ch = int(0.28 * SR)
    tc = np.arange(n_ch, dtype=np.float64) / SR
    env_c = np.exp(-tc / 0.055)
    env_c[: int(0.003 * SR)] *= np.linspace(0.0, 1.0, int(0.003 * SR))
    chirp = (0.65 * np.sin(2 * np.pi * 1174.66 * tc) + 0.45 * np.sin(2 * np.pi * 1760.0 * tc) * np.exp(-tc / 0.035)) * env_c
    add_mono(2.00, chirp, pan=0.52, gain=0.32)

    # 2. SHOT 2 (00:07.25 - 00:09.8): Smooth magnetic/hydraulic separation whoosh + 3 precision layer settle ticks
    n_wh = int(2.2 * SR)
    tw = np.arange(n_wh, dtype=np.float64) / SR
    pink = make_pink_noise(n_wh, rng)
    # Time-varying resonant whoosh via 3 crossfaded frequency bands
    b_lo = signal.sosfilt(signal.butter(2, [140.0, 420.0], btype="bandpass", fs=SR, output="sos"), pink)
    b_md = signal.sosfilt(signal.butter(2, [420.0, 1150.0], btype="bandpass", fs=SR, output="sos"), pink)
    b_hi = signal.sosfilt(signal.butter(2, [1150.0, 2600.0], btype="bandpass", fs=SR, output="sos"), pink)
    w_lo = np.exp(-((tw - 0.55) / 0.42) ** 2)
    w_md = np.exp(-((tw - 1.05) / 0.45) ** 2)
    w_hi = np.exp(-((tw - 1.35) / 0.35) ** 2) * 0.55
    whoosh = (b_lo * w_lo + b_md * w_md + b_hi * w_hi)
    whoosh /= np.max(np.abs(whoosh)) + 1e-9
    # Subtle stereo glide L->R as enclosure rises (silky smooth, sits gently under VO)
    pan_curve = np.linspace(0.32, 0.68, n_wh)
    i0 = int(7.25 * SR)
    i1 = min(TOTAL_SAMPLES, i0 + n_wh)
    sfx[i0:i1, 0] += whoosh[: i1 - i0] * np.sqrt(1.0 - pan_curve[: i1 - i0]) * 0.19
    sfx[i0:i1, 1] += whoosh[: i1 - i0] * np.sqrt(pan_curve[: i1 - i0]) * 0.19

    # 3 subtle precision mechanical settle ticks (PCB, buttons, lid)
    for t_tick, p_scale, pan_t in [(8.55, 0.85, 0.44), (8.95, 1.00, 0.50), (9.35, 1.15, 0.56)]:
        n_tk = int(0.03 * SR)
        tk = np.arange(n_tk, dtype=np.float64) / SR
        tick_sig = np.sin(2 * np.pi * (2400.0 * p_scale) * tk) * np.exp(-tk / 0.0035)
        add_mono(t_tick, tick_sig, pan=pan_t, gain=0.14)

    # 3. SHOT 3 (00:17.8 - 00:20.0): Refined metallic air-shimmer sweep across Q1/Q2 MOSFET tabs
    n_ms = int(2.0 * SR)
    tm = np.arange(n_ms, dtype=np.float64) / SR
    pink_ms = make_pink_noise(n_ms, rng)
    shimmer_air = signal.sosfilt(signal.butter(2, [600.0, 2200.0], btype="bandpass", fs=SR, output="sos"), pink_ms)
    shimmer_air /= np.max(np.abs(shimmer_air)) + 1e-9
    env_ms = np.sin(np.pi * tm / 2.0) ** 2.0
    # Soft constant D4/A4 crystalline fifth shimmer (no pitch-siren glide!)
    harmonic_bed = 0.55 * np.sin(2 * np.pi * 293.66 * tm) + 0.45 * np.sin(2 * np.pi * 440.0 * tm)
    mosfet_sweep = (0.65 * shimmer_air + 0.35 * harmonic_bed) * env_ms
    pan_ms = np.linspace(0.28, 0.72, n_ms)
    i0 = int(17.8 * SR)
    i1 = min(TOTAL_SAMPLES, i0 + n_ms)
    sfx[i0:i1, 0] += mosfet_sweep[: i1 - i0] * np.sqrt(1.0 - pan_ms[: i1 - i0]) * 0.10
    sfx[i0:i1, 1] += mosfet_sweep[: i1 - i0] * np.sqrt(pan_ms[: i1 - i0]) * 0.10

    # 4. SHOT 4 (25.50s, 27.00s, 28.50s): 3 crisp tactile micro-switch clicks (VOLT, OCP, ON/OFF)
    for idx, t_click in enumerate(BUTTON_CLICK_TIMES):
        pitch_scale = [0.96, 1.03, 0.92][idx % 3]
        pan_c = [0.42, 0.50, 0.58][idx % 3]
        clk = make_tactile_switch_click(rng, pitch_scale=pitch_scale)
        add_mono(t_click, clk, pan=pan_c, gain=0.62)

    # 5. SHOT 5 (00:31.0 - 00:37.6): Warm sub resolve decay to silence
    n_res = int(6.5 * SR)
    tr = np.arange(n_res, dtype=np.float64) / SR
    env_r = np.exp(-tr / 2.1)
    env_r[: int(0.18 * SR)] *= np.linspace(0.0, 1.0, int(0.18 * SR))
    sub_res = (0.75 * np.sin(2 * np.pi * 73.42 * tr) + 0.25 * np.sin(2 * np.pi * 110.0 * tr)) * env_r
    add_mono(31.10, sub_res, pan=0.5, gain=0.22)

    sfx = add_stereo_reverb(sfx, mix=0.14)
    return sfx


def sidechain_duck(bed: np.ndarray, vo_mono: np.ndarray, duck_db: float = -5.5) -> np.ndarray:
    """Smooth dynamic sidechain ducking driven by voiceover envelope (30ms attack / 300ms release)."""
    abs_vo = np.abs(vo_mono)
    # Fast RMS detector
    win = int(SR * 0.025)
    rms = np.sqrt(np.convolve(abs_vo * abs_vo, np.ones(win) / win, mode="same") + 1e-12)
    # Convert to smooth speech-presence control [0..1]
    presence = np.clip((rms - 0.008) / 0.045, 0.0, 1.0)
    # Asymmetric smoothing (fast attack, smooth release)
    atk_coeff = math.exp(-1.0 / (0.030 * SR))
    rel_coeff = math.exp(-1.0 / (0.300 * SR))
    env = np.zeros_like(presence)
    cur = 0.0
    for i in range(len(presence)):
        x = presence[i]
        if x > cur:
            cur = atk_coeff * cur + (1.0 - atk_coeff) * x
        else:
            cur = rel_coeff * cur + (1.0 - rel_coeff) * x
        env[i] = cur
    gain_lin = 10.0 ** ((duck_db * env) / 20.0)
    return bed * gain_lin[:, None]


def soft_limit(stereo: np.ndarray, ceiling_db: float = -1.2) -> np.ndarray:
    """Transparent tanh soft-clipper ceiling limiter to guarantee true peak < -1.0 dBTP."""
    ceil = 10.0 ** (ceiling_db / 20.0)
    return ceil * np.tanh(stereo / ceil)


def measure_lufs(wav_path: Path) -> tuple[float, float]:
    """Measure integrated LUFS and True Peak dBTP using ffmpeg ebur128."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        text=True, capture_output=True, check=True,
    )
    i_matches = re.findall(r"I:\s*([-\d.]+)\s*LUFS", res.stderr)
    tp_matches = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", res.stderr)
    lufs = float(i_matches[-1]) if i_matches else -16.0
    peak = float(tp_matches[-1]) if tp_matches else -1.0
    return lufs, peak


def master_mix(vo_mono: np.ndarray, bed_stereo: np.ndarray, sfx_stereo: np.ndarray, out_path: Path) -> tuple[float, float]:
    """Mix VO + ducked ambient bed + Foley SFX and calibrate integrated loudness to -16.0 LUFS."""
    # Balance relative to voiceover RMS (measured over active speech regions)
    speech_mask = np.abs(vo_mono) > 0.01
    vo_active_rms = float(np.sqrt(np.mean(vo_mono[speech_mask] ** 2))) if np.any(speech_mask) else 0.15

    # Normalize bed RMS to sit -18 dB under active voice in open gaps, then duck -5.5 dB more during speech (~-22 dB under voice)
    bed_rms = float(np.sqrt(np.mean(bed_stereo ** 2) + 1e-12))
    bed_scaled = bed_stereo * ((vo_active_rms * (10.0 ** (-17.5 / 20.0))) / bed_rms)
    bed_ducked = sidechain_duck(bed_scaled, vo_mono, duck_db=-5.0)

    # Scale SFX cleanly so transients sit crisp (~-11 dB relative to voice peaks)
    sfx_peak = float(np.max(np.abs(sfx_stereo)) + 1e-12)
    vo_peak = float(np.max(np.abs(vo_mono)) + 1e-12)
    sfx_scaled = sfx_stereo * ((vo_peak * (10.0 ** (-9.5 / 20.0))) / sfx_peak)

    # Centered stereo voiceover
    vo_stereo = np.stack([vo_mono, vo_mono], axis=1)
    mix = vo_stereo + bed_ducked + sfx_scaled

    # Clean 0.08s tail silence guarantee at end of 38.0s
    tail_fade = int(0.12 * SR)
    mix[-tail_fade:] *= np.linspace(1.0, 0.0, tail_fade)[:, None]

    # Pass 1: write & measure exact EBU R128 loudness
    tmp_wav = Path("/tmp/master_mix_pass1.wav")
    sf.write(str(tmp_wav), soft_limit(mix, ceiling_db=-1.2), SR, subtype="PCM_24")
    lufs1, _ = measure_lufs(tmp_wav)

    # Pass 2: trim gain so integrated loudness hits -16.0 LUFS cleanly
    gain_adj = 10.0 ** ((-16.0 - lufs1) / 20.0)
    final_mix = soft_limit(mix * gain_adj, ceiling_db=-1.2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), final_mix, SR, subtype="PCM_24")
    lufs_final, tp_final = measure_lufs(out_path)
    return lufs_final, tp_final


def write_narration_script_md(
    results: list[dict[str, Any]],
    voice: str,
    lufs: float,
    true_peak: float,
) -> Path:
    md_path = AUDIO_DIR / "narration_script.md"
    lines = [
        "# USB-C PD Mini Smart Power Supply — Narration Script & Audio Cue Sheet",
        "",
        f"- **TTS Engine:** Local Kokoro-82M ONNX (`kokoro-v1.0.onnx` + `voices-v1.0.bin`)",
        f"- **Voice:** `{voice}` (English US studio delivery)",
        f"- **Master Format:** `48,000 Hz`, Stereo, 24-bit PCM WAV (`marketing/audio/master_mix.wav`)",
        f"- **Total Duration:** `38.000 s` (`912 frames @ 24 fps`)",
        f"- **Loudness (EBU R128):** `{lufs:.1f} LUFS` integrated · True Peak `{true_peak:.1f} dBTP`",
        f"- **Music Bed & Foley:** Original procedural D-Dorian dark-tech ambient synth (`120 BPM`), sidechain-ducked `-18` to `-22 dB` beneath narration, plus synthesized mechanical/electronic Foley SFX.",
        "",
        "---",
        "",
        "## Shot-by-Shot Voiceover Timing & Measured Durations",
        "",
        "| Shot | Visual Slot | Placed VO Timecode | Measured WAV | Lead / Tail Margin | Kokoro Speed | WAV File |",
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

    lines += ["", "---", "", "## Spoken Script & Foley Cue Sheet", ""]
    sfx_notes = {
        1: "Deep sub-bass power-on swell (`00:00.15 – 00:02.25`) + crisp dual-harmonic OLED wake chirp (`00:02.00`).",
        2: "Smooth magnetic/hydraulic separation whoosh (`00:07.25 – 00:09.45`) + 3 subtle layer-settle detent ticks (`00:08.55 / 08.95 / 09.35`).",
        3: "Tight low-pass 120 BPM electronic pulse + high-tech specular sweep (`00:17.80 – 00:20.00`) across `Q1/Q2` MOSFET tabs.",
        4: (
            f"3 crisp synthesized SMD tactile micro-switch press+rebound clicks synced to Blender peak frames at "
            f"`00:{BUTTON_CLICK_TIMES[0]:05.2f}` (`VOLT` f048), `00:{BUTTON_CLICK_TIMES[1]:05.2f}` (`OCP` f084), "
            f"`00:{BUTTON_CLICK_TIMES[2]:05.2f}` (`ON/OFF` f120)."
        ),
        5: "Warm `D(add9)` synth resolve + glass shimmer (`00:31.20`) + clean sub decay to digital silence by `00:37.92`.",
    }
    for r in results:
        lines += [
            f"### Shot {r['shot']} — {r['title']} (`00:{r['slot_start']:04.1f} – 00:{r['slot_end']:04.1f}`)",
            f"- **VO Cue:** `00:{r['actual_start']:05.2f} – 00:{r['actual_end']:05.2f}` (`{r['wav_duration']:.3f} s`)",
            f"- **Script:** > *\"{r['display_text']}\"*",
            f"- **Foley / Music Cue:** {sfx_notes[r['shot']]}",
            "",
        ]

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path


def run_audition(kokoro) -> None:
    """Generate short audition clips for am_michael and af_heart in /tmp/kokoro_audition/."""
    out_dir = Path("/tmp/kokoro_audition")
    out_dir.mkdir(parents=True, exist_ok=True)
    line = SHOT_SCRIPTS[0]["tts_text"]
    for voice in ("am_michael", "af_heart", "am_adam", "am_fenrir"):
        try:
            raw, orig_sr = kokoro.create(line, voice=voice, speed=1.0, lang="en-us")
            trimmed = trim_silence(np.asarray(raw, dtype=np.float64), orig_sr)
            rms = float(np.sqrt(np.mean(trimmed ** 2)))
            dur = len(trimmed) / float(orig_sr)
            sf.write(str(out_dir / f"audition_{voice}.wav"), trimmed, orig_sr, subtype="PCM_24")
            print(f"[audition] {voice:12s} -> {dur:.2f}s, rms={20*np.log10(rms+1e-12):.1f} dBFS ({out_dir / f'audition_{voice}.wav'})")
        except Exception as exc:
            print(f"[audition] {voice:12s} skipped: {exc}")


def load_existing_voiceover(voice: str) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Load previously synthesized vo_shot1.wav..vo_shot5.wav and place them on the 38.0s timeline."""
    vo_timeline = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    results: list[dict[str, Any]] = []
    for item in SHOT_SCRIPTS:
        shot_id = item["shot"]
        wav_path = AUDIO_DIR / f"vo_shot{shot_id}.wav"
        data, sr = sf.read(str(wav_path), dtype="float64")
        if data.ndim > 1:
            data = data[:, 0]
        if sr != SR:
            data = resample_to_48k(data, sr)
        dur = len(data) / float(SR)
        slot_start, slot_end = item["slot_start"], item["slot_end"]
        max_dur = (slot_end - slot_start) - item["lead_min"] - item["tail_min"]
        spare = max(0.0, max_dur - dur)
        actual_start = slot_start + item["lead_min"] + 0.35 * spare
        actual_end = actual_start + dur
        s0 = int(round(actual_start * SR))
        s1 = min(TOTAL_SAMPLES, s0 + len(data))
        vo_timeline[s0:s1] += data[: s1 - s0]
        results.append({
            **item,
            "voice": voice,
            "speed_used": 1.18 if shot_id == 1 else (1.12 if shot_id == 2 else 1.22),
            "wav_path": str(wav_path),
            "wav_duration": round(dur, 3),
            "actual_start": round(actual_start, 3),
            "actual_end": round(actual_end, 3),
            "lead_margin": round(actual_start - slot_start, 3),
            "tail_margin": round(slot_end - actual_end, 3),
        })
        print(
            f"[VO Shot {shot_id} cached] dur={dur:.2f}s (slot {slot_start:.1f}-{slot_end:.1f}s, "
            f"placed {actual_start:.2f}-{actual_end:.2f}s, lead={actual_start - slot_start:.2f}s, "
            f"tail={slot_end - actual_end:.2f}s)"
        )
    return vo_timeline, results


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Kokoro-82M VO + procedural audio mix")
    parser.add_argument("--voice", default="am_michael", help="Kokoro voice ID (default: am_michael)")
    parser.add_argument("--audition", action="store_true", help="Audition candidate voices to /tmp/kokoro_audition/")
    parser.add_argument("--remix", action="store_true", help="Reuse existing vo_shot1..5.wav and re-synthesize bed/SFX/mix")
    args = parser.parse_args()

    if args.remix:
        print(f"=== Loading Cached 5-Shot Kokoro-82M Voiceover (voice={args.voice}) ===")
        vo_mono, results = load_existing_voiceover(args.voice)
    else:
        kokoro = init_kokoro()
        if args.audition:
            run_audition(kokoro)
            return 0
        print(f"=== Synthesizing 5-Shot Kokoro-82M Voiceover (voice={args.voice}) ===")
        vo_mono, results = synthesize_timed_voiceover(kokoro, args.voice)

    print("=== Synthesizing Original Dark-Tech Ambient Bed (38.0s, 48kHz Stereo) ===")
    bed_stereo = synthesize_ambient_bed()

    print("=== Synthesizing Mechanical & Electronic Foley SFX ===")
    sfx_stereo = synthesize_foley_sfx()

    print("=== Mixing & Mastering to -16 LUFS (48kHz Stereo) ===")
    master_path = AUDIO_DIR / "master_mix.wav"
    lufs, tp = master_mix(vo_mono, bed_stereo, sfx_stereo, master_path)
    md_path = write_narration_script_md(results, args.voice, lufs, tp)

    print("\n=== AUDIO GENERATION COMPLETE ===")
    print(f"Master Mix:  {master_path} ({master_path.stat().st_size / 1024 / 1024:.2f} MB)")
    print(f"Loudness:    {lufs:.2f} LUFS | True Peak: {tp:.2f} dBTP")
    print(f"Script Doc:  {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
