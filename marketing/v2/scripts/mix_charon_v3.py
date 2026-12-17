#!/usr/bin/env python3
"""Remaster 30.000 s audio mix using real Gemini TTS 'Charon' English VO + v2 studio Foley & Rhodes score."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO / "marketing" / "v2" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import generate_audio_v2 as ga  # noqa: E402

SR = 48000
TOTAL_DUR = 30.000
TOTAL_SAMPLES = int(round(SR * TOTAL_DUR))

CHARON_DIR = REPO / "marketing" / "v2" / "audio_charon"

SHOTS = [
    {
        "shot": 1, "slot_start": 0.0, "slot_end": 6.0, "pref_start": 0.45, "max_dur": 5.10, "max_pause": 0.24,
        "en": "Plug into any USB-C PD port. Instant lab power, right on your desk.",
        "id": "Colokkan ke port USB-C PD mana saja. Power supply lab instan, langsung di meja kerja Anda.",
    },
    {
        "shot": 2, "slot_start": 6.0, "slot_end": 12.0, "pref_start": 6.50, "max_dur": 5.10, "max_pause": 0.24,
        "en": "Dial in five to twenty volts. Press once, and bring your prototype to life.",
        "id": "Atur lima hingga dua puluh volt. Tekan sekali, dan hidupkan prototipe Anda.",
    },
    {
        "shot": 3, "slot_start": 12.0, "slot_end": 16.5, "pref_start": 12.15, "max_dur": 4.15, "max_pause": 0.20,
        "en": "Hit a fault? The hardware e-fuse cuts power in point-four milliseconds.",
        "id": "Terjadi short? Hardware e-fuse memutus daya dalam 0,4 milidetik.",
    },
    {
        "shot": 4, "slot_start": 16.5, "slot_end": 23.5, "pref_start": 17.40, "max_dur": 5.10, "max_pause": 0.24,
        "en": "Every millimeter engineered for the bench. Built to protect, designed to print.",
        "id": "Setiap milimeter dirancang untuk meja kerja. Aman memproteksi, siap cetak 3D.",
    },
    {
        "shot": 5, "slot_start": 23.5, "slot_end": 30.0, "pref_start": 23.75, "max_dur": 4.80, "max_pause": 0.28,
        "en": "USB-C PD Smart PSU. Pocket power, done right.",
        "id": "USB-C PD Smart PSU. Power supply saku, dibuat dengan benar.",
    },
]


def tighten_long_pauses(x: np.ndarray, sr: int, max_pause_s: float = 0.24, thresh_db: float = -40.0) -> np.ndarray:
    """Shorten dead-air pauses longer than max_pause_s while preserving natural micro-pauses & zero clicks."""
    win = int(sr * 0.015)
    hop = win
    n_frames = len(x) // hop
    if n_frames < 4:
        return x
    peak = float(np.max(np.abs(x)) + 1e-9)
    thresh = peak * (10.0 ** (thresh_db / 20.0))

    silent = np.array([np.sqrt(np.mean(x[i * hop : (i + 1) * hop] ** 2)) < thresh for i in range(n_frames)])
    # Find silent runs
    out_chunks = []
    xf = int(sr * 0.012)
    i = 0
    last_sample = 0
    while i < n_frames:
        if not silent[i]:
            i += 1
            continue
        j = i
        while j < n_frames and silent[j]:
            j += 1
        s0, s1 = i * hop, min(len(x), j * hop)
        dur = (s1 - s0) / sr
        if s0 > 0 and s1 < len(x) and dur > max_pause_s:
            keep = int(max_pause_s * sr)
            cut_l = s0 + keep // 2
            cut_r = s1 - (keep - keep // 2)
            out_chunks.append(x[last_sample : cut_l + xf])
            last_sample = max(cut_l, cut_r - xf)
        i = j
    out_chunks.append(x[last_sample:])

    if len(out_chunks) == 1:
        return out_chunks[0]
    res = out_chunks[0].copy()
    for nxt in out_chunks[1:]:
        n_xf = min(xf, len(res) // 3, len(nxt) // 3)
        if n_xf > 2:
            fade_out = 0.5 + 0.5 * np.cos(np.pi * np.linspace(0, 1, n_xf))
            fade_in = 1.0 - fade_out
            res[-n_xf:] = res[-n_xf:] * fade_out + nxt[:n_xf] * fade_in
            res = np.concatenate([res, nxt[n_xf:]])
        else:
            res = np.concatenate([res, nxt])
    return res


def time_fit_wav(x: np.ndarray, sr: int, max_dur: float) -> tuple[np.ndarray, float]:
    dur = len(x) / sr
    if dur <= max_dur:
        return x, 1.0
    factor = min(1.25, dur / max_dur)
    tmp_in = Path("/tmp/_charon_in.wav")
    tmp_out = Path("/tmp/_charon_out.wav")
    sf.write(str(tmp_in), x, sr, subtype="PCM_24")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_in),
         "-af", f"atempo={factor:.4f}", "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s24le", str(tmp_out)],
        check=True,
    )
    y, _ = sf.read(str(tmp_out), dtype="float64")
    return y, factor


def extend_stereo_to_30s(arr_28s: np.ndarray) -> np.ndarray:
    """Extend 28.0 s stereo score/sfx smoothly to 30.0 s with gentle tail decay."""
    out = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float64)
    n = min(len(arr_28s), TOTAL_SAMPLES)
    out[:n] = arr_28s[:n]
    return out


def main() -> None:
    # Override ga globals cleanly for 30s mastering
    ga.TOTAL_DURATION = TOTAL_DUR
    ga.TOTAL_SAMPLES = TOTAL_SAMPLES

    # Generate v2 score & Foley on 28s, then extend cleanly to 30.0s with gentle sustained chord tail
    ga.TOTAL_DURATION = 28.0
    ga.TOTAL_SAMPLES = int(round(SR * 28.0))
    score_28 = ga.synthesize_minimalist_score()
    sfx_28 = ga.synthesize_foley_sfx()

    ga.TOTAL_DURATION = TOTAL_DUR
    ga.TOTAL_SAMPLES = TOTAL_SAMPLES
    score = extend_stereo_to_30s(score_28)
    sfx = extend_stereo_to_30s(sfx_28)

    # Add gentle extra Rhodes Fmaj9 shimmer tail across 25.0–29.8 s so the QR end-card feels warm & resolved
    t_tail = np.arange(int(4.8 * SR), dtype=np.float64) / SR
    tail_env = np.sin(np.pi * np.clip(t_tail / 1.2, 0, 0.5)) * np.exp(-np.maximum(0.0, t_tail - 0.6) / 1.65)
    # Fade to exact zero over last 0.4s
    fade_end = np.clip((4.8 - t_tail) / 0.45, 0.0, 1.0)
    chord = (
        0.35 * np.sin(2 * np.pi * 174.61 * t_tail)  # F3
        + 0.30 * np.sin(2 * np.pi * 261.63 * t_tail)  # C4
        + 0.25 * np.sin(2 * np.pi * 329.63 * t_tail)  # E4
        + 0.20 * np.sin(2 * np.pi * 392.00 * t_tail)  # G4
    ) * tail_env * fade_end * 0.045
    i0 = int(25.0 * SR)
    score[i0 : i0 + len(chord), 0] += chord
    score[i0 : i0 + len(chord), 1] += chord * 0.96

    vo_mono = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    timings = []

    for s in SHOTS:
        raw, orig_sr = sf.read(str(CHARON_DIR / f"vo_shot{s['shot']}.wav"), dtype="float64")
        if raw.ndim > 1:
            raw = raw.mean(axis=1)
        x = ga.resample_to_48k(raw, orig_sr)
        x = ga.trim_silence(x, SR, thresh_db=-44.0, pad_ms=20.0)
        x = tighten_long_pauses(x, SR, max_pause_s=s["max_pause"])
        x, tempo = time_fit_wav(x, SR, s["max_dur"])
        x = ga.process_voice_clip(x)
        # Normalize each Charon clip to consistent speech RMS (-18 dBFS) so all 5 shots have identical presence!
        mask = np.abs(x) > 0.01
        rms = float(np.sqrt(np.mean(x[mask] ** 2))) if np.any(mask) else 0.1
        x = x * (0.14 / (rms + 1e-9))

        dur = len(x) / SR
        start_s = s["pref_start"]
        if start_s + dur > s["slot_end"] - 0.15:
            start_s = max(s["slot_start"] + 0.12, s["slot_end"] - 0.15 - dur)
        idx = int(round(start_s * SR))
        end_idx = min(TOTAL_SAMPLES, idx + len(x))
        vo_mono[idx:end_idx] += x[: end_idx - idx]

        timings.append({
            "shot": s["shot"],
            "start": round(start_s, 3),
            "end": round(start_s + dur, 3),
            "dur": round(dur, 3),
            "tempo": round(tempo, 3),
            "en": s["en"],
            "id": s["id"],
        })
        print(f"Shot {s['shot']}: {start_s:05.2f}s -> {start_s+dur:05.2f}s ({dur:.2f}s, tempo={tempo:.2f}x)")

    out_wav = CHARON_DIR / "master_mix_v3_charon.wav"
    metrics = ga.master_mix_two_pass_loudnorm(vo_mono, score, sfx, out_wav)
    (CHARON_DIR / "vo_timings_v3.json").write_text(json.dumps({"timings": timings, "metrics": metrics}, indent=2))
    print("\n=== v3 CHARON MASTER AUDIO ===")
    print(f"File:     {out_wav}")
    print(f"Duration: {metrics['duration_s']:.3f}s | Loudness: {metrics['lufs']:.2f} LUFS | LRA: {metrics['lra']:.1f} LU | TP: {metrics['true_peak']:.2f} dBTP")


if __name__ == "__main__":
    main()
