# USB-C PD Smart PSU (Rev-B.2) — v2 Narration Script & Audio Cue Sheet

- **TTS Engine:** Local Kokoro-82M ONNX (`kokoro-v1.0.onnx` + `voices-v1.0.bin`)
- **Selected Voice:** `am_adam` (warm, natural modern commercial tone; zero rushed cadence)
- **Word Count:** `58 words` across `28.000 s` (generous breathing room around Foley cues)
- **Master Audio File:** `marketing/v2/audio/master_mix_v2.wav` (`48,000 Hz`, Stereo, 24-bit PCM WAV)
- **Exact Duration:** `28.000 s` (`1,344,000 samples` = `840 frames @ 30 fps`)
- **Loudness (EBU R128 `loudnorm I=-16:TP=-1.5:LRA=11`):** `-16.00 LUFS` integrated · LRA `3.3 LU` · True Peak `-1.80 dBTP` · Sample Peak `-1.83 dBFS` (zero clipping)
- **Sound Design:** Restrained Teenage Engineering / Apple studio aesthetic — warm Scandinavian room air, muted felt-marimba & vintage Rhodes harmony (`Fmaj9`, `108 BPM`), surgical mute on `0.4 ms` e-fuse trip, and frame-locked tactile Foley.

---

## Shot-by-Shot Voiceover Timings (Verified Measured Durations)

| Shot | Visual Slot (`30 fps`) | Placed VO Timecode | Measured Clip | Lead / Tail Breathing | Kokoro Speed | WAV File |
|---:|---|---|---:|---|---:|---|
| **Shot 1** | `00:00.0 – 00:06.0` | `00:00.90 – 00:05.43` | `4.528 s` | `+0.90 s` / `+0.57 s` | `0.98x` | `vo_shot1.wav` |
| **Shot 2** | `00:06.0 – 00:12.0` | `00:06.85 – 00:11.08` | `4.231 s` | `+0.85 s` / `+0.92 s` | `0.98x` | `vo_shot2.wav` |
| **Shot 3** | `00:12.0 – 00:16.5` | `00:12.25 – 00:16.18` | `3.927 s` | `+0.25 s` / `+0.32 s` | `0.98x` | `vo_shot3.wav` |
| **Shot 4** | `00:16.5 – 00:23.5` | `00:17.55 – 00:21.78` | `4.227 s` | `+1.05 s` / `+1.72 s` | `0.98x` | `vo_shot4.wav` |
| **Shot 5** | `00:23.5 – 00:28.0` | `00:23.72 – 00:27.48` | `3.762 s` | `+0.22 s` / `+0.52 s` | `0.98x` | `vo_shot5.wav` |

---

## Spoken Script & Synchronized Foley Cues

### Shot 1 — The Connection (`00:00.0 – 00:06.0`)
- **VO Window:** `00:00.90 – 00:05.43` (`4.528 s`)
- **Line:** > *"Plug into any USB-C PD port. Instant lab power, right on your desk."*
- **Foley / Score Cue:** Subtle Scandinavian studio room warmth → crisp metallic USB-C plug insertion *click-snick* (`00:01.93`, `f058`) → delicate glass/sine OLED wake chime (`00:02.13`, `f064`).

### Shot 2 — Live Power on the Bench (`00:06.0 – 00:12.0`)
- **VO Window:** `00:06.85 – 00:11.08` (`4.231 s`)
- **Line:** > *"Dial in five to twenty volts. Press once, and bring your prototype to life."*
- **Foley / Score Cue:** Crisp tactile micro-switch *click* (`00:07.03`, `f031`) + soft rebound → subtle relay-engage pulse (`00:07.20`, `f036`) → warm muted felt-marimba / Rhodes pulse entering underneath.

### Shot 3 — Sub-Millisecond Safety (`00:12.0 – 00:16.5`)
- **VO Window:** `00:12.25 – 00:16.18` (`3.927 s`)
- **Line:** > *"Hit a fault? The hardware e-fuse cuts power in point-four milliseconds."*
- **Foley / Score Cue:** Brief subtle current-rise tick (`00:13.25`) → ultra-crisp electronic safety cutoff *snap* (`00:13.40`, `f042`) with instantaneous music mute → clean calm studio breath.

### Shot 4 — Choreographed Exploded Architecture (`00:16.5 – 00:23.5`)
- **VO Window:** `00:17.55 – 00:21.78` (`4.227 s`)
- **Line:** > *"Every millimeter engineered for the bench. Built to protect, designed to print."*
- **Foley / Score Cue:** Smooth pneumatic air-separation whoosh (`00:17.00`, `f015`) + three ascending precision micro-ticks synced to 4-frame button stagger (`00:17.20`, `00:17.33`, `00:17.47`) + airy suspension shimmer + deeply satisfying damped magnetic *thock-click* on reassembly (`00:22.90`, `f192`).

### Shot 5 — Hero Desk Packshot & Minimalist Sign-Off (`00:23.5 – 00:28.0`)
- **VO Window:** `00:23.72 – 00:27.48` (`3.762 s`)
- **Line:** > *"USB-C PD Smart PSU. Pocket power, done right."*
- **Foley / Score Cue:** Warm minimalist `Fmaj9` Rhodes harmonic chord resolve (`00:23.55`) gently decaying to pure silence at `00:28.00`.
