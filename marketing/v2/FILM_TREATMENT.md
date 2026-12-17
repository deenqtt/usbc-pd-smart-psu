# USB-C PD Mini Smart Power Supply (Rev-B.2) — Product Launch Film Treatment (v2)

**Format & Master Delivery:** `1920 × 1080` Full HD · `30 fps` · `28.0 seconds` (`840 frames`) · H.264 High (`yuv420p`, CRF 15, `+faststart`) · AAC 48 kHz 192 kbps (`-16 LUFS` broadcast/web loudness)  
**Final Master Path:** `marketing/usbc_pd_smart_psu_film_1080p.mp4`  
**Working Directory:** `marketing/v2/`

---

## 1. Creative Reboot Philosophy (Why v1 Failed & How v2 Solves Every Issue)

| v1 Failure Mode | v2 Creative & Technical Mandate |
|---|---|
| **Weak dark-void look** (black box floating in cyan/orange neon void) | **Real architectural studio workbench**: warm pale Scandinavian oak tabletop (`#C8A882`) + matte dark-slate silicone ESD workbench mat (`#242932`) with subtle laser-etched 10 mm grid + diffused overhead daylight softbox (`5600K`) + soft window key + crisp contact shadows. Zero gamer neon flood! |
| **Feels like "AI slop"** (dark-glass rounded pills, colored dots, robotic datasheet VO) | **Restraint-first Apple / Teenage Engineering / Braun minimalism**: ZERO pill boxes, ZERO colored status dots, ZERO datasheet jargon dumps. Sparse 2–5 word Noto Sans titles placed cleanly in natural negative space. Natural, concise, human-paced narration (~56 words across 28 seconds) with deliberate breathing room. |
| **No real-world physical usage** | **Complete live power chain on desk**: Anodized silver laptop corner (left) → braided charcoal USB-C cable with machined metal Type-C plug physically sliding into `J1` → dual-color OLED waking up → red (`+VOUT`) & black (`GND`) silicone leads with metallic ferrules clamped into the green Phoenix `J3` terminal → powering a detailed **prototype DUT PCB** whose emerald Power LED & amber Activity LED visibly illuminate on button press and extinguish instantly on OCP trip! |
| **Stiff exploded view & blurry 720p** | **Razor-sharp Full HD `1920×1080 @ 30 fps`** (`f/6.3–f/8.0` crisp focus, zero soft-DOF vaseline) + **cinema-grade Bezier S-curve choreography**: staggered overlapping action (`Lid + Inlay + OLED` → `VOLT` → `OCP` → `ON/OFF` 4-frame cascade with gentle settle → `Rev-B.2 PCB`), continuous smooth orbital parallax, and damped magnetic snap-back reassembly. |

---

## 2. Visual Language, Lighting & Material Direction

### Architectural Workbench Environment
- **Desk Surface:** Warm Scandinavian light oak / birch wood desk (`1.2 m × 0.8 m`, procedural subtle wood grain, warm `#C6A987`, roughness `0.42`, specular `0.45`). Visible framing the left, front, and back-right margins of the shot.
- **ESD Workbench Mat:** Centered matte dark-slate silicone ESD mat (`380 × 240 × 2.5 mm`, chamfered bevel edge, `#242830`, fine micro-grain roughness `0.62`, subtle procedural 10 mm architectural grid lines in muted `#333944` — crisp and authentic, zero glow).
- **World & Softbox Lighting (Daylight Architectural Studio):**
  - **World Background:** Soft neutral studio architectural cyclorama/bounce (`#CFD4DC` at `0.38` strength — bright, grounded, modern studio ambient; NEVER black void!).
  - **Overhead Main Softbox:** Large diffused rectangular `Area` light (`1.0 × 0.65 m`, `5600K` clean daylight white, positioned overhead slightly front-left) creating smooth broad specular gradients across the matte charcoal shell, OLED glass bevel, aluminum laptop, and emerald PCB mask.
  - **Architectural Window Key (Left-Front):** Warm-neutral `5000K` directional softbox grazing across the laptop edge, braided cable texture, button chamfers, and silkscreen.
  - **Clean Separation Kicker (Back-Right):** Subtle `6200K` crisp white rim highlighting the top chamfer of the charcoal enclosure, green Phoenix terminal, red/black silicone wires, and DUT board components.
  - **Color Management:** `AgX` (Medium High Contrast or Punchy, calibrated so white/oak highlights stay natural, dark charcoal preserves rich chamfer detail, and OLED yellow/cyan stays vivid without blowing out).

