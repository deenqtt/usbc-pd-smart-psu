# 01 — Tujuan, Arsitektur Sistem & Safety (Rev-B Pra-PCB)

## 1. Tujuan Proyek & Klarifikasi Produk
Membangun **Programmable USB-C PD Power Supply** seukuran kartu nama (**85 × 54 mm**) yang mengubah charger atau powerbank **USB-C Power Delivery (PD)** standar menjadi sumber tegangan profil tetap (`5 / 9 / 12 / 15 / 20 V`) yang aman, terukur, dan dilengkapi **e-Fuse Overcurrent Cutoff (`OCP LIMIT`)**.

> **Klarifikasi Fungsi**:
> - Alat ini **bukan** *bench supply* dengan regulasi tegangan kontinu atau *constant-current (CC) regulator*.
> - Fitur batas arus (`100 mA – 3.0 A`) bekerja sebagai **overcurrent cutoff / trip threshold** (memutus output penuh dan masuk status `TRIPPED_LATCHED`), bukan menurunkan tegangan untuk menjaga arus konstan.
> - **Daya Sumber Aktual**: Profil `20 V / 3 A` (`60 W`) hanya tersedia jika **charger PD dan kabel** benar-benar menawarkan kontrak tersebut (contoh: charger 45 W bisa saja hanya menawarkan `20 V / 2.25 A`, dan profil `5 V / 3 A` maksimum teoritis `15 W`).

### Target Spesifikasi (Rev-B)
| Parameter | Target | Catatan |
| :--- | :--- | :--- |
| **Input** | USB-C **PD-Only** (`5 / 9 / 12 / 15 / 20 V`) | Maksimum `3.0 A` kontinu (tergantung kontrak charger & kabel) |
| **Monitoring** | Tegangan (`V`), Arus (`mA/A`), Daya (`W`) | High-side sensing via `INA226` (`0–36 V` op / `40 V` abs max) |
| **Proteksi e-Fuse** | `OCP LIMIT` (`100 mA – 3.0 A`) + jalur `ALERT` | Default **Output OFF** saat boot; waktu trip aktual wajib diuji pada prototipe |
| **Reverse-Current** | **Back-to-Back P-MOSFET** (`Q1, Q2`) | Memblokir arus balik saat Output **OFF** atau USB-C dicabut (**dilarang** menyambung sumber aktif saat Output **ON**) |
| **Display & Kontrol** | OLED 0.96" I2C (`SSD1306`) + 3× Tombol | `VOLT`, `OCP`, `ON/OFF` |
| **Dimensi & Perakitan** | `85.0 × 54.0 mm`, 2-Layer FR-4 `1.6 mm` | Semua **komponen SMD utama di Top (`F.Cu`)**; konektor/header THT (`J2, J3, J4`) di-*hand-solder* |

---

## 2. Diagram Blok Sistem (Rev-B — PD-Only)

> **Keputusan P0-01 (`CH224K` Pin 8 & `DP/DM`)**: Desain Rev-B dikunci sebagai **USB-C PD-Only**. Jalur `DP/DM` pada konektor USB-C `J1` **tidak dihubungkan** ke `CH224K`, dan pin `DP` + `DM` pada sisi `CH224K` **disatukan** sesuai manual resmi WCH untuk mode PD-only sehingga Pin 8 (`VBUS`) aman dibiarkan **NC** (tidak menerima `20 V` yang melebihi batas abs max `13.5 V`).

```mermaid
flowchart LR
    USBC["USB-C PD-Only Input (DP/DM J1 NC)"] --> TVS["TVS SMBJ22A (22V, Vc=35.5V)"]
    TVS --> SHUNT["Shunt 20 mOhm (2512 1W)"]
    SHUNT --> FET["Back-to-Back P-MOSFET Q1+Q2 (2x DMP6023LE, -60V)"]
    FET --> FLY["Flyback SS34 + C_OUT lokal 1.1uF"]
    FLY --> VOUT["Output Terminal (5.08mm)"]

    TVS --> CH224K["CH224K PD-Only (DP=DM, Pin 8 NC)"]
    TVS --> BUCK["Buck TPS54260DGQ (3.5-60V -> 3.3V)"]
    BUCK --> LOGIC["3V3_LOGIC Rail"]

    SHUNT -. "Kelvin IN+ / IN-" .-> INA["INA226 (I2C + ALERT)"]
    LOGIC --> MCU["ESP32-C3-WROOM-02-N4"]
    LOGIC --> OLED["OLED 0.96 I2C"]
    LOGIC --> INA

    MCU <-->|"I2C (GPIO6/7)"| INA
    MCU -->|"I2C (GPIO6/7)"| OLED
    MCU -->|"CFG1/2/3 (GPIO0/1/3)"| CH224K
    CH224K -->|"PG (GPIO4)"| MCU
    BTNS["3x Tombol (GPIO20/21/9)"] --> MCU

    MCU -->|"LOAD_EN -> 4.7k (GPIO5)"| NPN["Q3 MMBT3904 (4.7k/10k divider) + Zener 10V"]
    INA -->|"ALERT Latch"| BAT54["Schottky BAT54 -> NODE_TRIP"]
    BAT54 --> NPN
    INA -->|"IRQ (GPIO10)"| MCU
    NPN -->|"Gate Control"| FET
```

---

## 3. Filosofi Safety (*Defense-in-Depth*)

