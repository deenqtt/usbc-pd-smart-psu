# Paket Manufaktur & 1-Click Checkout — JLCPCB (Rev-B.2)

Paket ini **100% siap upload & checkout di JLCPCB PCBA** (seluruh **34 baris BOM / 64 part SMD** terisi kode LCSC aktif dan terverifikasi stok live, serta **100% paritas 1-ke-1** antara skematik, PCB, BOM, CPL, dan daftar THT).

| Berkas | Fungsi | Status |
|---|---|---|
| [`usbc_pd_smart_psu_rev-b2_gerber.zip`](usbc_pd_smart_psu_rev-b2_gerber.zip) | **Upload ini** di jlcpcb.com → *Order Now* (Gerber Protel + Drill Excellon PTH/NPTH terpisah) | ✅ Rev-B.2 Final |
| [`gerber/`](gerber/) | Isi zip Gerber & drill map untuk inspeksi lokal | ✅ Rev-B.2 Final |
| [`jlc_bom.csv`](jlc_bom.csv) | BOM format JLCPCB — **34 baris unik / 64 part SMD**, **100% kode LCSC aktif & berstok** (`0` baris kosong) | ✅ Verified Live |
| [`jlc_cpl.csv`](jlc_cpl.csv) | Posisi Pick-and-Place (Top side) — **64 part SMD**, rotasi & centroid `U4` terkoreksi | ✅ 100% Parity |
| [`make_jlc_cpl.py`](make_jlc_cpl.py) | Generator CPL dari `hardware/exports/pos.csv` + validasi paritas otomatis BOM/CPL/THT | ✅ Hardened |
| [`hand_solder_tht.csv`](hand_solder_tht.csv) | 3 part THT disolder manual (`J2`, `J3`, `J4`) + referensi kode LCSC | ✅ Synced |
| [`checkout_checklist.md`](checkout_checklist.md) | Checklist langkah-demi-langkah sebelum bayar & inspeksi 3D preview | ✅ Ready |

> **Gerbang Verifikasi Rev-B.2 (100% PASS):**
> - `kicad-cli sch erc` → **0 error, 0 warning**
> - `kicad-cli pcb drc --schematic-parity` → **0 error, 0 unconnected, 0 parity error**
> - Paritas BOM/CPL/THT/PCB → **64 SMD (`jlc_bom.csv` = `jlc_cpl.csv`) + 3 THT (`hand_solder_tht.csv`) = 67 part terpasang (`pos.csv`)**, plus `R25, R26` berstatus **DNP** (pad tetap ada di PCB, sengaja dikecualikan dari BOM & CPL karena `CH224A` memiliki internal `5.1 kΩ Rd`).
> - Aturan DFM JLCPCB 2-layer: drill min `0.3 mm`, via min `0.5 mm`, jarak antar lubang ≥ `0.5 mm`.

---

## 1. Setelan Order PCB (JLCPCB *Order Now*)

Upload [`usbc_pd_smart_psu_rev-b2_gerber.zip`](usbc_pd_smart_psu_rev-b2_gerber.zip), lalu atur parameter berikut:

| Opsi | Pilih | Catatan / Alasan |
|---|---|---|
| Base Material | **FR-4** | Standar |
| Layers | **2** | 2-layer dengan bidang GND bawah utuh (Rev-B.2) |
| Dimensions | **85 × 54 mm** | Terbaca otomatis dari `Edge_Cuts.gm1` |
| PCB Qty | **5** (minimum) | Bisa pilih assembly **2 pcs** atau **5 pcs** |
| PCB Thickness | **1.6 mm** | Wajib 1.6 mm agar pas dengan case 3D-print (`Z_PCB = 7.0..8.6 mm`) |
| PCB Color | **Green** *(atau Matte Black)* | Green tercepat & gratis untuk Economic PCBA |
| Surface Finish | **ENIG-RoHS** *(disarankan)* atau **LeadFree HASL** | ENIG sangat disarankan untuk kerataan pad pitch `0.5 mm` (`U2`, `U3`) dan tampilan estetik; HASL Lead-Free tetap aman & lebih hemat ~$15 |
| Outer Copper Weight | **1 oz** (opsional 2 oz) | Jalur `VBUS_PD` 1.6 mm di `F.Cu` (0 via) sudah lolos arus 3 A pada 1 oz |
| Via Covering | **Tented** | Standar |
| Min Via Hole Size | **0.3 mm** | Standar tanpa biaya tambahan |
| Remove Order Number | Opsional (*Specify a location* / *Yes* jika ingin bersih) | Tidak ada placeholder `JLCJLCJLC` di silkscreen |