### Product & Real-World Physical Props (Exact Millimeter Coordinates)
> **Scene Scale:** Keep Blender units in meters (`1 mm = 0.001 m`), with the PSU centered at **`(0, 0, 0)` on top of the ESD mat (`Z_mat_top = 0.000 m`)**, i.e., apply offset `(-0.0425, -0.0270, 0.0)` to OpenSCAD mm coordinates so the `85×54 mm` PCB center sits cleanly at world `X = 0, Y = 0` and base floor sits flush on the ESD mat at `Z = 0.000 m`!

| Asset / Prop | Exact Geometry & Material Spec | Anchoring & Alignment (Relative to OpenSCAD PCB Origin `(0,0,0)` → World Center `(-42.5, -27.0, 0)` mm) |
|---|---|---|
| **PSU Enclosure Base** | `mechanical/case/psu_case_base.stl` — Matte graphite-charcoal PLA (`#22262E`, micro-layer subtle texture, roughness `0.46`) | Seated flush on ESD mat (`Z = 0.0 mm`). Outer bbox `90.6 × 59.6 × 24.6 mm`. |
| **PSU Enclosure Lid** | `mechanical/case/psu_case_lid_upright.stl` — Matching matte graphite-charcoal (`#252A33`, roughness `0.44`) | Seated at `Z_lid_bot = 24.6 mm`, `Z_lid_top = 26.6 mm`. |
| **Lid AMS Text Inlay** | `mechanical/case/psu_case_lid_inlay_upright.stl` — Crisp light architectural warm-gray (`#C8CDD6`, matte roughness `0.38`) | Seated flush inside engraved top labels (`USB-C PD SMART PSU`, `VOLT`, `OCP`, `ON/OFF`, `+`, `-`, `USB-C`, `DBG`). |
| **3× Tactile Buttons** | 3 separate instances of `mechanical/case/psu_case_button.stl` so each animates independently! `BTN_VOLT` & `BTN_OCP`: matte charcoal (`#1A1D24`, roughness `0.38`); `BTN_ONOFF`: Teenage Engineering signal-orange (`#E8561A`, roughness `0.34`). | OpenSCAD `(x, y, z)`: `VOLT` `(39.0, 4.0, 13.0)`, `OCP` `(50.5, 4.0, 13.0)`, `ON/OFF` `(62.0, 4.0, 13.0)` mm. Protrudes `1.5 mm` above lid (`Z = 28.1 mm`). |
| **Rev-B.2 KiCad PCB** | `hardware/exports/usbc_pd_smart_psu.glb` — Preserve authentic KiCad PBR textures: deep satin emerald solder mask, ENIG gold pads, silver USB-C `J1`, green Phoenix `J3`, brushed `ESP32-C3` shield, crisp silkscreen. | Seated on M3 standoffs: PCB bottom `Z = 7.0 mm`, top `Z = 8.6 mm`. Verify exact alignment of `J1` in left cutout, `J3` in back-right notch, and tactile switches under the 3 buttons! |
| **0.96" Dual-Color OLED** | Modeled glass + dark PCB module tucked beneath lid (`26.7 × 19.26 mm` dark tinted glass `roughness 0.05` + crisp emissive display plane at active window `23.6 × 12.6 mm`, center OpenSCAD `(28.0, 23.2, 24.55) mm`). | 4 ultra-crisp **`2048 × 1024`** OLED textures (upgraded 2× resolution from v1!): `oled_off.png` (pure dark glass), `oled_boot.png`, `oled_standby.png` (`SET 12V OCP 1.5A | OFF`), `oled_on.png` (`11.98 V · 0.420 A · 5.03 W | ON`), `oled_trip.png` (`!! TRIP OCP 1.5A · 1.62A · 0.4 ms · OUTPUT CUT OFF`). |
| **Laptop Corner (Left)** | Sleek anodized silver aluminum unibody laptop corner (`#CFD3D9`, metallic `0.92`, roughness `0.24`), machined chamfered right edge resting on oak desk / left edge of ESD mat (`X ≈ -220..-115 mm`), dark rubber feet, subtle dark-recessed USB-C PD port aligned at `Y ≈ 0`, `Z ≈ 9 mm`, subtle dark keyboard/speaker hint on top surface. | Provides unmistakable real-world USB-C PD power source context without stealing focus from the PSU. |
| **Braided USB-C Cable & Plug** | Modeled USB-C connector: brushed stainless metal plug tongue (`8.4 × 2.5 × 6.5 mm`), chamfered matte dark-aluminum overmold (`11.4 × 6.4 × 17.5 mm`) with tactile grip ribs & molded TPE strain-relief boot (`8 mm`), connected to a realistic curved braided dark-charcoal cable (`4.2 mm Ø`, procedural braided weave normal/roughness) running smoothly from the laptop's USB-C port to the PSU's left `J1` port! | **CRITICAL ALIGNMENT:** Plug centerline aligned dead-center on `J1` (`OpenSCAD y = 27.0 mm, z = 10.2 mm`, i.e., world `Y = 0.0 mm, Z = 10.2 mm`). Unplugged start position `X_plug = -18 mm` clear of `J1`; plugged seated position flush inside `J1` cutout (`X_overmold_front = out_x0 = -2.8 mm`, metal tongue inserted inside `J1`!). Use a curve hook/shape-key or sliding rig so the cable flexes cleanly as the plug glides into `J1`! |
| **Red (`+VOUT`) & Black (`GND`) Silicone Output Leads** | Two `18 AWG` matte silicone insulated leads (`2.4 mm Ø`): rich matte crimson-red (`#C92828`, roughness `0.48`) entering `+` (`OpenSCAD x = 69.0 mm`) and matte jet-black (`#181A1F`, roughness `0.48`) entering `-` (`OpenSCAD x = 63.92 mm`) of the green Phoenix `J3` terminal, complete with metallic nickel-plated ferrules visibly clamped straight into `J3`'s two back-facing (`+Y`) entry throats! | Exit cleanly out `+Y` from `J3`, sweep in a natural, physically grounded twin curve resting gently on the ESD mat around the right side of the PSU, and plug cleanly into the 2-pin green/black screw terminal on the Prototype DUT PCB (`X ≈ +95..+145 mm`, `Y ≈ -15..+25 mm`). Zero floating wires! |
| **Prototype DUT PCB (Right)** | Detailed custom engineer's breakout / IoT sensor DUT PCB (`54 × 38 × 1.6 mm`, matte deep slate-blue solder mask `#14324A` with ENIG gold pads, brass M2.5 corner standoffs resting flush on ESD mat, 2-pin power input terminal receiving the red/black leads, central black QFN-48 microcontroller, silver crystal oscillator, 0603 ceramic capacitors/resistors, 1×8 gold pin header row, and **two prominent SMD LEDs with clear domed lenses**: `LED_PWR` emerald green `#10FF88` & `LED_ACT` warm amber `#FFB020`). | **LIVE INTERACTIVE MATERIALS:** Both LEDs have animated Emission Strength (`0.0` when OFF / STANDBY / TRIP → `18.0` emerald & `12.0` amber + subtle matching local point lights `0.008 W` when PSU output is ON!), visibly proving live regulated power delivery and instant OCP cutoff! |

