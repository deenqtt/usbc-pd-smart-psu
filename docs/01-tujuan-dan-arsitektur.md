# 01 — Tujuan, Arsitektur Sistem & Safety (FMEA)

## 1. Tujuan Proyek
Membangun **Mini Smart Bench Power Supply** seukuran kartu nama (**85 × 54 mm**) yang mengubah charger atau powerbank **USB-C Power Delivery (PD)** standar (45–100 W) menjadi sumber tegangan laboratorium yang aman, terukur, dan hemat biaya (**JLCPCB Basic-Part-First**).

### Target Spesifikasi (Rev-A)
| Parameter | Target | Catatan |
| :--- | :--- | :--- |
| **Input** | USB-C PD (`5 V / 9 V / 12 V / 15 V / 20 V`) | Maksimum `3.0 A` kontinu |
| **Monitoring** | Tegangan (`V`), Arus (`mA/A`), Daya (`W`) | High-side sensing via `INA226` (36 V) |
| **Proteksi e-Fuse** | Limit `100 mA – 3.0 A` + **Hardware Fast-Trip** | Default **Output OFF** saat dicolok |
| **Display & Kontrol** | OLED 0.96" I2C (`SSD1306`) + 3× Tombol | `VOLT`, `LIMIT`, `ON/OFF` |
| **Dimensi PCB** | `85.0 × 54.0 mm`, 2-Layer FR-4 `1.6 mm` | Semua komponen SMD di Top (`F.Cu`) |

### Contoh Penggunaan Nyata
1. **Safe Bring-Up PCB Baru**: Set `12 V` dengan limit `150 mA` sebelum menyalakan PCB yang baru disolder. Jika terjadi *short*, e-Fuse memutus arus dalam hitungan mikrodetik sebelum komponen terbakar.
2. **Power Profiling IoT**: Mengukur konsumsi arus `deep sleep` vs `Wi-Fi TX` secara real-time.
3. **Bench Supply Portabel**: Menyalakan modul 12 V / 20 V (relay, motor kecil, router) dari powerbank USB-C PD.

---

## 2. Diagram Blok Sistem

```mermaid
flowchart LR
    USBC["USB-C PD Input (5-20V, max 3A)"] --> TVS["TVS SMBJ24A (24V)"]
    TVS --> SHUNT["Shunt 20 mOhm (2512 1W)"]
    SHUNT --> FET["P-MOSFET AO4407A (-30V, -12A)"]
    FET --> FLY["Flyback SS34 + C_OUT minimal"]
    FLY --> VOUT["Output Terminal (5.08mm)"]

    TVS --> CH224K["CH224K PD Sink (CFG1/2/3)"]
    TVS --> BUCK["Buck SY8303AIC (4.5-40V -> 3.3V)"]
    BUCK --> LOGIC["3V3_LOGIC Rail"]

    SHUNT -. "Kelvin IN+ / IN-" .-> INA["INA226 (I2C + ALERT)"]
    LOGIC --> MCU["ESP32-C3-MINI-1-N4"]
    LOGIC --> OLED["OLED 0.96 I2C"]
    LOGIC --> INA

    MCU <-->|"I2C (GPIO6/7)"| INA
    MCU -->|"I2C (GPIO6/7)"| OLED
    MCU -->|"CFG1/2/3 (GPIO0/1/3)"| CH224K
    CH224K -->|"PG (GPIO4)"| MCU
    BTNS["3x Tombol (GPIO2/8/9)"] --> MCU

    MCU -->|"LOAD_EN 1k (GPIO5)"| NPN["MMBT3904 + Zener 10V"]
    INA -->|"ALERT Latch (Fast-Trip)"| BAT54["Schottky BAT54"]
    BAT54 --> NPN
    INA -->|"IRQ (GPIO10)"| MCU
    NPN -->|"Gate Control"| FET
```

---

## 3. Filosofi Safety (*Defense-in-Depth*)

