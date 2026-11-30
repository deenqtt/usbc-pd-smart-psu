# Phase 2 — Engineering Calculations, Safety Logic & Locked BOM (Rev-A)

Dokumen ini mengunci arsitektur perangkat keras, perhitungan matematis (daya, termal, pembagi tegangan, resolusi ADC, lebar trace), logika proteksi (*defense-in-depth*), pemetaan pin MCU, dan **Bill of Materials (BOM)** untuk **USB-C PD Mini Smart Power Supply (Rev-A)**.

---

## 1. Filosofi Safety & Proteksi (*Defense-in-Depth*)

Karena alat ini berfungsi sebagai **bench power supply untuk *safe bring-up*** (dengan input hingga `20 V / 3 A`), kegagalan pada satu lapisan (misalnya *firmware hang* atau GPIO *floating* saat *boot*) tidak boleh menyebabkan tegangan berlebih atau arus pendek merusak DUT (*Device Under Test*) maupun board itu sendiri.

1. **Safe 5 V Boot pada `CH224K`**:
   - Pada `CH224K`, pin `CFG1` yang dibiarkan *floating* (seperti kondisi pin MCU saat *reset* / Hi-Z) akan meminta **20 V** secara default.
   - **Solusi**: Pin `CFG1` diberi resistor *pull-up* **`10 kΩ`** ke **`CH224K_VDD`** (`~3.3 V`). Saat MCU belum aktif (`GPIO0` Hi-Z), `CFG1 = HIGH` memaksa `CH224K` menegosiasikan **5 V** saja.
2. **Safe Output OFF saat Boot**:
   - Basis driver NPN `MMBT3904` (`LOAD_EN`) diberi resistor *pull-down* **`100 kΩ`** ke `GND`.
   - Saat MCU *reset* atau *brown-out*, `MMBT3904` dipastikan **OFF** → Gate P-MOSFET ditarik ke `VBUS_PD` oleh `R_GS (22 kΩ)` → **Output `VOUT` dipastikan mati (`0 V`)**.
3. **Koordinasi Surge Input (`SMBJ24A` + Buck 40 V)**:
   - Proteksi input menggunakan TVS unidirectional **`SMBJ24A`** (`V_RWM = 24 V`, `V_BR ≈ 26.7 V`, `V_C(max) = 38.9 V` @ `I_PP`).
   - Karena tegangan *clamping* maksimum `SMBJ24A` mencapai **`38.9 V`**, regulator buck **`3V3_LOGIC`** wajib memiliki rating input **≥ 40 V** agar **`V_C(max) < V_IN(max)`**.
   - **Pilihan**: **`SY8303AIC`** (`4.5–40 V`, `3 A`).
     - *Mengapa bukan `TPS54302` (`4.5–28 V`)?* Rating 28 V terlalu dekat dengan `V_BR` TVS saat transisi PD 20 V atau *hot-plug* induktif.
     - *Mengapa bukan `XL1509-5.0` + LDO `AMS1117-3.3`?* Saat `VBUS_PD = 5 V` (atau `4.75 V` di ujung kabel), `XL1509-5.0` tidak punya cukup *headroom* untuk mempertahankan output `5.0 V` bagi LDO.
4. **Hardware-Enforced e-Fuse Fast-Trip (`INA226` `ALERT` → `MMBT3904`)**:
   - `INA226` dikonfigurasi dalam mode *latched overcurrent alert* (waktu konversi minimum **`140 µs`**) pada pin open-drain **`ALERT`** (`pull-up 10 kΩ` ke `3V3_LOGIC`).
   - Pin `ALERT` dihubungkan ke **`ESP32-C3` `GPIO10`** (interrupt) **DAN** langsung ke basis `MMBT3904` melalui dioda Schottky **`BAT54`** (katoda ke `ALERT`, anoda ke basis `MMBT3904`).
   - Ketika arus melebihi batas yang diprogram, `INA226` menarik `ALERT` ke `GND` (`≈ 0.1 V`). Dioda `BAT54` (`V_F ≈ 0.3 V`) menjepit basis `MMBT3904` di **`≈ 0.4 V`** — jauh di bawah ambang konduksi **`V_BE ≈ 0.65 V`** — sehingga **P-MOSFET langsung mati secara hardware dalam hitungan mikrodetik**, bahkan jika *firmware* MCU sedang macet.
   - *Catatan*: `GPIO5` (`LOAD_EN`) dihubungkan ke basis `MMBT3904` melalui resistor seri **`1 kΩ`** agar saat `ALERT` menarik basis ke `0.4 V`, arus dari `GPIO5` (`3.3 V`) terbatasi aman (`~2.9 mA`).