---

## 3. Shot-by-Shot Cinematography, Animation & Audio Blueprint

**Total Length:** `28.0 seconds` (`840 frames @ 30 fps`)  
**All shots rendered native `1920 × 1080 @ 30 fps`** in Blender EEVEE Next with `f/6.3 – f/8.0` razor-sharp depth of field (NO blurry shots!).

### Shot 1 — "The Connection" (`00:00.0 – 00:06.0` | `180 frames`, `f001–f180`)
- **Story:** Establish the real hardware workbench. Plug a USB-C cable from a laptop straight into `J1` — the pocket PSU wakes up cleanly.
- **Framing & Lens:** `50 mm`, `f/6.3`. Low architectural 3/4 establishing view across the warm oak desk & matte dark-slate ESD mat. Left foreground/midground: aluminum laptop corner & braided USB-C cable poised 18 mm from `J1`. Center: matte charcoal PSU (OLED initially off) with crisp gray inlaid lettering & orange `ON/OFF` button. Right: red/black leads cleanly routed from green `J3` terminal to the unpowered navy DUT board.
- **Camera Motion (`BEZIER` smooth S-curve):** Gentle weighted push-in + subtle left-to-right arc tracking the USB-C plug seating and settling neatly on the PSU faceplate & workbench chain.
- **Object & State Choreography:**
  - `f001–f024`: Calm establish; USB-C plug poised `18 mm` outside `J1`, OLED off (`oled_off`), DUT LEDs off.
  - `f024–f058`: **USB-C plug glides straight into `J1`** along `+X` (custom Bezier ease-in + crisp mechanical deceleration into seat at `f058`; braided cable flexes smoothly with plug!).
  - `f064–f104`: OLED switches instantaneously to **`oled_boot`** (`USB-C PD PSU · REV B · 5V 9V 12V 15V 20V`).
  - `f105–f180`: OLED cleanly settles to **`oled_standby`** (`SET 12V OCP 1.5A | OFF · 0.00 V`).