---

## 2. Setelan PCB Assembly (PCBA — Top Side Only)

Aktifkan toggle **PCB Assembly**:

| Opsi | Pilih | Catatan |
|---|---|---|
| PCBA Type | **Economic** | Berlaku untuk 1-sisi (Top), FR-4 1.6 mm, 2-layer, warna standar (Green/Black/White/Red/Blue) |
| Assembly Side | **Assemble top side** | Seluruh 64 part SMD ada di sisi Top (`F.Cu`) |
| PCBA Qty | **2** atau **5** | — |
| Tooling Holes | **Added by JLCPCB** | Board sudah punya fiducial `FID1–FID3` |
| Confirm Parts Placement | **Yes (GRATIS — sangat disarankan)** | JLCPCB menampilkan preview 3D/2D sebelum produksi |

Upload berkas:
1. **BOM File**: [`jlc_bom.csv`](jlc_bom.csv)
2. **CPL File**: [`jlc_cpl.csv`](jlc_cpl.csv)

Seluruh **34 baris** akan otomatis ter-match 100% ke kode LCSC di bawah.

---

## 3. Daftar Lengkap BOM SMD & Verifikasi Stok JLCPCB (34 Baris / 64 Part)

Optimasi biaya JLCPCB:
- **Basic Parts (`$0` feeder fee)**: **18 baris** (45 part = **70.3%** dari total placement)
- **Preferred Extended Parts (`$0` feeder fee)**: **5 baris** (`R5`, `D3`, `D4`, `D5`, `D6` — **hemat `$15.00`** biaya feeder!)
- **Standard Extended Parts (`$3.00`/baris)**: **11 baris** (`D1`, `F1`, `J1`, `L1`, `Q1/Q2`, `R24`, `SW1–3`, `U1`, `U2`, `U3`, `U4` = **`$33.00`** total feeder fee)
- **Stok terendah di seluruh BOM**: **2,575 pcs** (terverifikasi live via API JLCPCB)

