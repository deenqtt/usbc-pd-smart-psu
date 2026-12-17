# USB-C PD Mini Smart Power Supply — Product Launch Video Storyboard

**Title:** *Pocket Lab Power* — USB-C PD Mini Smart Power Supply (Rev-B.2)  
**Target Duration:** `38.0 seconds` (`912 frames` @ `24 fps`)  
**Resolution & Aspect:** `1280 × 720` (16:9 HD), H.264 (`yuv420p`, CRF 18, AAC 192 kbps)  
**Render Engine:** Blender 4.2 **EEVEE Next** (dark studio cyclorama, overhead gradient softbox + cyan/amber rim lighting, crisp DOF)  
**Audio Pipeline:** Local **Kokoro-82M TTS** (`am_michael`, crisp English tech-launch narration) + procedural dark-tech ambient pulse & mechanical Foley SFX + FFmpeg mastering

---

## Visual Direction & Aesthetic Pillars

Inspired by **Teenage Engineering** (honest industrial design, playful tactile accents), **Flipper Zero** (proudly exposed electronics & open hardware spirit), and **Apple Macro Cinematography** (heavy robotic-arm camera moves, sweeping softbox speculars, shallow depth of field):

- **Environment:** Obsidian-charcoal dark studio (`#080A0E`) with subtle semi-gloss matte slate floor reflection.
- **Lighting:** Large overhead rectangular gradient softbox (soft cool white), tight cyan rim light (`#38BDF8`) tracing left/back edges, warm amber key/accent rim (`#F59E0B`) catching ENIG gold pads and copper traces.
- **Materials:**
  - **Enclosure:** Matte charcoal-graphite 3D-printed filament (`#1D2129`, micro-roughness `0.42`), crisp engraved top labels.
  - **Tactile Buttons (`VOLT`, `OCP`, `ON/OFF`):** Matte dark charcoal (`VOLT`, `OCP`) with a Teenage Engineering-inspired matte signal-orange accent on `ON/OFF` (`#EA580C`) — or cohesive dark anodized charcoal + orange ring.
  - **PCB:** Real KiCad 3D board (`hardware/exports/`), satin deep solder-mask green (`#143D28`), ENIG gold pads, brushed stainless `ESP32-C3` RF shield, signature green `5.08 mm` terminal block `J3`.
  - **OLED Display:** Real 0.96" dual-color `SSD1306` emissive shader (top 16 rows glowing golden-yellow `#FFD628`, bottom 48 rows glowing electric cyan `#5AC8FF`) displaying authentic Rev-B.1 telemetry (`11.97 V`, `0.853 A`, `10.21 W`, `OCP 1.5A`).

---

## Shot-by-Shot Breakdown (5 Hero Shots = 38.0s)

### Shot 1 — Hero Silhouette & Wake-Up Reveal
- **Timecode:** `00:00.0 – 00:07.0` (`7.0 s` | `168 frames`, `f001–f168`)
- **Action:** Starts in near-darkness on the low-angle front-left silhouette of the enclosed PSU; an overhead/rim light sweeps across the chamfered edge and USB-C cutout, then the camera performs a smooth heavy dolly-out and gentle 3/4 orbit as the dual-color OLED illuminates (`12.00 V | ON`).
- **Camera:** 85 mm → 55 mm cinematic push-out/arc, gentle ease-in/ease-out, shallow DOF (`f/2.8`) pulling onto the OLED and USB-C edge.
- **On-Screen Typography (FFmpeg overlay):**
  - `00:02.0 – 00:06.5`: Subtle minimal title bottom-left: **`USB-C PD SMART PSU`** / *`90.6 × 59.6 mm · Pocket Lab Power`*
- **Voiceover (`00:00.5 – 00:06.5`):**
  > *"Benchtop precision. Pocket-sized form. Meet the USB-C PD Mini Smart Power Supply."*
- **SFX:** Deep sub-bass power-on swell + subtle crisp OLED wake chirp.

---

### Shot 2 — Exploded Enclosure & Precision PCB Reveal
- **Timecode:** `00:07.0 – 00:15.0` (`8.0 s` | `192 frames`, `f001–f192`)
- **Action:** From a clean 3/4 hero angle, the enclosure smoothly separates vertically along Z with damped mechanical easing: `lid_upright` + OLED module rise `+42 mm`, the 3 tactile button plungers float at `+24 mm`, exposing the full KiCad 3D PCB suspended `+8 mm` above `base`. Camera slowly orbits 35° around the exploded stack.
- **Camera:** 50 mm smooth robotic arc, `f/4.0` keeping the full exploded stack crisp.
- **On-Screen Typography (FFmpeg overlay):**
  - `00:08.5 – 00:14.2`: Clean architectural spec pills right/bottom:
    - **`5V · 9V · 12V · 15V · 20V`** *(USB-C PD via WCH CH224A)*
    - **`Up to 3.0 A / 60 W`** *(5 A Fuse + SMBJ22A TVS Protected)*
- **Voiceover (`00:07.4 – 00:14.6`):**
  > *"Engineered down to the millimeter. Plug into any USB-C PD charger for five to twenty volts—up to sixty watts of clean, programmable power."*
- **SFX:** Smooth hydraulic/magnetic separation whoosh + crisp precision clicks as layers settle.

---