- **Voiceover (`00:01.3 – 00:04.9`):**
  > *"Plug into any USB-C PD port. Instant lab power, right on your desk."*
- **Foley / Audio:** Clean studio room air → crisp tactile metal-on-metal USB-C insertion *click-snick* (`00:01.93`) → delicate soft OLED wake chime (`00:02.13`).
- **Typography (Restraint-First — `00:03.0 – 00:05.6`):** Upper-left clean negative space (NO box, NO pill, NO dot):
  - **`USB-C PD Smart PSU`** (Noto Sans Bold, 38 px)
  - `Pocket lab power.` (Noto Sans Regular, 22 px, 72% opacity)

---

### Shot 2 — "Live Power on the Bench" (`00:06.0 – 00:12.0` | `180 frames`, `f001–f180`)
- **Story:** Press the tactile signal-orange `ON/OFF` button — regulated `12.0 V` flows through the green Phoenix terminal & red/black leads, bringing the prototype DUT PCB to life!
- **Framing & Lens:** `65 mm`, `f/7.1` (everything crisp edge-to-edge!). Editorial high-3/4 macro-medium framing capturing BOTH the PSU top faceplate (OLED + 3 buttons + green `J3`) on the left-center AND the navy prototype DUT PCB on the right, linked visibly by the curving red & black leads.
- **Camera Motion (`BEZIER`):** Smooth horizontal rightward glide + gentle 10° parallax sweep following the flow of power from the `ON/OFF` button & OLED across the red/black wires to the illuminating DUT board.
- **Object & State Choreography:**
  - `f001–f024`: PSU in `oled_standby` (`SET 12V OCP 1.5A | OFF`), DUT LEDs OFF.
  - `f024–f038`: **Orange `ON/OFF` button depresses `-0.9 mm` (`f024→f031`, crisp Bezier down) and rebounds cleanly (`f031→f038`)**.
  - `f036`: **OLED switches live to `oled_on` (`SET 12V OCP 1.5A | ON · 11.98 V · 0.420 A · 5.03 W`)**.
  - `f038`: **DUT PCB `LED_PWR` (emerald green) and `LED_ACT` (warm amber) immediately ignite**, casting subtle real light onto nearby SMD chips and the ESD mat!
  - `f039–f180`: Steady, confident live bench operation as camera glides across the illuminated hardware chain.
