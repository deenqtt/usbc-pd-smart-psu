# 01 — Tujuan, Arsitektur Sistem & Safety (Rev-B Pra-PCB)

## 1. Tujuan Proyek & Klarifikasi Produk
Membangun **Programmable USB-C PD Power Supply** seukuran kartu nama (**85 × 54 mm**) yang mengubah charger atau powerbank **USB-C Power Delivery (PD)** standar (45–100 W) menjadi sumber tegangan profil tetap (`5 / 9 / 12 / 15 / 20 V`) yang aman, terukur, dan dilengkapi **e-Fuse Overcurrent Cutoff (`OCP LIMIT`)**.

> **Klarifikasi Fungsi**: Alat ini **bukan** *bench supply* dengan regulasi tegangan kontinu atau *constant-current (CC) regulator*. Tegangan mengikuti profil PD yang dipilih, dan fitur batas arus (`100 mA – 3.0 A`) bekerja sebagai **overcurrent cutoff / trip threshold** (memutus output penuh dan masuk status `TRIPPED_LATCHED` saat batas terlampaui).

### Target Spesifikasi (Rev-B)
| Parameter | Target | Catatan |
| :--- | :--- | :--- |
| **Input** | USB-C PD (`5 V / 9 V / 12 V / 15 V / 20 V`) | Maksimum `3.0 A` kontinu (maks teoritis `60 W` @ `20 V`, `15 W` @ `5 V`) |
| **Monitoring** | Tegangan (`V`), Arus (`mA/A`), Daya (`W`) | High-side sensing via `INA226` (`36 V` op / `40 V` abs max) |
| **Proteksi e-Fuse** | `OCP LIMIT` (`100 mA – 3.0 A`) + **Hardware Fast-Trip** | Default **Output OFF** saat boot; total trip `~0.35–0.50 ms` |
| **Reverse-Current** | **Back-to-Back P-MOSFET** (`Q1, Q2`) | Memblokir arus balik saat Output **OFF** atau USB-C dicabut |
| **Display & Kontrol** | OLED 0.96" I2C (`SSD1306`) + 3× Tombol | `VOLT`, `OCP`, `ON/OFF` |
| **Dimensi PCB** | `85.0 × 54.0 mm`, 2-Layer FR-4 `1.6 mm` | Semua komponen SMD di Top (`F.Cu`) |

---

## 2. Diagram Blok Sistem (Rev-B)

```mermaid
flowchart LR
    USBC["USB-C PD Input (5-20V, max 3A)"] --> TVS["TVS SMBJ22A (22V, Vc=35.5V)"]
    TVS --> SHUNT["Shunt 20 mOhm (2512 1W)"]
    SHUNT --> FET["Back-to-Back P-MOSFET Q1+Q2 (2x DMP6023LE, -60V)"]
    FET --> FLY["Flyback SS34 + C_OUT minimal"]
    FLY --> VOUT["Output Terminal (5.08mm)"]

    TVS --> CH224K["CH224K PD Sink (Pin 8 NC)"]
    TVS --> BUCK["Buck SCT2632STER (4.5-60V -> 3.3V)"]
    BUCK --> LOGIC["3V3_LOGIC Rail"]

    SHUNT -. "Kelvin IN+ / IN-" .-> INA["INA226 (I2C + ALERT)"]
    LOGIC --> MCU["ESP32-C3-MINI-1-N4"]
    LOGIC --> OLED["OLED 0.96 I2C"]
    LOGIC --> INA

    MCU <-->|"I2C (GPIO6/7)"| INA
    MCU -->|"I2C (GPIO6/7)"| OLED
    MCU -->|"CFG1/2/3 (GPIO0/1/3)"| CH224K
    CH224K -->|"PG (GPIO4)"| MCU
    BTNS["3x Tombol (GPIO20/21/9)"] --> MCU

    MCU -->|"LOAD_EN 1k (GPIO5)"| NPN["Q3 MMBT3904 + Zener 10V"]
    INA -->|"ALERT Latch (Fast-Trip)"| BAT54["Schottky BAT54"]
    BAT54 --> NPN
    INA -->|"IRQ (GPIO10)"| MCU
    NPN -->|"Gate Control"| FET
```

---

## 3. Filosofi Safety (*Defense-in-Depth*)

