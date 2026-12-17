# Mekanikal — Case 3D-Print Bambu Lab & Tampilan OLED

| Berkas | Isi |
|---|---|
| [`case/psu_case.scad`](case/psu_case.scad) | Case parametris OpenSCAD (Rev-B.1 / B.2 kompatibel, optimasi Bambu Lab tanpa support) |
| [`case/psu_case_bambu_plate.3mf`](case/psu_case_bambu_plate.3mf) | **1-klik plate Bambu Studio** (base + lid face-down + 3 plunger terpisah, muat A1 Mini 180×180 & A1/P1S/X1C 256×256) |
| [`case/psu_case_base.stl`](case/psu_case_base.stl) | Base siap cetak (lantai di bed `Z=0`, counterbore M3 sequential-bridge tanpa support) |
| [`case/psu_case_lid.stl`](case/psu_case_lid.stl) | Lid siap cetak **face-down** (`Z=0`, rotasi rigid-body 180° sumbu X — **BUKAN mirror**) |
| [`case/psu_case_lid_upright.stl`](case/psu_case_lid_upright.stl) | Lid posisi terpasang (`Z=8.6..26.6 mm`), langsung sejajar `base` & PCB untuk Blender/CAD |
| [`case/psu_case_lid_inlay.stl`](case/psu_case_lid_inlay.stl) | Opsional Bambu Lab AMS: inlay teks 2-warna (`0.40 mm` = 2 layer face-down, koordinat identik `psu_case_lid.stl`) |
| [`case/psu_case_button.stl`](case/psu_case_button.stl) | 1 plunger tombol (`Ø7.4 × 15.1 mm`, flange di bed `Z=0`, chamfer atas 45°) |
| [`case/psu_case_buttonx3.stl`](case/psu_case_buttonx3.stl) | 3 plunger tombol sekaligus (`30.4 × 7.4 × 15.1 mm`, flange di bed `Z=0`) |
| [`case/psu_case_assembly.stl`](case/psu_case_assembly.stl) | Assembly case tertutup (base + lid + 3 tombol, tanpa mock PCB) untuk preview/Blender |
| [`case/img/case_assembly_iso.png`](case/img/case_assembly_iso.png), [`case_exploded.png`](case/img/case_exploded.png) | Render 3D assembly & exploded view OpenSCAD |
| [`case/img/case_lid_top.png`](case/img/case_lid_top.png), [`case_lid_print_facedown.png`](case/img/case_lid_print_facedown.png) | Render lid tampak atas (verifikasi teks & bukaan) dan sisi bawah siap cetak |
| [`case/img/case_base_iso.png`](case/img/case_base_iso.png), [`case_base_bottom.png`](case/img/case_base_bottom.png) | Render base tampak dalam & tampak bawah (counterbore M3 sequential-bridge) |
| [`case/img/pcb_top.png`](case/img/pcb_top.png), [`pcb_iso.png`](case/img/pcb_iso.png), [`lid_overlay.png`](case/img/lid_overlay.png) | Render 3D board KiCad & overlay kesesuaian bukaan tutup |
| [`oled-ui/oled_mockups.png`](oled-ui/oled_mockups.png) | Mockup 5 layar OLED (piksel 128×64 asli) |
| [`oled-ui/make_mockups.py`](oled-ui/make_mockups.py) | Generator mockup (`python3 make_mockups.py`) |

---

## 1. Wujud Akhir & Render CAD

![Assembly tertutup](case/img/case_assembly_iso.png)
![Exploded view](case/img/case_exploded.png)
![Tampak atas tutup](case/img/case_lid_top.png)

```text
          ┌─────────── terminal VOUT (− / +), obeng dari atas ──┐
   ┌──────┴─────────────────────────────────────────────────────┴──┐
   │  USB-C PD SMART PSU       ║║║║║║║║║║║║ (vent Q1/Q2/R24) [- +] │
   │                                                               │
 ▷ │ USB-C  ┌────────────────┐                                     │
USB│        │  11.97 V       │  ║║║║ (vent buck L1/D5)             │
 -C│  DBG   │  0.853 A 10.2W │                      (area antena   │
   │  ┌─┐   └────────────────┘                       ESP32-C3:     │
   │  │ │              VOLT   OCP   ON/OFF           tanpa logam)  │
   │  └─┘              ( o ) ( o )  ( o )                          │
   └───────────────────────────────────────────────────────────────┘
          90.6 × 59.6 × 26.6 mm (28.1 mm dgn tombol) · PLA/PETG
```