- **Voiceover (`00:06.8 – 00:10.7`):**
  > *"Dial in five to twenty volts. Press once, and bring your prototype to life."*
- **Foley / Audio:** Crisp micro-switch mechanical *click* (`00:07.03` = `f031` of shot 2) + subtle clean relay-engage pulse (`00:07.20`) + soft warm minimalist rhythmic pulse entering underneath.
- **Typography (`00:08.0 – 00:11.4`):** Clean upper-right negative space (NO pill!):
  - **`5–20V · Up to 60W`** (Noto Sans Bold, 32 px)

---

### Shot 3 — "Sub-Millisecond Safety" (`00:12.0 – 00:16.5` | `135 frames`, `f001–f135`)
- **Story:** Prove real hardware protection visually: an overcurrent fault triggers instant `0.4 ms` e-fuse cutoff — the OLED flashes `TRIP` and the DUT LEDs drop dead instantly.
- **Framing & Lens:** `75 mm`, `f/6.3`. Tight, crisp commercial close-up locking onto the glowing dual-color OLED (`11.98 V · 0.420 A`), orange `ON/OFF` button, green `J3` wire clamps, and the glowing left edge of the DUT PCB in crisp midground focus.
- **Camera Motion (`BEZIER`):** Slow, tense micro push-in toward the OLED and DUT corner.
- **Object & State Choreography:**
  - `f001–f041`: Live operation (`oled_on`, DUT LEDs glowing emerald & amber).
  - `f042` (`1.40 s` into shot = `00:13.40` master): **Instant hardware e-fuse trip!**
    - OLED snaps immediately to **`oled_trip`** (`!! TRIP OCP 1.5A · 1.62A PEAK · 0.4 ms · OUTPUT CUT OFF`).
    - **DUT emerald & amber LEDs snap OFF in 1 frame (`f042`)**, visually demonstrating instantaneous safe load disconnection!
  - `f043–f135`: Crisp hold while camera finishes slow ease-out glide — viewer effortlessly reads the sharp `0.4 ms` OLED display.
- **Voiceover (`00:12.4 – 00:15.8`):**
  > *"Hit a fault? The hardware e-fuse cuts power in point-four milliseconds."*
- **Foley / Audio:** Brief subtle current-rise tick (`00:13.25`) → ultra-crisp electronic safety cutoff *snap* (`00:13.40`) → clean calm breath.
- **Typography (`00:13.8 – 00:16.1`):** Clean upper-left negative space (NO pill!):
  - **`0.4 ms e-Fuse`** (Noto Sans Bold, 32 px)

---