5. **Kapasitansi Output Minimal & Dioda Flyback**:
   - Kapasitor pada rail `VOUT` (setelah P-MOSFET) dijaga minimal (**`100 nF + 1 µF` `50 V`**) untuk menekan energi pelepasan sesaat (`E = ½ C V²`) ke DUT yang *short*.
   - Dioda Schottky **`SS34`** (`40 V / 3 A`, JLCPCB Basic `C8678`) dipasang *reverse-biased* across `VOUT–GND` untuk meredam *inductive kickback* saat beban induktif (relay/motor) diputus mendadak oleh e-Fuse.
6. **Catatan Reverse-Current / Back-Feed (Rev-A vs Rev-B)**:
   - P-MOSFET tunggal (`AO4407A`) memiliki *body diode* dari Drain (`VOUT`) ke Source (`VBUS_PD`). Jika pengguna menghubungkan baterai/sumber tegangan aktif ke terminal `VOUT` saat kabel USB-C dicabut, arus dapat mengalir balik melalui *body diode* ke `VBUS_PD`.
   - Untuk Rev-A (bench PSU standar ke beban pasif/PCB baru), topologi single P-MOSFET dipilih untuk menjaga rugi konduksi (`R_DS(on)`) dan biaya tetap rendah. Jika Rev-B memerlukan proteksi *back-feed* baterai, dapat ditambahkan P-MOSFET kedua *back-to-back* (*common-source*).

---

## 2. Perhitungan Elektrikal & Termal (*Math*)

### 2.1 Resistor Dropper `VDD` pada `CH224K`
- `CH224K` menggunakan regulator shunt internal pada pin `VDD` (`~3.3 V`) yang disuplai dari `VBUS_PD` melalui resistor seri `1 kΩ`.
- Pada kasus terburuk `VBUS_PD = 20 V`:
  $$I_{\text{drop}} = \frac{20\text{ V} - 3.3\text{ V}}{1000\ \Omega} = 16.7\text{ mA}$$
  $$P_{\text{total}} = I_{\text{drop}}^2 \times 1000\ \Omega = (0.0167)^2 \times 1000 = 0.279\text{ W}$$
- **Risiko**: Satu resistor `0603` (`0.1 W`) akan *overheat* dan terbakar.
- **Desain Final**: Gunakan **2× `510 Ω` `1206` (`0.25 W`) dirangkai seri** (`R_total = 1020 Ω`) — daya per resistor menjadi **`0.137 W`** (55% dari rating `0.25 W`, margin termal aman).

### 2.2 High-Side Current Shunt (`R_shunt`) & Kalibrasi `INA226`
- Dipilih **`R_shunt = 20 mΩ` (`0.02 Ω`), toleransi 1%, paket `2512` (`1 W`)**.
- **Tegangan Shunt pada Arus Maksimal (`3.0 A`)**:
  $$V_{\text{shunt, 3A}} = 3.0\text{ A} \times 0.02\ \Omega = 60.0\text{ mV}$$
  ($73\%$ dari rentang penuh `INA226` sebesar `±81.92 mV`).
- **Batas Saturasi ADC (`INA226` Full-Scale `81.92 mV`)**:
  $$I_{\text{max, ADC}} = \frac{81.92\text{ mV}}{0.02\ \Omega} = 4.096\text{ A}$$
  Memberikan *headroom* di atas `3.0 A` agar lonjakan arus sebelum *trip* e-Fuse tetap terbaca tanpa *clipping*.