| Bagian | Detail & Toleransi |
|---|---|
| Ukuran luar | **90.60 × 59.60 × 26.60 mm** (`28.10 mm` termasuk tonjolan tombol `1.5 mm`) |
| Susunan Z | Lantai `2.0 mm` → standoff `5.0 mm` (`Z_PCB = 7.0..8.6 mm`, bebas pin THT max `3.5 mm`) → ruang komponen `16.0 mm` → tutup `2.0 mm` |
| Chamfer bed-facing | **0.6 mm 45°** di seluruh tepi bawah `base` dan tepi atas `lid` (anti elephant's foot + tepi simetris rapi) |
| Pengikat utama | **4× M3 × 16 mm** (Socket Head Cap DIN 912) dari bawah → counterbore Ø6.2 × 3.2 mm (**2-stage sequential bridge 0.20 + 0.20 mm tanpa support!**) → lubang PCB Ø3.2 mm → self-tap ke tiang tutup (pilot Ø2.75 mm, dalam `14.0 mm`, sisa atap solid `4.0 mm`) |
| USB-C (`J1`) | Bukaan stadium **13.0 × 7.5 mm** berpusat pada `Y=27.0 mm`, `Z_center = Z_PCB_top + 1.6 mm` dengan chamfer luar `0.5 mm` — muat overmold kabel 100W/240W hingga `12.4 × 7.0 mm` |
| Terminal `J3` | Bukaan U (`X=60.3..72.6 mm`, `Y≤12.0 mm`, bevel atas `0.4 mm`): kabel masuk dari belakang, obeng lurus dari atas, label **`−`** (`GND`, `X=63.92`) & **`+`** (`+VOUT`, `X=69.00`) |
| Tombol (`SW1–SW3`) | 3 plunger cetak (`Ø5.0 mm` dalam lubang `Ø5.6 mm` → clearance radial `0.30 mm`, flange `Ø7.4 × 1.6 mm`, anti-rattle float `0.40 mm`, chamfer atas 45° `0.6 mm`) di atas aktuator PTS645 (`4.3 mm`) |
| Debug `J4` | Bukaan `4.6 × 11.7 mm` (`X=2.7..7.3, Y=34.7..46.4 mm`, bevel `0.4 mm`), kabel Dupont 1×4 bisa dicolok tanpa membuka case |
| Ventilasi | Slot stadium `1.6 mm` (pitch `3.0 mm`, rib `1.4 mm`) di tutup & lantai tepat di atas/bawah `R24`/`Q1`/`Q2` dan buck `L1`/`D5` untuk konveksi cerobong alami |
| Area Antena RF | Bebas logam dan bebas halangan di kanan (`X=59..85 mm`). **Jangan gunakan case logam atau filamen berisi serbuk logam/karbon konduktif** |

---

## 2. Layar OLED 0.96" SSD1306

Modul yang dipakai: **OLED 0.96" SSD1306, 128×64, I2C, 4 pin** (varian dual-color kuning/biru, putih, atau biru penuh).

- **Dipasang di tutup** pada 4 tiang OLED (`Ø3.6 mm`, pilot **Ø1.75 mm**, dalam **3.0 mm** → sisa atap solid `0.9 mm` agar baut tidak pernah menonjol ke muka depan!).
- **Bezel 45° sejati**: bukaan dalam `23.6 × 12.6 mm` (area aktif `21.74 × 10.86 mm`) dengan bevel 45° `0.8 mm` → bukaan luar `25.2 × 14.2 mm`, tertutup rapat oleh kaca OLED (`26.7 × 19.26 mm`) tanpa celah cahaya dan tanpa overhang curam saat cetak face-down!
- **Baut OLED**: gunakan **4× M2 × 4 mm** self-tapping (rekomendasi), atau **M2 × 5 mm + ring nilon 1 mm**, atau lem panas (hot glue).
- **Sambungan kabel**: **4 kabel fleksibel ±7 cm** (silikon 26–28 AWG) dari pin modul OLED ke `J2` di PCB (`G`, `3V`, `CL`, `DA`).
  - Ruang bebas vertikal di bawah PCB OLED = **12.7 mm** di atas komponen SMD rendah (`C2/C3`, `U1`, `U2`, `U3` tinggi ≤ 2.4 mm; `J2` berada `1.83 mm` di selatan tepi PCB OLED dengan ruang penuh `16.0 mm`).
  - Solder kabel langsung ke pin modul (atau pakai pin header siku pendek); housing Dupont female lurus ±14 mm terlalu tinggi di sisi modul OLED.
- ⚠️ **Cek urutan pin modul sebelum dicolok.** `J2` memakai urutan `GND, 3V3, SCL, SDA`. Sebagian modul memakai `VCC, GND, SCL, SDA`; jika terbalik, modul rusak.
- Header modul menghadap ke **atas** (ke arah terminal `J3`), sehingga teks tampil tegak tanpa rotasi di firmware.

### Ukur modul sebelum cetak (opsional)

| Parameter di `psu_case.scad` | Default | Arti |
|---|---|---|
| `oled_pcb` | `[27.3, 27.8]` | Ukuran PCB modul OLED |
| `oled_hole` | `[23.4, 23.8]` | Jarak antar pusat lubang M2 |
| `oled_glass_h` | `1.7` | Tebal kaca + double-tape di atas PCB modul |
| `oled_win` / `oled_bevel` | `[23.6, 12.6]` / `0.8` | Bukaan dalam jendela & lebar bevel 45° |
| `oled_win_dy` | `-1.2` | Offset pusat area aktif dari pusat modul (− = ke arah header) |

### Mockup layar

![OLED mockups](oled-ui/oled_mockups.png)

1. **Boot**: kemampuan PDO charger. Level yang tidak tersedia dicoret.
2. **Standby**: setpoint, tegangan terukur, output OFF.
3. **ON**: V besar, A dan W, plus bar arus terhadap batas OCP.
4. **TRIP**: arus puncak yang memicu trip, output diputus, tombol ON/OFF menjadi RESET.
5. **Pilih tegangan**: tombol `VOLT` berpindah antar level (hanya saat OFF).

---

## 3. Panduan Cetak Bambu Lab (Bambu Studio — ZERO Supports)

Cara tercepat: buka langsung [`case/psu_case_bambu_plate.3mf`](case/psu_case_bambu_plate.3mf) di **Bambu Studio** — seluruh 5 komponen (`base`, `lid` face-down, 3 plunger terpisah) sudah tersusun rapi di area `110 × 129 mm` (muat di **Bambu Lab A1 Mini 180×180**, **A1 / P1S / X1C 256×256**, dan **H2D**).

| Parameter Bambu Studio | Nilai Rekomendasi | Catatan |
|---|---|---|
| Printer | Bambu Lab **A1 Mini / A1 / P1S / X1C** | Textured PEI atau Smooth PEI Plate |
| Nozzle | **0.4 mm** | — |
| Layer height | **0.20 mm Standard** | Wajib `0.20 mm` agar sequential-bridge M3 (`0.20 + 0.20 mm`) & grafir teks (`0.40 mm` = 2 layer) pas 1:1! |
| Filamen | **PETG** (disarankan, tahan panas `Q1/Q2` lebih baik) atau **PLA / PLA+** | Hindari filamen CF/metalik konduktif di area antena ESP32-C3 |
| Wall generator | **Arachne** | Membuat grafir teks Bold `0.40 mm` (stroke ≥ 0.46 mm) sangat tajam |
| Wall loops | **3** (untuk `lip_t = 1.2 mm` solid) | Top/Bottom shell layers: **4–5** (`0.8–1.0 mm`) |
| Sparse infill | **20% Gyroid** | Kuat isotropis & cepat |
| **Supports** | **OFF (Disabled)** | **100% support-free!** Counterbore M3 memakai sequential bridge, OLED bezel 45°, seluruh tepi bed ber-chamfer 45° |
| Brim | **OFF** untuk `base`/`lid`; opsional **Outer Brim 3 mm** untuk `button` jika bed kurang lengket | Flange tombol Ø7.4 mm sudah cukup stabil di PEI bersih |
| Estimasi filamen & waktu | ~24–28 g total (~37.9 cm³ volume solid) · ~1 jam 10–25 menit | Pada A1/P1S/X1C kecepatan standar |

### Orientasi Cetak Tiap Bagian
- **`psu_case_base.stl`**: lantai di bed (`Z = 0`), siap cetak langsung.
- **`psu_case_lid.stl`**: sudah diputar **face-down** (`Z = 0`, rotasi rigid-body 180° X — **bukan mirror!**). Permukaan depan yang bergrafir menempel langsung di PEI plate sehingga hasilnya halus/bertekstur seragam.
- **`psu_case_buttonx3.stl`** (atau 3× `psu_case_button.stl`): flange Ø7.4 mm di bed (`Z = 0`). Pada file `.3mf`, tombol `ON/OFF` sudah berupa objek terpisah sehingga pengguna AMS bisa langsung memberi warna aksen oranye/merah!

### Opsional: Teks 2-Warna dengan Bambu Lab AMS
1. Di Bambu Studio, pilih `psu_case_lid.stl` dan `psu_case_lid_inlay.stl` bersamaan → klik **Yes** saat ditanya *"Load these files as a single object with multiple parts?"*.
2. Tetapkan filamen warna bodi (mis. Matte Charcoal) untuk `psu_case_lid` dan warna kontras (mis. Signal White / Light Gray) untuk `psu_case_lid_inlay`.
3. Karena tebal inlay tepat **0.40 mm (2 layer)** di dasar bed (`Z = 0..0.40`), AMS hanya melakukan pergantian warna pada **layer 1–2 saja** (sangat cepat & minim purge)!

### Daftar Fastener Hardware
- **4× Baut M3 × 16 mm** Socket Head Cap (DIN 912) — mengunci `base`, PCB, dan `lid` sekaligus.
- **4× Baut M2 × 4 mm** Self-Tapping (atau `M2 × 5 mm` + ring 1 mm, atau hot glue) — mengunci modul OLED 0.96" ke tutup.

---

## 4. Render Ulang dari OpenSCAD & Status Verifikasi

```bash
openscad -D 'part="base"'        -o mechanical/case/psu_case_base.stl        mechanical/case/psu_case.scad
openscad -D 'part="lid"'         -o mechanical/case/psu_case_lid.stl         mechanical/case/psu_case.scad
openscad -D 'part="lid_upright"' -o mechanical/case/psu_case_lid_upright.stl mechanical/case/psu_case.scad
openscad -D 'part="lid_inlay"'   -o mechanical/case/psu_case_lid_inlay.stl   mechanical/case/psu_case.scad
openscad -D 'part="button"'      -o mechanical/case/psu_case_button.stl      mechanical/case/psu_case.scad
openscad -D 'part="button_x3"'   -o mechanical/case/psu_case_buttonx3.stl    mechanical/case/psu_case.scad
openscad -D 'part="assembly"'    -o mechanical/case/psu_case_assembly.stl    mechanical/case/psu_case.scad
```

### Hasil Verifikasi Geometris & Manifold (100% PASS)

Seluruh berkas telah dirender ulang dengan OpenSCAD CLI dan diverifikasi otomatis terhadap `hardware/usbc_pd_smart_psu.kicad_pcb` (terkonfirmasi sinkron dengan Rev-B.1 / Rev-B.2):

| Berkas STL | Segitiga | Volume (mm³) | Dimensi (mm) | Z_min (mm) | Watertight / Manifold / Normal |
|---|---:|---:|---|---:|---|
| `psu_case_base.stl` | 9,748 | 24,594.1 | `90.60 × 59.60 × 24.60` | `0.00` | ✅ PASS (`0` degen / boundary / non-manifold / inverted) |
| `psu_case_lid.stl` | 30,376 | 12,317.5 | `90.60 × 59.60 × 18.00` | `0.00` | ✅ PASS (`rotX 180°` Hausdorff error `0.0001 mm` vs `lid_upright`) |
| `psu_case_lid_upright.stl` | 30,376 | 12,317.5 | `90.60 × 59.60 × 18.00` | `8.60` | ✅ PASS (sejajar langsung dgn `base` & PCB) |
| `psu_case_lid_inlay.stl` | 17,280 | 45.8 | `70.67 × 42.92 × 0.40` | `0.00` | ✅ PASS (AMS 2-layer flush inlay) |
| `psu_case_button.stl` | 1,276 | 329.0 | `7.40 × 7.40 × 15.10` | `0.00` | ✅ PASS |
| `psu_case_buttonx3.stl` | 3,828 | 986.9 | `30.40 × 7.40 × 15.10` | `0.00` | ✅ PASS |
| `psu_case_assembly.stl` | 43,676 | 37,898.6 | `90.60 × 59.60 × 28.10` | `0.00` | ✅ PASS |
| `psu_case_bambu_plate.3mf` | 5 objek | — | Plate `110.0 × 129.2 mm` | `0.00` | ✅ PASS (Valid 3MF Core XML + ZIP) |

![Lid sisi cetak face-down](case/img/case_lid_print_facedown.png)
![Base tampak bawah counterbore](case/img/case_base_bottom.png)
