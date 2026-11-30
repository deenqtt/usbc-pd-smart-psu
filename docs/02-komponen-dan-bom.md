# 02 — Pemilihan Komponen, Trade-off & Locked BOM

## 1. Alasan Pemilihan Komponen Utama & Alternatif yang Ditolak

| Blok | Pilihan Final | Alternatif yang Ditolak & Alasannya |
| :--- | :--- | :--- |
| **USB-C Receptacle** | **16-Pin SMD Right-Angle** (`C2765186` / `C165948`) | **6-Pin Power-Only**: Lebih mudah disolder, namun tidak memiliki pin `D+/D-` sehingga `CH224K` tidak bisa *fallback* ke QC2.0/3.0 bila charger bukan PD murni. **24-Pin**: Tidak perlu jalur SuperSpeed (`TX/RX`). |
| **USB-C PD Sink** | **WCH `CH224K`** (`C970725`, ESSOP-10) | **FUSB302 / STUSB4500**: Membutuhkan konfigurasi I2C kompleks atau harga IC jauh lebih mahal. `CH224K` murah, mendukung 5/9/12/15/20 V via 3 pin digital (`CFG1/2/3`), serta memiliki pin `PG`. |
| **Current/Power Monitor** | **TI `INA226AIDGSR`** (`C49851`, VSSOP-10) | **`INA219`**: Rating common-mode maks hanya **26 V** (terlalu mepet untuk transien 20 V PD) dan **tidak punya pin `ALERT`** untuk *hardware fast-trip*. `INA226` tahan **36 V**, resolusi 16-bit lebih presisi, dan punya pin `ALERT` (`140 µs`). |
| **Buck Converter `3.3 V`** | **`SY8303AIC`** (`C2937216`, TSOT-23-8, `4.5–40 V`, `3 A`) | **`TPS54302`**: Rating maks **28 V** (berisiko saat `SMBJ24A` *clamping* hingga `38.9 V`). **`XL1509-5.0` + `AMS1117-3.3`**: Gagal mempertahankan 5.0 V saat `VBUS = 4.75 V` (ujung kabel USB-C) dan memakan area PCB besar. |
| **Load Switch (e-Fuse)** | **`AO4407A`** (`C16072`, SOIC-8, `-30 V`, `-12 A`) | **`AO3401A` (`SOT-23`)**: `R_DS(on)` jauh lebih tinggi (~50–85 mΩ) dan paket `SOT-23` akan panas pada `3 A` (`P ≈ 0.45–0.75 W`). `AO4407A` hanya `≤ 17 mΩ` @ `-4.5 V` (`0.153 W` @ `3 A`). |
| **MCU** | **`ESP32-C3-MINI-1-N4`** (`C2838502`) | **`RP2040`**: Membutuhkan flash QSPI eksternal, kristal `12 MHz`, dan routing *decoupling* lebih padat di PCB 2-layer. Modul `ESP32-C3-MINI-1` hemat ruang, native USB-JTAG, dan memiliki ADC/I2C/Wi-Fi bawaan. |

---

## 2. Locked BOM (Strategi JLCPCB Basic-Part-First)

> **Catatan Verifikasi Stok**: Database lokal JLCPCB di workspace saat ini masih kosong (`0` parts). Sebelum *checkout* PCBA di JLCPCB, seluruh nomor LCSC di bawah wajib diverifikasi ketersediaan stok dan status **Basic vs Extended**-nya secara langsung (atau dengan mengunduh katalog via `download_jlcpcb_database`).