1. **Safe 5 V Boot (`CH224K`)**: Pin `CFG1` di-*pull-up* (`10 kΩ`) ke `CH224K_VDD` (`~3.3 V`). Saat MCU *reset* (`Hi-Z`), `CFG1 = HIGH` memaksa `CH224K` meminta **5 V** (bukan default 20 V saat floating).
2. **Safe Output OFF saat Boot**: Basis `Q3` (`MMBT3904`) diberi *pull-down* `100 kΩ` ke `GND` agar `Q1 & Q2` selalu **OFF** saat power-up, reset, atau brown-out.
3. **Koordinasi Surge Input (`SMBJ22A` + Komponen `40–60 V`)**:
   - `SMBJ22A` (`V_RWM = 22.0 V`, `V_C(max) = 35.5 V` @ `16.9 A`).
   - Seluruh node di `VBUS_PD` memiliki rating di atas `35.5 V`: `SCT2632STER` (**`60 V`**), `DMP6023LE-13` (**`60 V`**), kapasitor input (**`50 V`**), `INA226` (**`40 V` abs max**), dan `CH224K` Pin 8 (`VBUS`) dibiarkan **NC** (karena rating abs max pin 8 hanya `13.5 V`, sedangkan `VDD` disuplai lewat dropper `1.02 kΩ`).
4. **Hardware-Enforced e-Fuse Fast-Trip (`INA226` `ALERT` → `BAT54` → `Q3`)**: Pin open-drain `ALERT` menarik basis `Q3` ke `~0.40 V` (`< V_BE 0.65 V`) tanpa menunggu MCU.
5. **Proteksi Arus Balik (`Back-to-Back Q1 + Q2`)**: Dua P-MOSFET dipasang *Common-Source* sehingga *body diode* saling berhadapan — memblokir arus balik dari baterai/kapasitor di `VOUT` saat Output **OFF** atau USB-C dicabut.

---

## 4. Analisis Kegagalan (FMEA — Rev-B)

| Skenario Kegagalan | Risiko Jika Tanpa Proteksi | Mitigasi Desain (Rev-B) | Status |
| :--- | :--- | :--- | :--- |
| **Hard short di `VOUT` pada 20 V** | Trace terbakar, DUT rusak parah | `INA226` (`VBUSCT=140 µs, VSHCT=140 µs`) → `ALERT` → `BAT54` → `Q3` OFF → `Q1/Q2` OFF (`~0.35–0.50 ms`), `C_OUT` minimal (`0.22 mJ`) | Terproteksi Hardware |
| **MCU *hang/freeze* saat `OUTPUT ON`** | e-Fuse polling gagal memutus arus | `INA226` `ALERT` ter-*latch* secara hardware memutus `Q3` tanpa CPU | Terproteksi Hardware |
| **MCU *reset* / GPIO *floating* saat colok USB-C** | `CH224K` default 20 V; MOSFET tidak sengaja ON | `CFG1` pull-up `10 kΩ` (paksa 5 V); basis `Q3` pull-down `100 kΩ` (paksa OFF) | Terproteksi Hardware |
| **Lonjakan tegangan transien / PD transition** | Buck `28–40 V` atau MOSFET `30 V` tembus | `SMBJ22A` (`V_C=35.5 V`) + `SCT2632` (`60 V`) + `DMP6023LE` (`60 V`) + Caps `50 V` + `INA226` (`40 V` abs) | Terproteksi Hardware |
| **Sumber eksternal / baterai di `VOUT` saat Output OFF / USB dicabut** | Arus balik mengalir lewat *body diode* ke `VBUS_PD` | **Back-to-Back `Q1+Q2` Common-Source**: kedua *body diode* saling memblokir saat OFF | Terproteksi saat OFF |
| **Sumber eksternal lebih tinggi terhubung saat Output ON** | Kedua kanal MOSFET aktif menghantar dua arah | **Limitasi Rev-B**: Tidak memblokir arus balik saat `OUTPUT ON` (bukan *battery charger*; diberi label peringatan) | Didokumentasikan |
| **Charger tidak mendukung profil tegangan target** | Tegangan aktual lebih rendah dari target | MCU cek `PG == LOW` + `V_BUS` `INA226`; jika meleset, output tetap OFF & tampil `PD FAIL` | Terproteksi Firmware |
| **Beban induktif diputus mendadak** | Lonjakan negatif merusak MOSFET | Dioda Schottky `SS34` (`40 V / 3 A`) *reverse-biased* across `VOUT–GND` | Terproteksi Hardware |