- **Resolusi & Register Kalibrasi (`INA226`)**:
  - `Shunt Voltage LSB` = `2.5 µV` → resolusi arus fisik = `2.5 µV / 0.02 Ω = 0.125 mA/LSB`.
  - Dengan memilih `Current_LSB = 0.125 mA/bit` (`0.000125 A`):
    $$\text{CAL} = \frac{0.00512}{\text{Current\_LSB} \times R_{\text{shunt}}} = \frac{0.00512}{0.000125 \times 0.02} = 2048\ (\text{0x0800})$$
- **Disipasi Daya Shunt (`3.0 A`)**:
  $$P_{\text{shunt}} = (3.0\text{ A})^2 \times 0.02\ \Omega = 0.18\text{ W}$$
  Hanya **18%** dari rating `1 W` (`2512`), sehingga kenaikan suhu dan *thermal drift* sangat rendah.

### 2.3 P-MOSFET Load Switch (`AO4407A`) & Gate Clamp Zener
- **Komponen**: **`AO4407A`** (`LCSC C16072`, SOIC-8), `-30 V`, `-12 A`, `V_GS(max) = ±20 V`, `R_DS(on) ≤ 17 mΩ` @ `V_GS = -4.5 V`.
- **Rugi Konduksi pada `3.0 A`**:
  $$P_{\text{FET}} = (3.0\text{ A})^2 \times 0.017\ \Omega = 0.153\text{ W}$$
  Dengan `R_θJA ≈ 75 °C/W` (SOIC-8 pada PCB 2-layer), kenaikan suhu hanya **`ΔT ≈ 11.5 °C`**.
- **Rangkaian Gate Driver (`MMBT3904` + Pembagi + Zener `10 V`)**:
  - `R_GS = 22 kΩ` (antara Source `VBUS_PD` dan Gate).
  - Dioda Zener `10 V` (**`BZT52C10`**, SOD-123): Katoda ke Source (`VBUS_PD`), Anoda ke Gate (menjepit `|V_GS| ≤ 10 V`).
  - `R_G_pull = 2.2 kΩ` (`0805`) antara Gate dan Collector `MMBT3904` (Emitter ke `GND`, `V_CE(sat) ≈ 0.15 V`).
  - **Cek Turn-On pada `VBUS_PD = 4.75 V` (skenario terburuk 5 V)**:
    $$|V_{\text{GS}}| = (4.75\text{ V} - 0.15\text{ V}) \times \frac{22\text{ k}\Omega}{22\text{ k}\Omega + 2.2\text{ k}\Omega} = 4.60 \times 0.909 = 4.18\text{ V}$$
    Cukup untuk mengaktifkan `AO4407A` dengan `R_DS(on)` rendah.
  - **Cek Clamping pada `VBUS_PD = 20.0 V`**:
    - Zener menjepit Gate di `10.0 V` di bawah Source (`|V_GS| = 10.0 V`, aman jauh di bawah `±20 V` maks).
    - Arus tarik kolektor: $I_{\text{pull}} = \frac{20.0 - 10.0 - 0.15}{2200} = 4.48\text{ mA}$.
    - Daya pada `R_G_pull`: $P = (4.48\text{ mA})^2 \times 2200 = 44.2\text{ mW}$ (aman untuk `0805` / `0603`).
    - Daya pada Zener `BZT52C10`: $P_Z \approx 10\text{ V} \times (4.48 - 0.45)\text{ mA} \approx 40.3\text{ mW}$ (aman untuk `500 mW` SOD-123).
  - **Kecepatan Turn-Off**:
    - Dengan `C_iss ≈ 2.2 nF` dan `R_GS = 22 kΩ`: $\tau = 22\text{ k}\Omega \times 2.2\text{ nF} \approx 48\ \mu\text{s}$.

### 2.4 Buck Converter `3.3 V` (`SY8303AIC`)
- **Komponen**: **`SY8303AIC`** (`LCSC C2937216`, TSOT-23-8), `V_IN = 4.5–40 V`, `I_OUT = 3 A`, `f_SW = 500 kHz`, `V_FB = 0.6 V`.
- **Feedback Divider (`V_OUT = 3.3 V`)**:
  - Dipilih resistor **JLCPCB Basic**: **`R1 = 100 kΩ`** (atas, `VOUT` ke `FB`) dan **`R2 = 22 kΩ`** (bawah, `FB` ke `GND`).
  $$V_{\text{OUT}} = 0.6\text{ V} \times \left(1 + \frac{100\text{ k}\Omega}{22\text{ k}\Omega}\right) = 0.6 \times 5.545 = 3.327\text{ V}\ (+0.8\%)$$
  Sangat aman dalam rentang operasi `ESP32-C3` (`3.0–3.6 V`), `INA226`, dan OLED.
