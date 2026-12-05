# 02 — Pemilihan Komponen, Trade-off & Draft BOM (Rev-B)

## 1. Alasan Pemilihan Komponen Utama & Alternatif yang Ditolak

| Blok | Pilihan Rev-B | Alternatif yang Ditolak & Alasannya |
| :--- | :--- | :--- |
| **Input Surge TVS** | **`SMBJ22A`** (`V_RWM = 22 V`, `V_C = 35.5 V` @ `16.9 A`) | **`SMBJ24A`**: `V_C(max) = 38.9 V` terlalu dekat dengan `40 V` abs max `INA226`. `SMBJ22A` masih di atas `20 V + 5% = 21 V`. |
| **Buck Converter `3.3 V`** | **`TPS54260DGQ`** (`C51800`, **`3.5–60 V`**, `2.5 A`, MSOP-10-1EP) | **`SCT2632STER`**: Tidak tersedia di library KiCad 9; batas bawah `4.5 V` terlalu sempit saat drop kabel `5 V / 3 A`. `TPS54260DGQ` turun hingga **`3.5 V`** (menyelesaikan isu UVLO `5 V`) dan tersedia native di KiCad 9 (memerlukan 1 catch diode `SS36` 60 V). |
| **Load Switch (Back-to-Back)** | **2× `DMP6023LE-13`** (`C154901`, `SOT-223`, `-60 V`, `-7 A`) | **`AO4407A` (`-30 V`)**: Rating `V_DS` di bawah `V_C` TVS (`35.5 V`) dan single MOSFET tidak memblokir *back-feed* saat OFF. |
| **Current/Power Monitor** | **TI `INA226AIDGSR`** (`C49851`, `36 V` op / `40 V` abs, VSSOP-10) | **`INA219`**: Batas common-mode hanya `26 V` dan tidak punya pin `ALERT`. |
| **USB-C PD Sink** | **WCH `CH224K`** (`C970725`, ESSOP-10, **Mode PD-Only**) | **Fallback DP/DM**: Dibatalkan pada Rev-B agar sesuai manual WCH: `DP/DM` konektor `J1` diputus, `DP` & `DM` pada `CH224K` disatukan, sehingga Pin 8 (`VBUS`, abs max `13.5 V`) sah dibiarkan **NC**. |
| **USB-C Receptacle** | **`HRO TYPE-C-31-M-12`** (`C165948`, **20 V / 5 A**, 16P) | **`C2765186`**: Rating hanya `5 V / 3 A`. `HRO TYPE-C-31-M-12` tersedia native di KiCad 9 dan rated `20 V / 5 A`. |
| **MCU** | **`ESP32-C3-WROOM-02-N4`** (`C2934560`) | **`ESP32-C3-MINI-1-N4`**: Tidak tersedia di library KiCad 9/PartReel. `WROOM-02` tersedia native di KiCad 9 dengan pinout GPIO identik. **`RP2040`**: Butuh flash & kristal eksternal. |

---

## 2. Draft BOM (Preliminary Rev-B — Belum Terkunci Final)

> **Catatan Status BOM**: Dokumen ini berstatus **Draft BOM** (bukan *Locked BOM*) karena database lokal JLCPCB masih kosong (`0` parts) dan sejumlah item pasif/dioda/konektor masih bertanda `Verify`. Seluruh **MPN, datasheet resmi, nomor LCSC, tier Basic/Extended, stok aktual, dan footprint KiCad** wajib diverifikasi sebelum *freeze* Phase 3/4.