| Designator | Qty | Nilai / Fungsi | Paket | LCSC # | Tier JLC | MPN / Merek | Stok Live | Harga/pcs (5×) | Catatan Engineering & Alternatif |
|---|---:|---|---|---|---|---|---:|---:|---|
| `C1, C17` | 2 | `1 µF 50 V X5R` | 0603 | **`C15849`** | **Basic** | Samsung `CL10A105KB8NNNC` | 13.29M | `$0.0087` | `C1` di `CH224A VHV` (max 28 V → rating 50 V aman) |
| `C2, C3` | 2 | `10 µF 50 V X5R` | 1206 | **`C13585`** | **Basic** | Samsung `CL31A106KBHNNNE` | 3.56M | `$0.0633` | Buck input 20 V; derating DC-bias ~35–45% → ~7–9 µF efektif (≥ 4.7 µF min). Alt X7R Ext: `C5449000` |
| `C4, C5, C11, C12, C14, C16, C18` | 7 | `100 nF 50 V X7R` | 0603 | **`C14663`** | **Basic** | Yageo `CC0603KRX7R9BB104` | 34.32M | `$0.0043` | Konsolidasi seluruh 100 nF (VBUS 20 V, BOOT, 3V3, ADC `C18`) ke X7R 50 V |
| `C6, C7` | 2 | `4.7 nF 50 V X7R` | 0603 | **`C53987`** | **Basic** | FH `0603B472K500NT` | 992k | `$0.0040` | Soft-start `C6` + Kompensasi `C7` (Rev-B.2: PM 60°–69°) |
| `C8` | 1 | `100 pF 50 V C0G` | 0603 | **`C14858`** | **Basic** | Samsung `CL10C101JB8NNNC` | 5.45M | `$0.0054` | High-freq pole kompensasi `TPS54260` (C0G stabil) |
| `C9, C10` | 2 | `22 µF 25 V X5R` | 0805 | **`C45783`** | **Basic** | Samsung `CL21A226MAQNNNE` | 3.72M | `$0.0737` | Upgrade 16 V → **25 V** (derating minimal di 3.3 V) |
| `C13` | 1 | `1 µF 50 V X7R` | 0805 | **`C28323`** | **Basic** | Samsung `CL21B105KBFNNNE` | 4.20M | `$0.0231` | Output `VOUT` lokal (20 V nominal, X7R 50 V) |
| `C15` | 1 | `10 µF 25 V X5R` | 0805 | **`C15850`** | **Basic** | Samsung `CL21A106KAYNNNE` | 5.22M | `$0.0220` | Bulk decoupling `3V3_LOGIC` dekat `ESP32-C3` |
| `D1` | 1 | `SMBJ22A` 600 W TVS | SMB | **`C151920`** | Extended | BORN `SMBJ22A` | 3,541 | `$0.0680` | Unidirectional, `V_RWM=22 V`, `V_C=35.5 V` (< 40 V `INA226`). Alt: `C10214` (RUILON, 2.7k) |
| `D2` | 1 | `SS34` 40 V 3 A Schottky | SMA | **`C8678`** | **Basic** | MDD `SS34` | 1.34M | `$0.0342` | Flyback proteksi beban induktif di `VOUT` |
| `D3` | 1 | `BZT52C10` 10 V Zener | SOD-123 | **`C19077408`** | **Preferred** | HJC `BZT52C10` | 478k | `$0.0175` | Clamp `\|V_GS\|` MOSFET (disipasi 45 mW vs 350 mW rating = 7.8× margin). Pas pada `D_SOD-123F` |
| `D4` | 1 | `BAT54WS` 30 V 200 mA | SOD-323 | **`C7502694`** | **Preferred** | HJC `BAT54WS` | 32k | `$0.0126` | Isolasi fast-trip `ALERT → NODE_TRIP` (drop-in `BAT54J` pada `D_SOD-323F`). Alt: `C86299` |
| `D5` | 1 | `SS36` 60 V 3 A Schottky | SMA | **`C7420367`** | **Preferred** | HJC `SS36` | 250k | `$0.0376` | Catch diode buck `TPS54260` (`I_R=0.5 mA @ 25°C`, `V_F=0.70 V @ 3 A`). Alt: `C16015` (MDD) |
| `D6` | 1 | `BZT52C3V6` 3.6 V Zener | SOD-123 | **`C19077397`** | **Preferred** | HJC `BZT52C3V6` | 140k | `$0.0204` | Clamp pin `EN` buck (disipasi 6 mW vs 350 mW = 58× margin) |
| `F1` | 1 | `5 A 63 V DC` Fast Fuse | 1206 | **`C1972666`** | Extended | Littelfuse `0440005.WRA` | 4,068 | `$0.2305` | **63 V DC** (aman di atas clamp 35.5 V TVS!), 50 A interrupt, `I²t=4.76 A²s`. Alt 32 V: `C57525` |
| `J1` | 1 | `TYPE-C-31-M-12` 16P | USB-C SMD | **`C165948`** | Extended | HRO `TYPE-C-31-M-12` | 172k | `$0.1858` | Rated `20 V / 5 A`, 10,000 siklus |
| `L1` | 1 | `10 µH` Molded 3.5 A | 5.4×5.2×3.0 | **`C177248`** | Extended | cjiang `FXL0530-100-M` | 245k | `$0.1137` | `I_sat=3.5 A`, `I_rms=3.2 A`, `DCR=125 mΩ`, `h=3.0 mm`; gap pad `2.2 mm` pas 100% di `MAPI-5030`! Alt: `C181721` |
| `Q1, Q2` | 2 | `HT06P460S` `-60 V / -8 A` | SOT-223 | **`C49066909`** | Extended | HJC `HT06P460S` | 2,575 | `$0.3464` | Pengganti live-stock `DMP6023LE-13` (`C154901` stok 0): `26 mΩ @ -10 V`, `Qg=37.6 nC`, `V_GS=±20 V`, pin `1=G, 2/Tab=D, 3=S`. Alt: `C7472428` (`UMW NTF2955T1G`) |
| `Q3` | 1 | `MMBT3904` NPN 40 V | SOT-23 | **`C20526`** | **Basic** | JSCJ `MMBT3904` | 3.44M | `$0.0103` | Driver gate low-side untuk `Q1/Q2` |
| `R1, R2` | 2 | `10 Ω 1% 0.25 W` | 1206 | **`C17903`** | **Basic** | Uni-Royal `1206W4F100JT5E` | 1.30M | `$0.0050` | Filter RC input `CH224A VHV` (Rev-B.2: ganti 510 Ω Extended → 10 Ω Basic, hemat $3 & 273 mW!) |
| `R3, R4, R6, R9, R13–R16, R20–R23, R28` | 13 | `10 kΩ 1%` | 0603 | **`C25804`** | **Basic** | Uni-Royal `0603WAF1002T5E` | 42.47M | `$0.0017` | Pull-up/down, `R6` comp (Rev-B.2), pembagi ADC `R28` |
| `R5` | 1 | `240 kΩ 1%` | 0603 | **`C4197`** | **Preferred** | Uni-Royal `0603WAF2403T5E` | 227k | `$0.0016` | Frekuensi buck `RT/CLK` (~500 kHz) |
| `R7` | 1 | `68 kΩ 1%` | 0603 | **`C23231`** | **Basic** | Uni-Royal `0603WAF6802T5E` | 688k | `$0.0016` | Feedback atas `TPS54260` (`V_OUT = 3.27 V`) |
| `R8, R10` | 2 | `22 kΩ 1%` | 0603 | **`C31850`** | **Basic** | Uni-Royal `0603WAF2202T5E` | 2.26M | `$0.0021` | Konsolidasi `R8` (FB bawah) + `R10` (gate pull-up `Q1/Q2`) |
| `R11` | 1 | `2.2 kΩ 1%` | 0805 | **`C17520`** | **Basic** | Uni-Royal `0805W8F2201T5E` | 2.27M | `$0.0034` | Gate pull-down `Q1/Q2` ke `Q3` (0805 125 mW) |
| `R12, R18, R19` | 3 | `4.7 kΩ 1%` | 0603 | **`C23162`** | **Basic** | Uni-Royal `0603WAF4701T5E` | 16.94M | `$0.0016` | Base `Q3` (`R12`) + I2C pull-up (`R18, R19`) |
| `R24` | 1 | `20 mΩ 1% 2 W` Shunt | 2512 | **`C105360`** | Extended | PSA `FMF25FPJR020-LH` | 19.5k | `$0.0703` | Current-sense ±70 ppm/°C, **2 W** (disipasi max 0.18 W @ 3 A = 11× margin). Alt ±25 ppm: `C154677` |
| `R27` | 1 | `100 kΩ 1%` | 0603 | **`C25803`** | **Basic** | Uni-Royal `0603WAF1003T5E` | 17.46M | `$0.0020` | Pembagi atas pre-switch `VBUS_PD` ADC (`IO0`, 1/11) |
| `R29, R30` | 2 | `10 Ω 1%` | 0603 | **`C22859`** | **Basic** | Uni-Royal `0603WAF100JT5E` | 4.77M | `$0.0013` | Proteksi `dV/dt` pada `INA226 IN+/IN-` (TI `SBOS547C` §6.4.2) |
| `SW1, SW2, SW3` | 3 | Tactile `6×6 mm, h=4.3` | SMD-4P | **`C2837530`** | Extended | Kinghelm `KH-6X6X4.3H-STM` | 45.6k | `$0.0217` | Gull-wing, pitch `4.50 mm`, span `8.5 mm`, `h=4.3 mm` — cocok 100% ke `SW_SPST_PTS645Sx43SMTR92` |
| `U1` | 1 | `WCH CH224A` PD 3.2 | ESSOP-10 | **`C42459160`** | Extended | WCH `CH224A` | 46.0k | `$0.4391` | Pengganti aktif `CH224K` (`C970725` stok 0). Pin 1=`VHV`, Pin 8=`VBUS`, internal 5.1 kΩ `Rd` |
| `U2` | 1 | `TPS54260DGQR` 60 V Buck | MSOP-10-EP | **`C51800`** | Extended | Texas Instruments | 13.9k | `$1.2068` | Kemasan Tape & Reel (`R` suffix), 3.5–60 V, 2.5 A |
| `U3` | 1 | `INA226AIDGSR` Monitor | VSSOP-10 | **`C49851`** | Extended | Texas Instruments | 10.2k | `$0.6603` | 0–36 V op / 40 V abs max, I2C `0x40`, hardware `ALERT` |
| `U4` | 1 | `ESP32-C3-WROOM-02-N4` | SMD 20×18 | **`C2934560`** | Extended | Espressif Systems | 12.9k | `$3.0217` | 4 MB Flash, antena PCB di tepi kanan (`keep-out` bebas Cu) |