- **Duty Cycle pada `V_IN = 4.75 V`**:
  $$D \approx \frac{3.327\text{ V}}{4.75\text{ V}} \approx 70\%$$
- **Induktor & Kapasitor**:
  - Beban `3V3_LOGIC` (`ESP32-C3` puncak Wi-Fi/TX + OLED + pull-up) ≤ `400 mA` rata-rata (`~500 mA` peak).
  - Induktor: **`10 µH`** (`I_sat ≥ 1.5 A`, paket `4×4 mm` atau `5×5 mm`).
  - Input Cap: **`2× 10 µF / 50 V` (`1206` X7R/X5R) + `100 nF / 50 V` (`0603`)** (rating `50 V` wajib agar tahan `VBUS = 20 V` + lonjakan tanpa derating kapasitansi berlebihan).
  - Output Cap: **`2× 22 µF / 16 V` (`0805`) + `100 nF / 16 V` (`0603`)**.

### 2.5 Lebar Trace PCB (IPC-2152, 1 oz Copper, `ΔT = 15–20 °C`)
- Untuk arus kontinu **`3.0 A`** pada layer luar (`F.Cu`, `1 oz = 35 µm`):
  - Lebar minimum teoritis IPC-2152: `~1.3 mm`.
  - **Target Desain PCB**: Trace **`VBUS_PD`** dan **`VOUT`** dibuat minimal **`2.0 mm`** (atau menggunakan *copper polygon pour* lebar) untuk meminimalkan drop tegangan dan pemanasan.
- **Kelvin Connection (`INA226`)**:
  - Trace `IN+` dan `IN-` ditarik sebagai pasangan diferensial rapat langsung dari *inner pad* resistor shunt `2512` menuju pin `IN+`/`IN-` `INA226` (tidak boleh mencabang dari jalur arus utama `3 A`).

---

## 3. Logika Digital, Truth Table & Pin Mapping MCU

### 3.1 Truth Table `CH224K` (Level Configuration Mode)
`CFG2` dan `CFG3` memiliki *internal pull-down* dan batas tegangan input maksimum **`3.7 V`** (cocok langsung dengan `GPIO` `3.3 V` dari `ESP32-C3`).

| Target Tegangan | `CFG1` (`GPIO0`) | `CFG2` (`GPIO1`) | `CFG3` (`GPIO3`) | Keterangan |
| :---: | :---: | :---: | :---: | :--- |
| **5 V** (Default Boot) | `1` (HIGH / Pull-up) | `X` (Don't care) | `X` (Don't care) | Kondisi aman saat MCU *reset* (`Hi-Z`) |
| **9 V** | `0` (LOW) | `0` | `0` | |
| **12 V** | `0` (LOW) | `0` | `1` | |
| **15 V** | `0` (LOW) | `1` | `1` | |
| **20 V** | `0` (LOW) | `1` | `0` | |

### 3.2 Pin Mapping `ESP32-C3-MINI-1-N4` (`LCSC C2838502`)
Pemilihan GPIO menghindari konflik *strapping pin* (`GPIO2`, `GPIO8`, `GPIO9`) saat *boot* dengan hanya menempatkan tombol *active-low* (dengan *pull-up* eksternal `10 kΩ`) pada pin strapping tersebut:

| Pin `ESP32-C3` | Net Name | Fungsi | Catatan Hardware / Safety |
| :--- | :--- | :--- | :--- |
| `GPIO0` | `PD_CFG1` | Output ke `CH224K` `CFG1` | External `10 kΩ` pull-up ke `CH224K_VDD` (safe 5 V boot) |
| `GPIO1` | `PD_CFG2` | Output ke `CH224K` `CFG2` | Max `3.7 V` (3.3 V MCU aman) |
| `GPIO3` | `PD_CFG3` | Output ke `CH224K` `CFG3` | Max `3.7 V` (3.3 V MCU aman) |
| `GPIO4` | `PD_PG` | Input dari `CH224K` `PG` | Open-drain, external `10 kΩ` pull-up ke `3V3_LOGIC` (Active LOW = PD Ready) |
| `GPIO5` | `LOAD_EN` | Output kontrol P-MOSFET | Seri `1 kΩ` ke basis `MMBT3904` + `100 kΩ` pull-down ke `GND` |
| `GPIO6` | `I2C_SDA` | I2C Data (`INA226` + OLED) | External `4.7 kΩ` pull-up ke `3V3_LOGIC` |
| `GPIO7` | `I2C_SCL` | I2C Clock (`INA226` + OLED) | External `4.7 kΩ` pull-up ke `3V3_LOGIC` |
| `GPIO10` | `INA_ALERT` | Interrupt dari `INA226` `ALERT` | External `10 kΩ` pull-up ke `3V3_LOGIC` + `BAT54` ke basis `MMBT3904` |
| `GPIO2` | `BTN_VOLT` | Tombol pilih tegangan | Active-LOW + `10 kΩ` pull-up (`strapping pin` tetap HIGH saat boot) |
| `GPIO8` | `BTN_LIMIT` | Tombol pilih batas arus | Active-LOW + `10 kΩ` pull-up (`strapping pin` tetap HIGH saat boot) |
| `GPIO9` | `BTN_ONOFF` | Tombol Output ON/OFF & Reset | Active-LOW + `10 kΩ` pull-up (tekan saat reset = masuk *Download Mode*) |
| `GPIO18 / 19` | `USB_D- / D+` | Native USB Serial/JTAG | Disediakan pada header debug / *test pads* untuk flashing & log |
| `GPIO20 / 21` | `UART_RX / TX` | UART0 Debug Header | Opsional header 4-pin (`3V3, TX, RX, GND`) |
| `EN` | `CHIP_PU` | Reset MCU | RC delay `10 kΩ` pull-up + `1 µF` ke `GND` |

### 3.3 Firmware State Machine & Interlock
1. **`BOOT_5V_OFF`**: Output OFF, `CFG1=1` (`5 V`), inisialisasi I2C (`INA226` `CAL=2048`, `OLED`).
2. **`STANDBY_OFF`**: User dapat mengganti target tegangan (`5/9/12/15/20 V`) dan limit arus (`100 mA – 3.0 A`).
3. **`PD_NEGOTIATING`**: Setiap perubahan tegangan **wajib** memastikan `LOAD_EN = LOW` (Output OFF) sebelum mengubah `CFG1/2/3`, menunggu `PD_PG` stabil & pembacaan `V_bus` `INA226` sesuai target.
4. **`OUTPUT_ON`**: Program register `Alert Limit` pada `INA226` sesuai batas arus user, aktifkan *latch*, lalu set `LOAD_EN = HIGH`.
5. **`TRIPPED_LATCHED`**: Jika `INA_ALERT` aktif (hardware sudah memutus P-MOSFET), firmware langsung set `LOAD_EN = LOW`, menampilkan **`TRIP / OVERCURRENT`** pada OLED, dan menunggu user menekan `BTN_ONOFF` untuk *clear latch* `INA226` sebelum kembali ke `STANDBY_OFF`.

---

## 4. Locked BOM (Strategi JLCPCB Basic-Part-First)

> **Catatan Verifikasi**: Database lokal JLCPCB di workspace saat ini masih kosong (`0` parts). Nomor LCSC dan status **Basic vs Extended** pada tabel di bawah harus diverifikasi ulang stok dan harganya di JLCPCB/LCSC sesaat sebelum *checkout* PCBA (atau dengan menjalankan `download_jlcpcb_database`).