| Designator | Komponen | Nilai / Spesifikasi | Paket | LCSC Part # | Tier JLCPCB | Catatan |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `J1` | USB-C Receptacle 16P | `HRO TYPE-C-31-M-12` (`20 V / 5 A`) | USB-C-16P | `C165948` | Verify | `DP/DM` di konektor dibiarkan **NC** (PD-Only) |
| `U1` | USB-C PD Sink IC | WCH `CH224K` | ESSOP-10 | `C970725` | **Extended** | `DP=DM` disatukan; Pin 8 (`VBUS`) **NC**; EP ke `GND` |
| `U2` | Buck Converter 3.3 V | `TPS54260DGQ` (`3.5–60 V`, `2.5 A`) | MSOP-10-1EP | `C51800` | **Extended** | Menyelesaikan margin `5 V` drop kabel |
| `U3` | Current/Power Monitor | TI `INA226AIDGSR` (`36 V` op / `40 V` abs) | VSSOP-10 | `C49851` | **Extended** | Alamat I2C `0x40` (`A0=GND`, `A1=GND`) |
| `U4` | MCU Wi-Fi/BLE | `ESP32-C3-WROOM-02-N4` (`4 MB` Flash) | Module SMD | `C2934560` | **Extended** | Area antena di tepi PCB (*keep-out*) |
| `Q1, Q2` | P-Channel MOSFET (2×) | `DMP6023LE-13` (`-60 V`, `-7 A`, `35 mΩ` @ `-4.5 V`) | SOT-223 | `C154901` | **Extended** | 1 part unik (`$0` ekstra fee); *Common-Source* |
| `Q3` | NPN Gate Driver | `MMBT3904` (`40 V`, `200 mA`) | SOT-23 | `C20526` | **Basic** | Driver low-side untuk gate `Q1 & Q2` |
| `R_SHUNT` | Shunt Resistor | `20 mΩ`, `1%`, `1 W` | `2512` | *Verify LCSC* | **Extended** *(est.)* | Wajib *Kelvin sense* pad |
| `D1` | Input TVS Diode | `SMBJ22A` (`22 V`, `V_C=35.5 V`, `600 W`) | SMB (DO-214AA) | *Verify LCSC* | Verify Basic | Dekat port USB-C `J1` |
| `D2` | Output Flyback Diode | `SS34` (`40 V`, `3 A` Schottky) | SMA | `C8678` | Verify Basic | *Reverse-biased* across `VOUT–GND` |
| `D3` | Gate Clamp Zener | `BZT52C10` (`10 V`, `500 mW`) | SOD-123 | *Verify LCSC* | Verify Basic | Menjepit `|V_GS|` `Q1/Q2` di `10 V` |
| `D4` | Fast-Trip Isolation | `BAT54J` (`30 V`, `200 mA` Schottky) | SOD-323F | *Verify LCSC* | Verify Basic | Katoda ke `ALERT`, Anoda ke `NODE_TRIP` (antara `R_BASE1` & `R_BASE2`) |
| `D5` | Buck Catch Diode | `SS36` / `B360B` (`60 V`, `3 A` Schottky) | SMA / SMB | *Verify LCSC* | Verify Basic | Freewheeling diode untuk `TPS54260DGQ` |
| `L1` | Buck Inductor | `10 µH` (`I_sat ≥ 1.5 A`, shielded) | `4×4` / `5×5 mm` | *Verify LCSC* | Verify Basic | Cek `I_sat`, `I_rms`, & `DCR` |
| `R1, R2` | `CH224K` VDD Dropper | `2× 510 Ω` seri (`1.02 kΩ`, `0.25 W`) | `1206` | *Verify LCSC* | Verify Basic | Disipasi `0.137 W`/resistor @ `20 V` |
| `R_FB1` | Buck Feedback Atas | `68 kΩ` (`1%`) | `0603` | *Verify LCSC* | Verify Basic | `V_OUT = 3.273 V` (`V_REF=0.8 V`) |
| `R_FB2` | Buck Feedback Bawah | `22 kΩ` (`1%`) | `0603` | *Verify LCSC* | Verify Basic | `V_OUT = 3.273 V` (`V_REF=0.8 V`) |
| `R_T` | Buck Freq Set (`RT/CLK`) | **`240 kΩ` (`1%`)** → `500 kHz` | `0603` | *Verify LCSC* | Verify Basic | Sesuai kurva datasheet `TPS54260` |
| `R_COMP, C_COMP` | Buck Loop Comp | `15 kΩ` (`0603`), `3.3 nF` + `100 pF` (`0603`) | `0603` | *Verify LCSC* | Verify Basic | Kompensasi pin `COMP` + `C_SS = 4.7 nF` |
| `R_GS, R_GP` | Gate Pull-up & Pull | `22 kΩ` (`0603`), `2.2 kΩ` (`0805`) | `0603` / `0805` | *Verify LCSC* | Verify Basic | Antara `COMMON_S`, `Q_GATE`, dan `Q3` |
| `R_BASE1, R_BASE2` | Base Divider Driver `Q3` | `2× 4.7 kΩ` seri (`GPIO5 → NODE_TRIP → Base Q3`) | `0603` | *Verify LCSC* | Verify Basic | Menjamin `ALERT` dominan atas `GPIO5 = HIGH` |
| `R_PD` | Base Pull-down `Q3` | `10 kΩ` (Base `Q3` ke `GND`) | `0603` | *Verify LCSC* | Verify Basic | Safe OFF saat boot + pembagi `4.7k/10k` saat trip |
| `R_PU` | Pull-up Logic/I2C | `10 kΩ` (CFG1, PG, ALERT, BTN, EN, GPIO2/8), `4.7 kΩ` (I2C) | `0603` | *Verify LCSC* | Verify Basic | Standard Basic passives |
| `C_IN_BUCK` | Input Buck Caps | `2× 10 µF / 50 V` (`1206`) + `100 nF / 50 V` (`0603`) | `1206` / `0603` | *Verify LCSC* | Verify Basic | Cek kurva DC-bias pada `20 V` |
| `C_OUT_BUCK` | Output Buck Caps | `2× 22 µF / 16 V` (`0805`) + `100 nF / 16 V` (`0603`) | `0805` / `0603` | *Verify LCSC* | Verify Basic | Cek kapasitansi efektif |
| `C_BOOT` | Buck Bootstrap Cap | `100 nF / 16 V` (atau `25 V`) | `0603` | *Verify LCSC* | Verify Basic | Pin `BOOT` ke `PH` `TPS54260` |
| `C_MISC` | Decoupling & Output | `1 µF` (`CH224K_VDD`, `EN`), `100 nF 50 V` + `1 µF 50 V` (`VOUT`) | `0603` / `0805` | *Verify LCSC* | Verify Basic | `C_OUT` lokal `1.1 µF` |
| `SW1–SW3` | Tactile Buttons | `VOLT`, `OCP`, `ON/OFF` (SMD) | `3×6 mm` / `4×4 mm` | *Verify LCSC* | Verify Basic | Active-LOW |
| `J2` | Header OLED 0.96" | Header `1×4P 2.54 mm` (THT) | THT | *Hand-solder* | THT | `GND, VCC, SCL, SDA` |
| `J3` | Output Terminal | Screw Terminal `1×2P 5.08 mm` (THT) | THT | *Hand-solder* | THT | `VOUT+`, `GND` (cek rating arus ≥ 5 A) |
| `J4` | Debug / Flash Header | Header `1×4P 2.54 mm` (`3V3, D-, D+, GND`) | THT | *DNP / Hand-solder* | THT | Native USB Serial/JTAG `ESP32-C3` |

### Hitungan Part Unik Extended (Konsisten)
Berdasarkan part unik yang dipesan: **6 jenis part Extended** (`CH224K`, `TPS54260DGQ`, `INA226AIDGSR`, `ESP32-C3-WROOM-02-N4`, `DMP6023LE-13`, dan `Shunt 20 mΩ 2512`). Karena `Q1` dan `Q2` memakai `DMP6023LE-13` yang sama, tidak ada tambahan biaya *setup feeder*.

### Checklist Verifikasi Footprint & CAD (Sebelum Phase 3 Selesai)
- [ ] `CH224K` (`ESSOP-10` + exposed pad), `TPS54260DGQ` (`MSOP-10` + PowerPAD), `INA226` (`VSSOP-10`).
- [ ] `DMP6023LE-13` (`SOT-223` — pastikan pinout `1=Gate, 2/4(Tab)=Drain, 3=Source` sesuai simbol & PCB).
- [ ] `ESP32-C3-WROOM-02-N4` (antena *keep-out*), `USB-C 16P` (posisi pin `CC1/CC2` & shield stakes), `2512` (Kelvin pads).