> **DNP (Do Not Populate — tidak masuk BOM/CPL):** `R25`, `R26` (`5.1 kΩ` 0603 pada `CC1/CC2`) dibiarkan kosong karena `CH224A` sudah mengintegrasikan resistor `5.1 kΩ Rd` internal (memasangnya membuat `Rd = 2.55 kΩ` yang melanggar spesifikasi USB-C!).

---

## 4. Estimasi Biaya JLCPCB (Excl. Ongkir)

Kalkulasi berdasarkan harga komponen live JLCPCB saat audit:

| Komponen Biaya | Opsi A: **2 PCBA** (+ 3 bare PCB) | Opsi B: **5 PCBA** (semua dirakit) | Catatan |
|---|---:|---:|---|
| 5× PCB 2-Layer `85×54 mm` (LeadFree HASL) | `~$4.00` | `~$4.00` | Tambah **`+$15.00`** jika pilih **ENIG** *(disarankan)* |
| Economic PCBA Setup Fee | `$8.00` | `$8.00` | Flat per order |
| Biaya Solder Joints (`~$0.0017` × ~180 pad × qty) | `~$0.61` | `~$1.53` | — |
| Biaya Extended Feeder (`11 × $3.00`) | `$33.00` | `$33.00` | **Hemat `$15.00`** berkat 5 part Preferred Extended! |
| Harga Komponen SMD (64 part/board) | `$15.00` (`$7.50`/pcs) | `$36.60` (`$7.32`/pcs) | Terverifikasi live API JLCPCB |
| **Total Estimasi (HASL Lead-Free)** | **`~$60.61`** (`~$30.31`/unit) | **`~$83.13`** (`~$16.63`/unit) | Belum termasuk ongkir & pajak impor |
| **Total Estimasi (ENIG — Disarankan)** | **`~$75.61`** (`~$37.81`/unit) | **`~$98.13`** (`~$19.63`/unit) | Sangat disarankan untuk MSOP 0.5 mm (`U2/U3`) |
| Tambahan Part THT + OLED + Baut (beli lokal/LCSC) | `~$4.00`/unit | `~$4.00`/unit | Lihat Bagian 6 di bawah |