### Shot 4 — "Choreographed Exploded Architecture" (`00:16.5 – 00:23.5` | `210 frames`, `f001–f210`)
- **Story:** The industrial-design & engineering showstopper. Cut cleanly to an architectural solo studio view on the ESD mat; the enclosure smoothly choreographs apart with staggered overlapping Bezier physics to reveal the real Rev-B.2 KiCad PCB, then snaps effortlessly back together.
- **Framing & Lens:** `55 mm`, `f/8.0` (surgical edge-to-edge sharpness!). Clean centered architectural 3/4 view of the PSU solo on the ESD mat (props/cables cleanly hidden for this pure architectural study — generous upper headroom for the `+46 mm` exploded stack).
- **Camera Motion (`BEZIER`):** Continuous, buttery `34°` orbital arc around the PSU with subtle elevation lift during peak explosion and graceful descent during reassembly — zero start/stop jerkiness!
- **Staggered Overlapping Explode & Reassembly Choreography (CUSTOM BEZIER S-CURVES — ZERO LINEAR!):**
  - `f001–f015`: Assembled PSU poised in crisp daylight (`oled_on` glowing softly).
  - **Explode Phase (`f015–f086`)** — Exponential-style ease-out Bezier handles (weighted launch, smooth pneumatic float into position):
    1. **Lid + AMS Inlay + OLED Assembly**: `f015 → f072`, rises `0 → +46.0 mm` along Z.
    2. **3× Tactile Buttons (4-frame sequential cascade with gentle +1.4 mm overshoot & damped settle!)**:
       - `BTN_VOLT`: `f021 → f068` (`+29.4 mm`) → settles `f078` (`+28.0 mm`).
       - `BTN_OCP`: `f025 → f072` (`+29.4 mm`) → settles `f082` (`+28.0 mm`).
       - `BTN_ONOFF` (orange): `f029 → f076` (`+29.4 mm`) → settles `f086` (`+28.0 mm`).
    3. **Rev-B.2 KiCad PCB**: `f027 → f080`, rises `0 → +11.5 mm` above charcoal base, showcasing emerald mask, ENIG gold pads, `R24`, `Q1/Q2`, `ESP32-C3` shield, and green `J3` terminal.
  - **Poised Float (`f086–f134`)**: Ultra-subtle `+0.8 mm` slow harmonic hover while the camera sweeps past the gleaming PCB traces and floating orange button.
  - **Damped Magnetic Reassembly (`f134–f194`)** — Reverse staggered cascade, fast magnetic draw with crisp damped landing:
    1. **Rev-B.2 PCB**: `f134 → f172` (`+11.5 → 0.0 mm`).
    2. **3× Buttons** (reverse 4-frame cascade): `BTN_ONOFF` `f140→f178`, `BTN_OCP` `f144→f182`, `BTN_VOLT` `f148→f186` (`+28.0 → 0.0 mm`).
    3. **Lid + Inlay + OLED**: `f142 → f192` (`+46.0 → 0.0 mm`), seating flush onto the base at `f192` and holding crisp through `f210`.
- **Voiceover (`00:17.1 – 00:21.7`):**
  > *"Every millimeter engineered for the bench. Built to protect, designed to print."*
- **Foley / Audio:** Smooth pneumatic air-separation whoosh (`00:17.0`) + three delicate ascending micro-ticks synced to button stagger (`00:17.2–00:17.5`) + airy suspension hum + deeply satisfying damped magnetic *thock-click* on reassembly (`00:22.90`).
- **Typography (`00:18.6 – 00:22.2`):** Clean left-side negative space (NO pill!):
  - **`Rev-B.2 · Open Hardware`** (Noto Sans Bold, 30 px)

---

### Shot 5 — "Hero Desk Packshot & Minimalist Sign-Off" (`00:23.5 – 00:28.0` | `135 frames`, `f001–f135`)
- **Story:** Return to the full, live connected workbench in serene architectural harmony — laptop, braided USB-C cable, glowing PSU, red/black leads, and illuminated DUT prototype working together effortlessly.
- **Framing & Lens:** `52 mm`, `f/7.1`. Wide-medium balanced hero packshot placing the full connected workbench setup cleanly in the **lower 60% of the frame**, leaving an expansive, clean, softly-lit architectural studio backdrop in the **upper 35%** for the crisp closing lockup.
- **Camera Motion (`BEZIER`):** Slow, dignified pull-back decelerating smoothly to graceful poise (`f001–f125`), subtle dip to clean dark-charcoal fade over last 12 frames (`f123–f135`).
- **Object State:** Full connected bench LIVE: USB-C seated in `J1`, OLED glowing crisp **`oled_on`** (`11.98 V · 0.420 A`), DUT emerald & amber LEDs glowing steadily.
- **Voiceover (`00:24.0 – 00:26.8`):**
  > *"USB-C PD Smart PSU. Pocket power, done right."*