| Designator | Komponen | Nilai / Spesifikasi | Paket | LCSC Part # | Tier JLCPCB |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `J1` | USB-C Receptacle 16-Pin | SMD Right-Angle, 3 A+ | USB-C-16P | `C2765186` *(atau `C165948` 5A)* | Basic / Low-cost |
| `U1` | USB-C PD Sink IC | WCH `CH224K` | ESSOP-10 | `C970725` | **Extended** |
| `U2` | Buck Converter 3.3 V | `SY8303AIC` (4.5–40 V, 3 A) | TSOT-23-8 | `C2937216` | **Extended** |
| `U3` | Current/Power Monitor | TI `INA226AIDGSR` (36 V) | VSSOP-10 | `C49851` | **Extended** |
| `U4` | MCU Wi-Fi/BLE | `ESP32-C3-MINI-1-N4` (4 MB) | Module SMD | `C2838502` | **Extended** |
| `Q1` | P-Channel MOSFET | `AO4407A` (-30 V, -12 A, 17 mΩ) | SOIC-8 | `C16072` | **Extended** |
| `Q2` | NPN Gate Driver | `MMBT3904` (40 V, 200 mA) | SOT-23 | `C20526` | **Basic** |
| `R_SHUNT` | Shunt Resistor | `20 mΩ` 1% 1 W | `2512` | *Verify LCSC* | **Extended** |
| `D1` | Input TVS Diode | `SMBJ24A` (24 V, 600 W, Unidir) | SMB (DO-214AA) | *Verify Basic* | **Basic** |
| `D2` | Output Flyback Diode | `SS34` (40 V, 3 A Schottky) | SMA | `C8678` | **Basic** |
| `D3` | Gate Clamp Zener | `BZT52C10` (10 V, 500 mW) | SOD-123 | *Verify Basic* | **Basic** |
| `D4` | Fast-Trip Isolation | `BAT54` (30 V, 200 mA Schottky) | SOT-23 | *Verify Basic* | **Basic** |
| `L1` | Buck Inductor | `10 µH` (`I_sat ≥ 1.5 A`) | `4×4` / `5×5 mm` | *Verify Basic* | **Basic** |
| `R1, R2` | `CH224K` VDD Dropper | `2× 510 Ω` (seri = `1.02 kΩ`, 0.25 W) | `1206` | *Verify Basic* | **Basic** |
| `R_FB1, R_FB2` | Buck Feedback Divider | `100 kΩ` & `22 kΩ` (1%) | `0603` | *Verify Basic* | **Basic** |
| `R_GS, R_GP` | Gate Pull-up & Pull | `22 kΩ` (`0603`), `2.2 kΩ` (`0805`) | `0603` / `0805` | *Verify Basic* | **Basic** |
| `R_PU` | Pull-up & Pull-down | `10 kΩ`, `4.7 kΩ`, `1 kΩ`, `100 kΩ` | `0603` | *Verify Basic* | **Basic** |
| `C_IN_BUCK` | Input Buck Caps | `2× 10 µF 50 V` (`1206`) + `100 nF 50 V` (`0603`) | `1206` / `0603` | *Verify Basic* | **Basic** |
| `C_OUT_BUCK` | Output Buck Caps | `2× 22 µF 16 V` (`0805`) + `100 nF 16 V` (`0603`) | `0805` / `0603` | *Verify Basic* | **Basic** |
| `C_MISC` | Decoupling Caps | `1 µF` (`CH224K_VDD`, `EN`), `100 nF 50 V` (`VOUT`) | `0603` | *Verify Basic* | **Basic** |
| `SW1–SW3` | Tactile Buttons | `VOLT`, `LIMIT`, `ON/OFF` (SMD) | `3×6 mm` / `4×4 mm` | *Verify Basic* | **Basic** |
| `J2` | OLED 0.96" Header | Header Female/Male 4-pin `2.54 mm` (THT) | `1×4P 2.54mm` | *Hand-solder* | THT |
| `J3` | Output Terminal | Screw Terminal `5.08 mm` 2-pin (THT) | `1×2P 5.08mm` | *Hand-solder* | THT |
| `J4` | Debug / Flash Header | Header 4-pin `2.54 mm` (`USB` / `UART`) | `1×4P 2.54mm` | *DNP / Hand-solder* | THT |

**Estimasi Extended Part Fee**: Hanya **~6 komponen Extended** (`CH224K`, `SY8303AIC`, `INA226`, `ESP32-C3-MINI-1`, `AO4407A`, `20 mΩ 2512`), sementara seluruh pasif, transistor driver, dan dioda proteksi menggunakan komponen **Basic** untuk menekan biaya *setup feeder* JLCPCB.
