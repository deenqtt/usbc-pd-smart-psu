# Paket Manufaktur — JLCPCB (Rev-B.1)

| Berkas | Untuk |
|---|---|
| [`usbc_pd_smart_psu_rev-b1_gerber.zip`](usbc_pd_smart_psu_rev-b1_gerber.zip) | **Upload ini** di jlcpcb.com → *Order Now* (cetak PCB) |
| `gerber/` | Isi zip (Gerber + drill Excellon + drill map), untuk dicek |
| [`jlc_bom.csv`](jlc_bom.csv) | BOM format JLC (`Comment, Designator, Footprint, LCSC Part #`) — 36 baris / 61 part SMD |
| [`jlc_cpl.csv`](jlc_cpl.csv) | Posisi pick-and-place (`Designator, Mid X, Mid Y, Layer, Rotation`) — 61 part, sisi Top, **rotasi & centroid sudah dikoreksi** |
| [`make_jlc_cpl.py`](make_jlc_cpl.py) | Generator CPL dari `kicad-cli pcb export pos` + tabel koreksi rotasi |
| [`hand_solder_tht.csv`](hand_solder_tht.csv) | Part THT yang disolder sendiri: `J2`, `J3`, `J4` |

Dibuat dengan `kicad-cli 9.0.9` dari `hardware/usbc_pd_smart_psu.kicad_pcb`. Gerber diekspor dengan ekstensi Protel, tanpa X2, tanpa netlist, dan silkscreen dipotong mask. Drill diekspor sebagai Excellon mm dengan PTH/NPTH terpisah.

**Gerbang sebelum ekspor:** ERC 0 · DRC 0 error / 0 unconnected / 0 parity. Aturan DRC sudah diperketat ke batas JLC 2 layer: drill min **0.3 mm**, via min **0.5 mm**, jarak lubang ke lubang **0.5 mm**. Drill yang dipakai: 0.3 / 0.6 / 1.0 / 1.3 mm (PTH), 0.65 / 3.2 mm (NPTH), plus 4 slot shield USB-C.

---

## 1. Setelan order PCB

| Opsi | Pilih | Alasan |
|---|---|---|
| Base Material | FR-4 | |
| Layers | **2** | |
| Dimension | 85 × 54 mm (terbaca otomatis) | |
| PCB Thickness | **1.6 mm** | Sesuai stackup & case |
| Outer Copper Weight | **1 oz** (atau 2 oz bila ingin lebih dingin) | Semua perhitungan ampasitas memakai 1 oz |
| Surface Finish | **ENIG** (disarankan) / HASL lead-free | Pitch 0.5 mm (`U2`, `U3`) lebih rata dengan ENIG |
| Via Covering | Tented | |
| Min via hole | 0.3 mm (standar, tanpa biaya ekstra) | |
| Mark on PCB / Order number | Bebas | Tidak ada placeholder `JLCJLCJLC` di silk |

## 2. PCB Assembly (opsional, sisi Top)

1. Centang **PCB Assembly** → *Assemble top side*. Tooling holes: *Added by JLCPCB*. Fiducial sudah ada (`FID1–FID3`).
2. Upload `jlc_bom.csv` dan `jlc_cpl.csv`.
3. **Cocokkan part** di layar *BOM matching*. Kolom LCSC hanya terisi untuk part yang sudah tercatat di `docs/02`. Sisanya cari dengan spesifikasi di tabel bawah, dan **utamakan part Basic** (tanpa biaya setup).
4. **Wajib cek preview** di layar *Component Placement*. `jlc_cpl.csv` sudah dikoreksi oleh [`make_jlc_cpl.py`](make_jlc_cpl.py):
   - **Rotasi** (dari database JLCKicadTools): SOT-223 +180°, SOT-23 −90°, SSOP/MSOP +270°, USB-C HRO +180°, ESP32-C3-WROOM-02 +270°.
   - **Titik tengah `U4`**: anchor KiCad ada di tengah pad, padahal JLC memakai tengah badan modul. Mid X digeser **+3.1 mm** (66.5 → 69.6).

   Bila ada part yang masih salah di preview, putar part itu di layar JLC (tombol *rotate*), atau ubah tabel `ROTATIONS` di script lalu jalankan ulang.

#### Cara cek di preview (tampak atas, USB-C di kiri, terminal di kanan atas)

