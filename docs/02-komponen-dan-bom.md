# 02 — Pemilihan Komponen, Trade-off & BOM (Rev-B)

## 1. Alasan Pemilihan Komponen Utama & Alternatif yang Ditolak

| Blok | Pilihan Final (Rev-B) | Alternatif yang Ditolak & Alasannya |
| :--- | :--- | :--- |
| **Input Surge TVS** | **`SMBJ22A`** (`V_RWM = 22 V`, `V_C = 35.5 V`) | **`SMBJ24A`**: Tegangan *clamping* maks mencapai `38.9 V` (terlalu dekat dengan batas `40 V` `INA226`). `SMBJ22A` tetap aman di atas `20 V` PD (`21 V` max) dan menjepit di `35.5 V`. |
| **Buck Converter `3.3 V`** | **`SCT2632STER`** (`C2916526`, `4.5–60 V`, `3 A`, ESOP-8) | **`SY8303AIC` (`40 V`)**: Margin terhadap TVS hanya `1.1 V`. **`TPS54302` (`28 V`)**: Di bawah `V_C` TVS. **`XL1509-5.0 + LDO`**: Gagal pada `VBUS = 4.75 V`. |
| **Load Switch (Back-to-Back)** | **2× `DMP6023LE-13`** (`C154901`, `SOT-223`, `-60 V`, `-7 A`) | **`AO4407A` (`-30 V`)**: Rating `V_DS` di bawah `V_C` TVS (`35.5 V`) dan single MOSFET tidak memblokir *back-feed* saat OFF. `DMP6023LE-13` tahan `-60 V`, `V_GS = ±20 V`, dan 2× unit memakai 1 part number yang sama (**$0 tambahan Extended fee**). |
| **Current/Power Monitor** | **TI `INA226AIDGSR`** (`C49851`, `36 V` op / `40 V` abs, VSSOP-10) | **`INA219`**: Batas common-mode hanya `26 V` dan tidak punya pin `ALERT` untuk *hardware fast-trip*. |
| **USB-C PD Sink** | **WCH `CH224K`** (`C970725`, ESSOP-10) | **FUSB302 / STUSB4500**: Lebih mahal/kompleks. Catatan: Pin 8 (`VBUS`) pada `CH224K` dibiarkan **NC** sesuai datasheet karena batas abs max-nya hanya `13.5 V`. |
| **USB-C Receptacle** | **16-Pin SMD Right-Angle** (`C2765186` / `C165948`) | **6-Pin Power-Only**: Tidak punya `D+/D-` untuk *fallback* QC. |
| **MCU** | **`ESP32-C3-MINI-1-N4`** (`C2838502`) | **`RP2040`**: Butuh flash QSPI + kristal eksternal, terlalu padat di PCB `85 × 54 mm` 2-layer. |

---

## 2. BOM Rev-B (Strategi JLCPCB Basic-Part-First)

> **Catatan Verifikasi**: Database lokal JLCPCB di workspace saat ini masih kosong (`0` parts). Sebelum *checkout* PCBA atau mengunci final di Phase 3, seluruh nomor LCSC, status **Basic/Extended**, stok aktual, dan kecocokan **footprint KiCad** wajib diverifikasi terlebih dahulu.