---

## 5. Audit Rotasi & Centroid CPL (`make_jlc_cpl.py`)

`jlc_cpl.csv` dihasilkan dari `hardware/exports/pos.csv` menggunakan [`make_jlc_cpl.py`](make_jlc_cpl.py) dengan tabel koreksi dari `JLCKicadTools` dan pengukuran langsung geometri `F.Fab` KiCad 9:

| Ref | Footprint KiCad | Koreksi Rotasi | Koreksi Centroid | Cara Cek di Preview 3D JLCPCB (Tampak Atas, USB-C di Kiri) |
|---|---|---:|---|---|
| `J1` | `USB_C_Receptacle_HRO_TYPE-C-31-M-12` | **`+180°`** (`-90→90°`) | `0` | Mulut konektor USB-C menghadap **tepi kiri** board, kaki shield masuk slot |
| `U4` | `ESP32-C3-WROOM-02` | **`+270°`** (`-90→180°`) | **`+3.05 mm` X** (`66.50→69.55`) | Badan modul pas di kotak silk; **antena (ujung tanpa pin) ke kanan** di atas area keep-out |
| `U1` | `SSOP-10-1EP_3.9x4.9mm_P1mm...` | **`+270°`** (`0→270°`) | `0` | Titik Pin 1 (`VHV`) di **kiri-atas**, cocok dengan titik silk |
| `U2`, `U3` | `MSOP-10...` (`TPS54260`, `INA226`) | **`+270°`** (`0→270°`) | `0` | Titik Pin 1 di **kiri-atas**, cocok dengan titik/segitiga silk |
| `Q1` | `SOT-223-3_TabPin2` | **`+180°`** (`0→180°`) | `0` | Tab besar (Drain) di **kanan**, 3 kaki kecil di **kiri** |
| `Q2` | `SOT-223-3_TabPin2` | **`+180°`** (`180→0°`) | `0` | Tab besar (Drain) di **kiri**, 3 kaki kecil di **kanan** (berhadapan dengan `Q1`) |
| `Q3` | `SOT-23` | **`−90°`** (`0→270°`) | `0` | 2 kaki di **kiri**, 1 kaki di **kanan** |
| `D1`, `D2`, `D3` | `D_SMB`, `D_SMA`, `D_SOD-123F` | **`0°`** (`90→90°`) | `0` | Garis **katoda di bawah** (sesuai garis silk KiCad — cek khusus HJC `D3`!) |
| `D4` | `D_SOD-323F` | **`0°`** (`0→0°`) | `0` | Garis **katoda di kiri** (cek khusus HJC `C7502694` di preview!) |
| `D5`, `D6` | `D_SMA`, `D_SOD-123F` | **`0°`** (`-90→270°`) | `0` | Garis **katoda di atas** (`D5` menghadap `U2`; cek khusus HJC `D5/D6` di preview!) |
| `SW1–SW3` | `SW_SPST_PTS645Sx43SMTR92` | `0°` (`0→0°`) | `0` | Kaki gull-wing memanjang **kiri-kanan** tepat di atas 4 pad (bukan atas-bawah!) |
| `F1`, `L1`, `R*`, `C*` | Non-polar | `0°` | `0` | Badan komponen pas di tengah pad (`F1` vertikal di `(12.3, -22.8)` tepat di atas `J1`) |