### Shot 3 — Macro Power Path & Hardware e-Fuse Flyover
- **Timecode:** `00:15.0 – 00:24.0` (`9.0 s` | `216 frames`, `f001–f216`)
- **Action:** Lid hidden/cleared; ultra-close Apple-style macro tracking glide low over the bare PCB from left to right:
  1. `J1` USB-C port + `F1` `5A 63V` fast-acting fuse + `D1` `SMBJ22A` surge TVS + `U1` `CH224A`
  2. `R24` 20 mΩ 2512 shunt + `U3` `INA226` high-side monitor (`10 Ω` dV/dt protected)
  3. Back-to-back `Q1 / Q2` (`HT06P460S` `-60 V` P-MOSFETs) (glowing amber/cyan rim reflection sweeping across the metal tabs)
  4. `U2 / L1` 60V-rated 3.3V buck → `U4` `ESP32-C3` RF module (with `IO0` pre-switch `VBUS_PD` ADC) & green `J3` 5.08 mm output terminal.
- **Camera:** 85 mm macro tracking glide, shallow DOF (`f/5.6`) with animated focus distance tracking `R24 → Q1/Q2 → U4`.
- **On-Screen Typography (FFmpeg overlay):**
  - `00:16.0 – 00:19.8`: **`Back-to-Back -60V P-MOSFETs (HT06P460S)`** · *Blocks Reverse Back-Feed*
  - `00:20.0 – 00:23.6`: **`INA226 Hardware e-Fuse (<0.4 ms)`** · *5A Fuse + 100 mA–3.0 A OCP Cutoff*
- **Voiceover (`00:15.3 – 00:23.6`):**
  > *"Protected by back-to-back MOSFETs and a hardware INA226 e-Fuse—cutting off overcurrent faults in sub-milliseconds while blocking reverse back-feed."*
- **SFX:** Tight low-pass electronic pulse + subtle high-tech sweep on MOSFET pass.

---

### Shot 4 — OLED Live Telemetry & Tactile Controls
- **Timecode:** `00:24.0 – 00:31.0` (`7.0 s` | `168 frames`, `f001–f168`)
- **Action:** Re-assembled enclosure snaps cleanly closed (or starts cleanly assembled in crisp close-up) from a dramatic top-front 3/4 macro view. The dual-color 0.96" OLED glows vibrantly (`SET 12V OCP 1.5A | ON`, `11.97 V`, `0.853 A`, `10.21 W` + OCP bar). One by one, the three tactile buttons (`VOLT`, `OCP`, `ON/OFF`) subtly depress (`-0.8 mm`) and rebound with satisfying mechanical timing as the camera glides smoothly across the faceplate.
- **Camera:** 70 mm close-up glide across OLED → tactile buttons, `f/2.8`.
- **On-Screen Typography (FFmpeg overlay):**
  - `00:25.0 – 00:30.5`: **`0.96" Dual-Color OLED`** · *Live V / A / W + Tactile VOLT · OCP · ON/OFF*
- **Voiceover (`00:24.4 – 00:30.6`):**
  > *"Real-time voltage, current, and wattage on a crisp dual-color OLED—with instant tactile control over voltage profiles and OCP limits."*
- **SFX:** Three crisp tactile micro-switch click Foley sounds synchronized to the button presses.

---

### Shot 5 — Pocket-Sized Hero Packshot & Open-Hardware End Card
- **Timecode:** `00:31.0 – 00:38.0` (`7.0 s` | `168 frames`, `f001–f168`)
- **Action:** Smooth pull-back to a centered hero packshot of the finished assembled unit angled gracefully on the dark reflective floor, OLED glowing cleanly, subtle rim light holding its silhouette while the top/bottom framing leaves clean breathing room for the closing title lockup and open-hardware badge. Gentle fade to black over the last `0.8 s`.
- **Camera:** 60 mm slow pull-back & gentle 12° hero settle.
- **On-Screen Typography (FFmpeg overlay):**
  - `00:32.0 – 00:37.5`:
    - **`USB-C PD MINI SMART PSU · REV-B.2`**
    - *`5–20V · 3A Max · CH224A · Hardware e-Fuse · ESP32-C3 · 3D-Print Ready`*
    - *`CERN-OHL-S-2.0 Open Hardware`*
- **Voiceover (`00:31.4 – 00:37.2`):**
  > *"Open hardware. Ready for your workbench. USB-C PD Smart PSU—build safer, test faster."*
- **SFX:** Warm synth chord resolve + clean sub decay to silence at `00:38.0`.

---

## Asset Coordination & Deliverables
- **From `@hw-eng`:** Final 3D PCB export (`hardware/exports/usbc_pd_smart_psu.glb` or `.wrl`/`.step` + high-res top/bottom PNGs)
- **From `@case-eng`:** Fixed, watertight STLs (`mechanical/case/psu_case_base.stl`, `psu_case_lid_upright.stl`, `psu_case_buttonx3.stl`, `psu_case_assembly.stl`)
- **Owned by `mkt-lead`:** `marketing/STORYBOARD.md`, `marketing/assets/oled_*.png`, `marketing/README.md`, QA & final review
- **Owned by `mkt-blender`:** `marketing/usbc_pd_smart_psu_scene.blend`, `marketing/renders/shot1.mp4` … `shot5.mp4` (or frame sequences), hero keyframe previews
- **Owned by `mkt-audio`:** `marketing/scripts/generate_audio.py`, `marketing/scripts/assemble_video.py`, `marketing/audio/narration_script.md`, `marketing/audio/*.wav`, `marketing/usbc_pd_smart_psu_promo.mp4`