| Designator | Komponen | Nilai / Spesifikasi | Paket | LCSC Part # | Tier JLCPCB | Catatan |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `J1` | USB-C Receptacle 16P | SMD Right-Angle, `3 A+` | USB-C-16P | `C2765186` *(alt: `C165948` 5A)* | Basic / Low-cost | Verifikasi pinout shield sebelum routing |
| `U1` | USB-C PD Sink IC | WCH `CH224K` | ESSOP-10 | `C970725` | **Extended** | Pin 8 (`VBUS`) dibiarkan **NC**; EP ke `GND` |
| `U2` | Buck Converter 3.3 V | `SCT2632STER` (`4.5–60 V`, `3 A`) | ESOP-8 | `C2916526` | **Extended** | Margin `+24.5 V` di atas `V_C` TVS |
| `U3` | Current/Power Monitor | TI `INA226AIDGSR` (`36 V` op / `40 V` abs) | VSSOP-10 | `C49851` | **Extended** | Alamat I2C `0x40` (`A0=GND`, `A1=GND`) |
| `U4` | MCU Wi-Fi/BLE | `ESP32-C3-MINI-1-N4` (`4 MB` Flash) | Module SMD | `C2838502` | **Extended** | Area antena di tepi PCB (*keep-out*) |
| `Q1, Q2` | P-Channel MOSFET (2×) | `DMP6023LE-13` (`-60 V`, `-7 A`, `35 mΩ` @ `-4.5 V`) | SOT-223 | `C154901` | **Extended** *(1× fee)* | Dipasang *Back-to-Back Common-Source* |
| `Q3` | NPN Gate Driver | `MMBT3904` (`40 V`, `200 mA`) | SOT-23 | `C20526` | **Basic** | Driver low-side untuk gate `Q1 & Q2` |
| `R_SHUNT` | Shunt Resistor | `20 mΩ`, `1%`, `1 W` | `2512` | *Verify LCSC* | **Extended** | Wajib *Kelvin sense* pad |
| `D1` | Input TVS Diode | `SMBJ22A` (`22 V`, `V_C=35.5 V`, `600 W`) | SMB (DO-214AA) | *Verify Basic* | **Basic** | Dekat port USB-C `J1` |
| `D2` | Output Flyback Diode | `SS34` (`40 V`, `3 A` Schottky) | SMA | `C8678` | **Basic** | *Reverse-biased* across `VOUT–GND` |
| `D3` | Gate Clamp Zener | `BZT52C10` (`10 V`, `500 mW`) | SOD-123 | *Verify Basic* | **Basic** | Menjepit `|V_GS|` `Q1/Q2` di `10 V` |
| `D4` | Fast-Trip Isolation | `BAT54` (`30 V`, `200 mA` Schottky) | SOT-23 | *Verify Basic* | **Basic** | Katoda ke `ALERT`, Anoda ke basis `Q3` |
| `L1` | Buck Inductor | `10 µH` (`I_sat ≥ 1.5 A`, shielded) | `4×4` / `5×5 mm` | *Verify Basic* | **Basic** | Untuk `SCT2632STER` |
| `R1, R2` | `CH224K` VDD Dropper | `2× 510 Ω` seri (`1.02 kΩ`, `0.25 W`) | `1206` | *Verify Basic* | **Basic** | Disipasi `0.137 W`/resistor @ `20 V` |
| `R_FB1` | Buck Feedback Atas | `68 kΩ` (`1%`) | `0603` | *Verify Basic* | **Basic** | Untuk `SCT2632` (`V_FB=0.8 V`) → `3.273 V` |
| `R_FB2` | Buck Feedback Bawah | `22 kΩ` (`1%`) | `0603` | *Verify Basic* | **Basic** | Untuk `SCT2632` (`V_FB=0.8 V`) → `3.273 V` |
| `R_FREQ` | Buck Freq Set | Sesuai datasheet `SCT2632` (`500 kHz`) | `0603` | *Verify Basic* | **Basic** | Pin `RT/CLK` `SCT2632` |
| `R_GS, R_GP` | Gate Pull-up & Pull | `22 kΩ` (`0603`), `2.2 kΩ` (`0805`) | `0603` / `0805` | *Verify Basic* | **Basic** | Antara `COMMON_S`, `Q_GATE`, dan `Q3` |
| `R_BASE` | Series & Pull-down | `1 kΩ` & `100 kΩ` | `0603` | *Verify Basic* | **Basic** | `LOAD_EN` ke basis `Q3` |
| `R_PU` | Pull-up Logic/I2C | `10 kΩ` (CFG1, PG, ALERT, BTN, EN, GPIO2/8), `4.7 kΩ` (I2C) | `0603` | *Verify Basic* | **Basic** | Standard Basic passives |
| `C_IN_BUCK` | Input Buck Caps | `2× 10 µF / 50 V` (`1206`) + `100 nF / 50 V` (`0603`) | `1206` / `0603` | *Verify Basic* | **Basic** | Wajib rating `50 V` (aman di atas `35.5 V`) |
| `C_OUT_BUCK` | Output Buck Caps | `2× 22 µF / 16 V` (`0805`) + `100 nF / 16 V` (`0603`) | `0805` / `0603` | *Verify Basic* | **Basic** | Filter rail `3V3_LOGIC` |
| `C_BOOT` | Buck Bootstrap Cap | `100 nF / 16 V` (atau `25 V`) | `0603` | *Verify Basic* | **Basic** | Pin `BST` ke `SW` `SCT2632` |
| `C_MISC` | Decoupling & Output | `1 µF` (`CH224K_VDD`, `EN`), `100 nF 50 V` + `1 µF 50 V` (`VOUT`) | `0603` / `0805` | *Verify Basic* | **Basic** | `C_OUT` minimal (`0.22 mJ` @ `20 V`) |
| `SW1–SW3` | Tactile Buttons | `VOLT`, `OCP`, `ON/OFF` (SMD) | `3×6 mm` / `4×4 mm` | *Verify Basic* | **Basic** | Active-LOW |
| `J2` | Header OLED 0.96" | Header `1×4P 2.54 mm` (THT) | THT | *Hand-solder* | THT | `GND, VCC, SCL, SDA` |
| `J3` | Output Terminal | Screw Terminal `1×2P 5.08 mm` (THT) | THT | *Hand-solder* | THT | `VOUT+`, `GND` |
| `J4` | Debug / Flash Header | Header `1×4P 2.54 mm` (`3V3, D-, D+, GND`) | THT | *DNP / Hand-solder* | THT | Native USB Serial/JTAG `ESP32-C3` |

**Estimasi Extended Part Fee**: Tetap **7 jenis Extended** (`CH224K`, `SCT2632STER`, `INA226AIDGSR`, `ESP32-C3-MINI-1-N4`, `DMP6023LE-13`, `20 mΩ 2512`), karena `Q1` dan `Q2` memakai komponen yang identik (`DMP6023LE-13`).