1. **Safe 5 V Boot (`CH224K`)**: `CH224K_VDD` adalah rail internal *shunt-regulated* **`~3.3 V`** (maks `3.6 V`, aman untuk GPIO `ESP32-C3`). Pin `CFG1` di-*pull-up* (`10 kΩ`) ke `CH224K_VDD (~3.3 V)` agar saat MCU *reset* (`Hi-Z`), `CH224K` meminta **profil PD 5 V** (bukan default 20 V saat floating).
2. **Safe Output OFF saat Boot**: Basis `Q3` (`MMBT3904`) diberi *pull-down* `10 kΩ` ke `GND` agar `Q1 & Q2` tetap **OFF** selama power-up, reset, atau brown-out.
3. **Koordinasi Surge Input**: `SMBJ22A` (`V_RWM = 22.0 V`, `V_C(max) = 35.5 V` @ `16.9 A`). `TPS54260DGQ` (`60 V`), `DMP6023LE-13` (`60 V`), dan kapasitor input (`50 V`) memiliki margin besar, sedangkan **`INA226`** (`36 V` op / `40 V` abs max) hanya memiliki margin **`+0.5 V`** terhadap batas operasi `36 V` pada kondisi pulsa uji tersebut — wajib diverifikasi lebih lanjut saat *surge review*.
4. **Hardware `ALERT` Path (Dominan atas `GPIO5 = HIGH`, dengan Batasnya)**: Pin open-drain `ALERT` pada `INA226` menarik `NODE_TRIP` melalui `BAT54`, lalu pembagi **`4.7 kΩ / 10 kΩ`** menjepit basis `Q3` ke `≤ 0.51 V` (`< V_BE 0.65 V`) meski `GPIO5` tertinggal `HIGH` (`3.3 V`). Namun proteksi ini **bergantung pada berfungsinya `INA226` dan jalur `ALERT`** (bukan proteksi analog independen).
5. **Batas Sumber Eksternal pada `VOUT`**: Pasangan `Q1 + Q2` *Common-Source* memblokir arus balik saat Output **OFF** atau USB-C dicabut. Saat Output **ON**, kanal MOSFET menghantar dua arah; menghubungkan baterai atau sumber aktif ke `VOUT` **dilarang** (kontrol administratif + label peringatan pada PCB).

---

## 4. Analisis Kegagalan (FMEA — Rev-B)

Keterangan status: **Direncanakan** (konsep mitigasi ada), **Terverifikasi analitis** (hitungan/datasheet cocok), **Belum diverifikasi** (butuh uji prototipe/skematik), **Limitasi Desain** (tidak dicegah secara elektrikal).

| Skenario Kegagalan | Risiko Jika Tanpa Proteksi | Mitigasi Desain (Rev-B) | Status |
| :--- | :--- | :--- | :--- |
| **Hard short di `VOUT` pada 20 V** | Trace terbakar, DUT rusak | `INA226` (`SOL`) → `ALERT` → `BAT54` → `Q3` OFF → `Q1/Q2` OFF. Energi kapasitor lokal `C_OUT` (`1.1 µF`) hanya `0.22 mJ`, namun **energi total tetap mencakup sumber PD, cap input, & kabel selama waktu trip** | Belum diverifikasi (uji prototipe) |
| **MCU *hang/freeze* saat `OUTPUT ON`** | e-Fuse polling gagal memutus | `INA226` `ALERT` ter-*latch* memutus `Q3` tanpa CPU (selama `INA226` & jalur `ALERT` normal) | Belum diverifikasi (uji prototipe) |
| **Kegagalan `INA226` (hilang daya / rusak / `ALERT` putus)** | `ALERT` tidak memutus `Q3` saat *overcurrent* | Firmware cek I2C saat boot & operasi (set `LOAD_EN = LOW` jika error). **Tidak ada proteksi arus analog independen** di luar `INA226` | Limitasi Desain |
| **MCU *reset* / GPIO *floating* saat colok USB-C** | `CH224K` default 20 V; MOSFET tidak sengaja ON | `CFG1` pull-up `10 kΩ` ke `CH224K_VDD (~3.3 V)` (5 V); basis `Q3` pull-down `10 kΩ` (OFF) | Terverifikasi analitis |
| **`GPIO9` (`ON/OFF`) ditahan saat power-up/reset** | `ESP32-C3` masuk mode Download/Bootloader | Didokumentasikan sebagai fitur flashing; basis `Q3` tetap `LOW` (Output tetap aman OFF) | Terverifikasi analitis |
| **Lonjakan tegangan transien / PD transition** | Buck atau MOSFET tembus | `SMBJ22A` (`V_C=35.5 V`) + `TPS54260DGQ` (`60 V`) + `DMP6023LE` (`60 V`) + Caps `50 V`; **margin `INA226` (`36 V` op) hanya `+0.5 V`** | Belum diverifikasi (review surge) |
| **Sumber eksternal di `VOUT` saat Output OFF / USB dicabut** | Arus balik lewat *body diode* ke `VBUS_PD` | **Back-to-Back `Q1+Q2` Common-Source**: *body diode* saling memblokir saat OFF | Direncanakan (cek footprint/orientasi) |
| **Sumber eksternal lebih tinggi di `VOUT` saat Output ON** | Kedua kanal MOSFET aktif menghantar dua arah | **Dilarang keras** (bukan *battery charger*); wajib diberi label peringatan pada PCB & panduan | Limitasi Desain |
| **Charger tidak mendukung profil tegangan target** | Tegangan aktual meleset dari target | MCU cek `PG == LOW` + `V_BUS` `INA226` (rentang ketat per profil); fallback ke `5 V` + output tetap OFF | Direncanakan |
| **Beban induktif diputus mendadak** | Lonjakan negatif merusak MOSFET | Dioda Schottky `SS34` (`40 V / 3 A`) *reverse-biased* across `VOUT–GND` (khusus clamp negatif; bukan proteksi semua jenis transien) | Direncanakan |