> **Catatan Polaritas Dioda:** Pada KiCad & standar JLCPCB, katoda dioda berada di **kiri** pada rotasi `0°`. Namun beberapa vendor (termasuk HJC Preferred Extended) kadang memutar orientasi tape-and-reel 180°. **Wajib cek garis katoda setiap dioda `D1–D6` pada layar *Component Placement Preview* JLCPCB** terhadap garis silk KiCad; jika terbalik, klik *Rotate 180°* langsung di viewer JLCPCB.

---

## 6. Beli Terpisah / Solder Sendiri (THT, OLED & Fastener Case)

Daftar ini disinkronkan dengan [`hand_solder_tht.csv`](hand_solder_tht.csv) dan [`mechanical/README.md`](../mechanical/README.md):

| Item | Qty/Unit | Referensi LCSC / Spek | Catatan Penting |
|---|---:|---|---|
| `J2` Pin socket female `1×4P 2.54 mm` | 1 | `C2718488` (BOOMELE) | Header I2C untuk OLED |
| `J3` Terminal blok sekrup `2P 5.08 mm` | 1 | `C8465` (`WJ500V-5.08-2P`, **18 A / 250 V**) | Output beban (wajib rating ≥ 5 A, `−` di kiri / `+` di kanan) |
| `J4` Pin header male `1×4P 2.54 mm` | 1 | `C53055674` (LXWCONN) | Opsional (debug/flash USB native). **Pin 1 = NC** (jangan sambungkan 5 V!) |
| **OLED 0.96" SSD1306 I2C 4-pin** (128×64) | 1 | Varian dual-color kuning/biru atau putih | ⚠️ **WAJIB cek urutan pin `GND, VCC, SCL, SDA`!** Modul dengan urutan `VCC, GND, SCL, SDA` akan langsung rusak jika salah colok! |
| **Kabel fleksibel silikon ±7 cm** (26–28 AWG) | 4 helai | Merah/Hitam/Kuning/Biru | Sambungkan dari OLED ke `J2` (solder langsung ke pin modul OLED agar hemat tinggi di dalam case) |
| **Baut M3 × 16 mm** Socket Head Cap (DIN 912) | 4 | Stainless / Black Oxide | Mengunci `base` + PCB + `lid` case 3D-print |
| **Baut M2 × 4 mm** Self-Tapping *(rekomendasi)* | 4 | Atau `M2 × 5 mm` + ring nilon 1 mm | Mengunci modul OLED ke 4 bos tutup (pilot dalam `3.0 mm`, sisa atap `0.9 mm` — jangan paksa M2×5 tanpa ring!) |

---

## 7. Regenerasi Ulang CPL (Jika PCB Diubah)

```bash
kicad-cli pcb export pos -o hardware/exports/pos.csv --format csv --units mm --side front \
    hardware/usbc_pd_smart_psu.kicad_pcb
python3 manufacturing/make_jlc_cpl.py hardware/exports/pos.csv
```

Script `make_jlc_cpl.py` otomatis melakukan validasi paritas ketat: akan gagal (*exit code 1*) jika ada designator yang hilang atau tidak cocok antara `jlc_bom.csv`, `hand_solder_tht.csv`, dan `pos.csv`.

Untuk checklist lengkap sebelum klik *Pay*, lanjutkan ke [`checkout_checklist.md`](checkout_checklist.md).
