# Marketing & 3D Launch Video — USB-C PD Mini Smart Power Supply (Rev-B.2)

Complete 3D product launch film, storyboard, Blender 4.2 scene, local Kokoro-82M TTS voiceover pipeline, procedural soundscape, and FFmpeg compositor for the **USB-C PD Mini Smart Power Supply (Rev-B.2)**.

## Final Deliverable (v3 — Full HD 1080p Commercial Master)
- **[`usbc_pd_smart_psu_film_1080p.mp4`](usbc_pd_smart_psu_film_1080p.mp4)** (`1920 × 1080 @ 30 fps`, `30.000 s`, `900 frames`)
  - **Style:** Architectural daylight studio workbench (real laptop → USB-C cable → PSU → output leads → prototype DUT PCB), **Font E (`Chakra Petch` + `JetBrains Mono`)**, animated **Minimal Line HUD** leader callouts, **Bahasa Indonesia** mute-friendly subtitle bar, and **No-Logo GitHub QR End-Card** (`https://github.com/deenqtt/usbc-pd-smart-psu`).
  - **Audio:** Real **Gemini TTS `Charon` (English)** + studio Foley & Rhodes score (`-16.0 LUFS` / `-1.5 dBTP`, AAC `192 kbps`, `48 kHz` Stereo).
  - **Visual Reference:** [`v2/renders/qa_contact_sheet_v3_final.png`](v2/renders/qa_contact_sheet_v3_final.png) · Interactive Picker: [`v2/auditions/style_picker.html`](v2/auditions/style_picker.html)

## Previous Drafts
- [`usbc_pd_smart_psu_promo.mp4`](usbc_pd_smart_psu_promo.mp4) (`7.8 MB`, `38.000 s`, `1280×720 @ 24 fps`, dark-studio v1 draft)
  - **Visual Reference:** [`renders/final_contact_sheet.png`](renders/final_contact_sheet.png)

## Directory Structure

| Path | Description |
|---|---|
| `usbc_pd_smart_psu_promo.mp4` | Final mastered 38-second product launch video with Kokoro TTS narration, Foley/ambient mix & Rev-B.2 spec overlays |
| `STORYBOARD.md` | Master 5-shot creative direction, camera choreography, lighting spec & timecode cue sheet |
| `usbc_pd_smart_psu_scene.blend` | Master Blender 4.2 EEVEE Next studio scene (final Rev-B.2 PCB + final Bambu Lab enclosure STLs + packed OLED textures) |
| `assets/oled_*.png` | Pixel-accurate `1024×512` dual-color SSD1306 emissive OLED textures (`oled_on.png`, `oled_boot.png`, `oled_trip.png`) |
| `renders/shot1.mp4` .. `shot5.mp4` | Raw Blender 4.2 EEVEE Next 3D rendered shot clips (`1280×720 @ 24 fps`, H.264 CRF 16) |
| `renders/previews/shot*_preview.png` | High-resolution 3D hero keyframe stills for each shot |
| `renders/final_contact_sheet.png` | 3×2 verification contact sheet showing all 5 final composited shots & Rev-B.2 typography |
| `audio/narration_script.md` | Timed Kokoro-82M voiceover script & Foley sync cue sheet |
| `audio/vo_shot1.wav` .. `vo_shot5.wav` | Individual Kokoro-82M (`am_michael`) voiceover stems |
| `audio/master_mix.wav` | Final 48 kHz 24-bit stereo audio master (Kokoro VO + D-Dorian procedural ambient bed + synced mechanical Foley) |
| `scripts/make_oled_textures.py` | Generates crisp 8×-upscaled dual-color yellow/cyan OLED display textures |
| `scripts/generate_audio.py` | Reproducible local Kokoro-82M TTS + procedural synth/Foley generator & loudness master |
| `scripts/assemble_video.py` | FFmpeg video compositor with 2×-supersampled Rev-B.2 glass-pill overlays & A/V muxing |

## 5-Shot Structure (`38.0s` / `912 frames @ 24 fps`)

| Shot | Timecode | Frames | Highlight |
|---:|---|---:|---|
| **1** | `00:00.0 – 00:07.0` | `168` | Dark-studio hero silhouette, USB-C port rim sweep & dual-color OLED wake-up (`11.97 V / 10.21 W`) |
| **2** | `00:07.0 – 00:15.0` | `192` | 4-layer exploded assembly (`base`, Rev-B.2 3D PCB with `F1` fuse & `CH224A`, tactile plungers, `lid` + AMS inlay) |
| **3** | `00:15.0 – 00:24.0` | `216` | Apple-style macro PCB flyover (`J1/F1/D1/U1` → `R24/R29-30/U3` → `Q1/Q2 HT06P460S` → `U2/L1` → `U4 ESP32-C3` / `J3`) |
| **4** | `00:24.0 – 00:31.0` | `168` | OLED live telemetry close-up with sequential `VOLT` / `OCP` / `ON/OFF` tactile button presses synced to micro-switch Foley |
| **5** | `00:31.0 – 00:38.0` | `168` | Pocket-sized hero packshot & `CERN-OHL-S-2.0` Open Hardware end card |

## Reproducing the Pipeline (Linux, Zero `sudo`)

### 1. OLED Textures
```bash
python3 marketing/scripts/make_oled_textures.py
```

### 2. Local Kokoro-82M TTS & Master Audio Mix
Keep the Python environment and ONNX weights outside the repository (e.g., `/tmp/kokoro_env` and `/tmp/kokoro_models`):
```bash
uv venv /tmp/kokoro_env
uv pip install --python /tmp/kokoro_env/bin/python kokoro-onnx espeakng-loader soundfile numpy scipy

mkdir -p /tmp/kokoro_models
curl -L -o /tmp/kokoro_models/kokoro-v1.0.onnx \
  https://huggingface.co/fastrtc/kokoro-onnx/resolve/main/kokoro-v1.0.onnx
curl -L -o /tmp/kokoro_models/voices-v1.0.bin \
  https://huggingface.co/fastrtc/kokoro-onnx/resolve/main/voices-v1.0.bin

/tmp/kokoro_env/bin/python marketing/scripts/generate_audio.py
```

### 3. Final FFmpeg Video Assembly
```bash
python3 marketing/scripts/assemble_video.py
```