1. **Safe 5 V Boot (`CH224K`)**: Pin `CFG1` di-*pull-up* (`10 kΩ`) ke `CH224K_VDD` (`~3.3 V`). Jika `CFG1` dibiarkan *floating* saat MCU *reset* (`Hi-Z`), `CH224K` justru meminta **20 V** secara default. Pull-up menjamin boot selalu di **5 V**.
2. **Safe Output OFF saat Boot**: Basis `MMBT3904` diberi *pull-down* `100 kΩ` ke `GND` agar P-MOSFET (`AO4407A`) selalu **OFF** selama MCU reset atau *brown-out*.
3. **Koordinasi Surge Input**: `SMBJ24A` memiliki tegangan *clamping* maksimum `38.9 V`. Buck converter **`SY8303AIC`** dipilih karena rating inputnya **`40 V`** (`V_C(max) < V_IN(max)`).
4. **Hardware-Enforced e-Fuse Fast-Trip**: Pin open-drain `ALERT` pada `INA226` tidak hanya mengirim *interrupt* ke `ESP32-C3`, tetapi juga langsung menarik basis `MMBT3904` ke bawah ambang `0.65 V` melalui dioda Schottky `BAT54`. Jika *firmware* hang, proteksi *overcurrent* tetap bekerja di level hardware.
5. **Energi Pelepasan Output Minimal**: Kapasitor di `VOUT` dijaga kecil (`100 nF + 1 µF`) agar energi yang dilepas ke DUT saat *short* tetap sangat kecil.

---

## 4. Analisis Kegagalan (FMEA — Failure Mode & Effects Analysis)

| Skenario Kegagalan | Risiko Jika Tanpa Proteksi | Mitigasi Desain (Rev-A) | Status |
| :--- | :--- | :--- | :--- |
| **Hard short di `VOUT` pada 20 V** | Trace terbakar, charger PD *drop*, DUT rusak parah | `INA226` deteksi dalam `140 µs` → `ALERT` aktif → `BAT54` memutus `MMBT3904` → `AO4407A` OFF (`τ ≈ 48 µs`), `C_OUT` minimal (`0.2 mJ`) | Terproteksi Hardware |
| **MCU *hang/freeze* saat `OUTPUT ON`** | e-Fuse berbasis polling gagal memutus arus saat *short* | `INA226` `ALERT` ter-*latch* secara hardware memutus `MMBT3904` tanpa perlu intervensi CPU | Terproteksi Hardware |
| **MCU *reset* / GPIO *floating* saat colok USB-C** | `CH224K` default ke 20 V; P-MOSFET tidak sengaja ON | `CFG1` pull-up `10 kΩ` (paksa 5 V); basis `MMBT3904` pull-down `100 kΩ` (paksa OFF) | Terproteksi Hardware |
| **Charger tidak mendukung tegangan yang diminta (mis. 20 V)** | Tegangan aktual tetap 5 V / 9 V sementara user mengira 20 V | MCU membaca `PG` + tegangan aktual `INA226` `V_BUS`; jika tidak cocok dalam timeout, output tetap OFF & tampilkan `PD FAIL` | Terproteksi Firmware |
| **Beban induktif (relay/motor) diputus mendadak** | Lonjakan negatif merusak P-MOSFET (`V_DS`) | Dioda Schottky `SS34` (`40 V / 3 A`) dipasang *reverse-biased* across `VOUT–GND` | Terproteksi Hardware |
| **Lonjakan tegangan saat perpindahan profil PD (5 V → 20 V)** | IC logic/buck rusak oleh *overshoot* kabel | `SMBJ24A` (`V_C(max) = 38.9 V`) + buck `SY8303AIC` rating `40 V` + kapasitor input `50 V` | Terproteksi Hardware |
| **Baterai/sumber aktif terhubung ke `VOUT` saat USB-C dicabut** | Arus mengalir balik ke `VBUS_PD` melalui *body diode* `AO4407A` | **Limitasi Rev-A**: Single P-MOSFET tidak memblokir arus balik. Dokumentasikan peringatan penggunaan (Rev-B bisa memakai *back-to-back* P-MOSFET) | Catatan Rev-A |

---

## Checklist Review — File 01
- [ ] Spesifikasi target (`5–20 V`, `3 A`, `85 × 54 mm`) sesuai kebutuhan.
- [ ] Topologi single P-MOSFET pada Rev-A (tanpa proteksi *reverse battery back-feed*) dapat diterima, atau perlu diubah ke *back-to-back* P-MOSFET.
- [ ] Seluruh skenario FMEA sudah memadai sebelum lanjut ke pemilihan komponen.