| Part | Harus terlihat seperti ini |
|---|---|
| `J1` USB-C | Mulut konektor menghadap **tepi kiri** board |
| `U4` ESP32 | Badan modul pas di kotak silk, **antena (ujung tanpa pin) ke kanan**, menutupi area kosong di tepi kanan |
| `U1` CH224K, `U2` TPS54260, `U3` INA226 | Titik pin 1 di **kiri-atas**, sesuai titik/segitiga pada silk |
| `Q1` | Tab besar (drain) di **kanan**, 3 kaki kecil di **kiri** |
| `Q2` | Tab besar di **kiri**, 3 kaki kecil di **kanan** (diputar 180° terhadap Q1) |
| `Q3` SOT-23 | 2 kaki di **kiri**, 1 kaki di **kanan** |
| `D1` TVS, `D2`, `D3` | Garis katoda di **bawah** |
| `D5`, `D6` | Garis katoda di **atas** (D5 menghadap `U2`) |
| `D4` BAT54J | Garis katoda di **kiri** |
| Pasif & tombol | Tidak berpolaritas; cukup pastikan pas di pad |

> Aturan polaritas di board ini: **katoda dioda selalu di pad 1**, yang ditandai garis pada silk KiCad. Kalau garis di preview JLC berlawanan dengan garis di silk, putar part itu 180°.

### Kode LCSC yang sudah ada (dari `docs/02`, **verifikasi stok & part number**)

| Ref | Part | LCSC |
|---|---|---|
| `J1` | HRO TYPE-C-31-M-12 | `C165948` |
| `U1` | CH224K | `C970725` |
| `U2` | TPS54260DGQ (cek akhiran `R`/`T` = reel) | `C51800` |
| `U3` | INA226AIDGSR | `C49851` |
| `U4` | ESP32-C3-WROOM-02-N4 | `C2934560` |
| `Q1`, `Q2` | DMP6023LE-13 | `C154901` |
| `Q3` | MMBT3904 | `C20526` |
| `D2` | SS34 | `C8678` |

### Part yang perlu dicari di JLC (spesifikasi minimum)

| Ref | Cari |
|---|---|
| `C2`, `C3` | 10 µF **50 V** X5R/X7R **1206** |
| `C4`, `C14` | 100 nF **50 V** X7R 0603 |
| `C13` | 1 µF **50 V** X7R 0805 |
| `C9`, `C10` | 22 µF ≥ 16 V X5R 0805 |
| `C1`, `C17` / `C5`, `C11`, `C12`, `C16` / `C15` | 1 µF 0603 / 100 nF 0603 / 10 µF 0805 (≥ 10 V) |
| `C6`, `C7`, `C8` | 4.7 nF / 3.3 nF / 100 pF 0603 C0G atau X7R |
| `D1` | **SMBJ22A** (unidirectional, SMB) |
| `D3`, `D6` | Zener BZT52C10 / BZT52C3V6, SOD-123F |
| `D4` | BAT54J, SOD-323F |
| `D5` | **SS36** (60 V 3 A Schottky), SMA |
| `L1` | 10 µH shielded **5 × 5 mm** (footprint MAPI-5030), I<sub>sat</sub> ≥ 1.5 A |
| `R24` | **20 mΩ 1 % 2512 ≥ 1 W** |
| `R1`, `R2` | 510 Ω 1206 (≥ 0.25 W) |
| `R7`, `R8`, `R5` | 68 k / 22 k / 240 k **1 %** 0603 |
| `R10` | **22 kΩ** 0603 (bukan 10 k) |
| Resistor lain | 10 k / 4.7 k / 5.1 k / 15 k / 2.2 k (0805) — Basic |
| `SW1`–`SW3` | Tactile 6 × 6 mm SMD, tinggi **4.3 mm** (footprint PTS645) |

## 3. Beli terpisah / solder sendiri

| Item | Jumlah | Catatan |
|---|---|---|
| `J2` Pin socket female 1×4 2.54 mm | 1 | OLED |
| `J3` Terminal block 2P 5.08 mm (≥ 5 A) | 1 | Output |
| `J4` Pin header male 1×4 2.54 mm | 1 | Opsional (debug USB). Pin 1 = **NC** |
| OLED 0.96" SSD1306 I2C 4-pin | 1 | **Cek urutan pin `GND, VCC, SCL, SDA`** |
| Baut M3 × 16 socket head | 4 | Case |
| Baut M2 × 5 self-tap | 4 | OLED ke tutup |
| Kabel ±7 cm | 4 | OLED → `J2` |

## 4. Checklist sebelum bayar

- [ ] Buka *Gerber Viewer* JLC: outline 85 × 54 mm, 4 lubang M3 di sudut, slot USB-C terbaca.
- [ ] Teks silk terbaca dan tidak terpotong; judul `USB-C PD Smart PSU Rev-B.1`.
- [ ] (PCBA) Semua part ter-match, rotasi dan polaritas dioda benar di preview.
- [ ] Biaya part Extended: `U1`–`U4`, `Q1`/`Q2`, `R24` (sekitar 6–7 jenis).