- **Foley / Audio:** Warm minimalist harmonic chord resolve (clean muted Rhodes/marimba timbre) gently fading to pure silence at `00:28.0`.
- **Typography (`00:24.2 – 00:27.6` — Centered Editorial Lockup in Upper Clean Negative Space, ZERO boxes/pills/borders!):**
  - **`USB-C PD Smart PSU`** (Noto Sans Bold, 52 px)
  - `5–20V  ·  3A  ·  Rev-B.2  ·  Open Hardware` (Noto Sans Regular, 21 px, wide letter-spacing, subtle 78% opacity)

---

## 4. Typography & Anti-AI-Slop Rules (`post-editor`)
1. **ZERO rounded pill boxes, ZERO dark-glass cards, ZERO colored status dots, ZERO drop-shadow soup.**
2. **Typeface:** `/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf` (titles) + `/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf` (subtitles).
3. **Color & Legibility:** Adapt text color to actual rendered negative space brightness (clean `#F4F6F9` with subtle 18% soft dark vignette/gradient behind text region if over dark mat, or crisp `#181C22` charcoal ink if over light oak/bright studio wall — verify directly against rendered 1080p stills before final mastering!).
4. **Motion:** Subtle `0.30 s` smooth opacity fade-in + `6 px` gentle upward float (`ease-out`), clean `0.25 s` fade-out. Never bouncy or gimmicky.
5. **Voiceover Rules:** Local Kokoro-82M ONNX (`/tmp/kokoro_env`, `/tmp/kokoro_models`). Audition warm, modern documentary/commercial voices (`am_adam`, `am_michael`, `bm_george`, `af_heart`) at natural `speed=0.96–1.00`. Zero robotic rush — preserve authentic breathing pauses between every line!

---

## 5. Crew Division & Serialized Blender MCP Protocol

- **Stage A (Parallel):**
  - `prop-builder` (**EXCLUSIVE Blender MCP owner for Stage A**): Generates `2048×1024` OLED textures (`marketing/v2/assets/oled_*.png`), builds `marketing/v2/scene_master.blend` with full workbench, laptop, braided USB-C cable/plug, red/black J3 leads with ferrules, prototype DUT PCB with controllable LEDs, final Rev-B.2 PCB, and Bambu case STLs, and renders **5 Full HD `1920×1080` look-dev stills** (`marketing/v2/lookdev/shot1_still.png` … `shot5_still.png`) for `@film-director` approval!
  - `post-editor` (Runs in parallel — NO Blender access): Generates Kokoro-82M narration + tactile Foley + warm minimalist score (`marketing/v2/audio/master_mix_v2.wav`), and prepares `marketing/v2/assemble_1080p.py` ready to composite 1080p renders + restraint-first typography.
- **Look-Dev Gate:** `@film-director` visually inspects ALL 5 `1920×1080` stills. Reject and iterate if any cable floats, any frame looks blurry, any dark-void vibe lingers, or framing/lighting falls short of Teenage Engineering / Apple quality.
- **Stage B (Serialized Blender MCP):**
  - Retire `prop-builder`, then spawn `cine-animator` (**EXCLUSIVE Blender MCP owner for Stage B**): Animates all 5 shots with custom Bezier S-curves & staggered overlapping action, benchmarks 1 Full HD frame first, renders all 5 shots (`840 frames @ 1920×1080`) to `/tmp/blender_v2_frames/` → crisp `1920×1080 @ 30 fps` H.264 CRF 14 clips (`marketing/v2/renders/shot1.mp4` … `shot5.mp4`), and exports mid-motion QA frames.
- **Stage C (Final Master & Ruthless QA):**
  - `post-editor` masters `marketing/usbc_pd_smart_psu_film_1080p.mp4` (`1920×1080 @ 30 fps`, CRF 15, AAC 192k, `-16 LUFS`).
  - `@film-director` inspects 6+ extracted 1080p frames + `ffprobe` specs, fixes any flaws, saves QA contact sheet + hero stills to artifact dir, retires all helpers, and reports final sign-off to `@coordinator`.