| Designator | Komponen | Nilai / Spesifikasi | Paket | LCSC Part # | Tier JLCPCB | Catatan |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `J1` | USB-C Receptacle 16P | SMD Right-Angle, `3 A+` | USB-C-16P | `C2765186` *(alt: `C165948` 5A)* | Basic / Low-cost | Cek footprint shield pads sebelum routing |
| `U1` | USB-C PD Sink IC | WCH `CH224K` | ESSOP-10 | `C970725` | **Extended** | Exposed pad ke `GND` |
| `U2` | Buck Converter 3.3 V | `SY8303AIC` (`4.5–40 V`, `3 A`, `500 kHz`) | TSOT-23-8 | `C2937216` | **Extended** | `V_C(SMBJ24A) < 40 V` |
| `U3` | Current/Power Monitor | TI `INA226AIDGSR` (`36 V`, I2C + `ALERT`) | VSSOP-10 | `C49851` | **Extended** | Alamat I2C `0x40` (`A0=GND`, `A1=GND`) |
| `U4` | MCU Wi-Fi/BLE | `ESP32-C3-MINI-1-N4` (`4 MB` Flash) | Module SMD | `C2838502` | **Extended** | Keep-out area antena di tepi PCB |
| `Q1` | P-Channel MOSFET | `AO4407A` (`-30 V`, `-12 A`, `17 mΩ`) | SOIC-8 | `C16072` | **Extended** | `V_GS(max) = ±20 V` |
| `Q2` | NPN Gate Driver | `MMBT3904` (`40 V`, `200 mA`) | SOT-23 | `C20526` | **Basic** | Driver low-side untuk gate `Q1` |
| `R_SHUNT` | Shunt Resistor | `20 mΩ`, `1%`, `1 W` | `2512` | *Verify LCSC* | **Extended** | Wajib *Kelvin sense* pad |
| `D1` | Input TVS Diode | `SMBJ24A` (`24 V`, `600 W`, Unidir) | SMB (DO-214AA) | *Verify Basic* | **Basic** | Dekat port USB-C `J1` |
| `D2` | Output Flyback Diode | `SS34` (`40 V`, `3 A` Schottky) | SMA | `C8678` | **Basic** | Proteksi beban induktif di `VOUT` |
| `D3` | Gate Clamp Zener | `BZT52C10` (`10 V`, `500 mW`) | SOD-123 | *Verify Basic* | **Basic** | Menjepit `|V_GS|` `AO4407A` di `10 V` |
| `D4` | Fast-Trip Isolation | `BAT54` (`30 V`, `200 mA` Schottky) | SOT-23 | *Verify Basic* | **Basic** | Jalur hardware trip `ALERT → Q2` |
| `L1` | Buck Inductor | `10 µH` (`I_sat ≥ 1.5 A`, shielded) | `4×4` / `5×5 mm` | *Verify Basic* | **Basic** | Untuk `SY8303AIC` |
| `R1, R2` | `CH224K` VDD Dropper | `2× 510 Ω` seri (`1.02 kΩ`, `0.25 W`) | `1206` | *Verify Basic* | **Basic** | Pembagi disipasi panas `0.279 W` |
| `R_FB1` | Buck Feedback Atas | `100 kΩ` (`1%`) | `0603` | *Verify Basic* | **Basic** | `V_OUT = 3.327 V` |
| `R_FB2` | Buck Feedback Bawah | `22 kΩ` (`1%`) | `0603` | *Verify Basic* | **Basic** | `V_OUT = 3.327 V` |
| `R_GS` | MOSFET Gate Pull-up | `22 kΩ` (`5%`) | `0603` | *Verify Basic* | **Basic** | Source–Gate `Q1` |
| `R_GP` | Gate Driver Pull | `2.2 kΩ` (`5%`) | `0805` | *Verify Basic* | **Basic** | Gate `Q1` ke Collector `Q2` |
| `R_BASE` | Series & Pull-down | `1 kΩ` & `100 kΩ` | `0603` | *Verify Basic* | **Basic** | `LOAD_EN` ke basis `Q2` |
| `R_PU` | Pull-up Logic/I2C | `10 kΩ` (CFG1, PG, ALERT, BTN, EN), `4.7 kΩ` (I2C) | `0603` | *Verify Basic* | **Basic** | Standard Basic passives |
| `C_IN_BUCK` | Input Buck Caps | `2× 10 µF / 50 V` (`1206`) + `100 nF / 50 V` (`0603`) | `1206` / `0603` | *Verify Basic* | **Basic** | Wajib rating `50 V` |
| `C_OUT_BUCK` | Output Buck Caps | `2× 22 µF / 16 V` (`0805`) + `100 nF / 16 V` (`0603`) | `0805` / `0603` | *Verify Basic* | **Basic** | Filter rail `3V3_LOGIC` |
| `C_MISC` | Decoupling & Output | `1 µF` (`CH224K_VDD`, `EN`), `100 nF 50 V` + `1 µF 50 V` (`VOUT`) | `0603` / `0805` | *Verify Basic* | **Basic** | `C_OUT` minimal untuk e-Fuse |
| `SW1–SW3` | Tactile Buttons | `VOLT`, `LIMIT`, `ON/OFF` (SMD) | `3×6 mm` / `4×4 mm` | *Verify Basic* | **Basic** | Active-LOW |
| `J2` | Header OLED 0.96" | Female/Male Header `1×4P 2.54 mm` (THT) | THT | *Hand-solder* | THT | `GND, VCC, SCL, SDA` |
| `J3` | Output Terminal | Screw Terminal `1×2P 5.08 mm` (THT) | THT | *Hand-solder* | THT | `VOUT+`, `GND` |
| `J4` | Debug / Flash Header | Header `1×4P 2.54 mm` (`USB` / `UART`) | THT | *DNP / Hand-solder* | THT | Flashing awal & serial monitor |

---

## 3. Ringkasan Strategi Biaya PCBA
- **Komponen Extended (`~6` jenis)**: `CH224K`, `SY8303AIC`, `INA226AIDGSR`, `ESP32-C3-MINI-1-N4`, `AO4407A`, dan `20 mΩ 2512` shunt. Keenam komponen ini adalah *core functional parts* yang tidak memiliki padanan di kategori Basic.
- **Komponen Basic**: Seluruh resistor, kapasitor, transistor `MMBT3904`, dioda (`SMBJ24A`, `SS34`, `BZT52C10`, `BAT54`), induktor, dan tombol taktil menggunakan **JLCPCB Basic Parts** (`$0` *feeder setup fee*).
- **Komponen THT (`J2`, `J3`, `J4`)**: Disolder manual agar biaya *Economic PCBA* tetap minimal (1-sided SMD reflow di `F.Cu`).

---

## Checklist Review — File 02
- [ ] Pemilihan `INA226` + `SY8303AIC (40V)` + `AO4407A` + `ESP32-C3-MINI-1-N4` sudah disetujui.
- [ ] Jumlah komponen Extended (`~6` part) dan rencana *hand-solder* THT (`OLED`, `Terminal 5.08 mm`) sesuai anggaran.
- [ ] Siap memverifikasi nomor LCSC spesifik untuk pasif (`Verify Basic`) saat pembuatan schematic/BOM Phase 3.
