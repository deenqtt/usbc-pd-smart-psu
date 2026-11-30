# 04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware (Rev-B)

## 1. Logika Negosiasi Tegangan `CH224K` (Mode PD-Only)
`CFG2` dan `CFG3` memiliki *internal pull-down* dan batas tegangan input maksimum **`3.7 V`** (aman dengan GPIO `3.3 V`). Pin `DP` dan `DM` pada `CH224K` disatukan (terputus dari konektor `J1`), dan Pin 8 (`VBUS`) dibiarkan **NC**.

| Target Tegangan | `CFG1` (`GPIO0`) | `CFG2` (`GPIO1`) | `CFG3` (`GPIO3`) | Keterangan |
| :---: | :---: | :---: | :---: | :--- |
| **5 V** | `1` (`HIGH` / Pull-up `10 kΩ`) | `X` | `X` | **Default Boot Aman** saat `GPIO0` Hi-Z |
| **9 V** | `0` (`LOW`) | `0` (`LOW`) | `0` (`LOW`) | |
| **12 V** | `0` (`LOW`) | `0` (`LOW`) | `1` (`HIGH`) | |
| **15 V** | `0` (`LOW`) | `1` (`HIGH`) | `1` (`HIGH`) | |
| **20 V** | `0` (`LOW`) | `1` (`HIGH`) | `0` (`LOW`) | |

---

## 2. Pin Mapping `ESP32-C3-WROOM-02-N4` (`C2934560`)
- Tombol `VOLT` dan `OCP` ditempatkan di **`GPIO20` dan `GPIO21`** (non-strapping). Karena `GPIO20/21` adalah pin default `UART0`, **serial console/flashing menggunakan Native USB Serial/JTAG (`GPIO18/19`)** sehingga `UART0` tidak dipakai bersamaan.
- `GPIO2` dan `GPIO8` (strapping) diberi pull-up `10 kΩ` permanen ke `3V3_LOGIC`.
- `GPIO9` (`BOOT` strapping) dipakai untuk `BTN_ONOFF`: menahan tombol ini saat reset/power-up masuk ke Download Mode (didokumentasikan dan diuji; basis `Q3` tetap aman `LOW`).

| Pin `ESP32-C3` | Net Name | Arah | Fungsi | Keterangan Hardware |
| :--- | :--- | :---: | :--- | :--- |
| `GPIO0` | `PD_CFG1` | Output | Kontrol `CH224K` `CFG1` | Pull-up `10 kΩ` ke `CH224K_VDD (~3.3 V)` → paksa **profil 5 V** saat boot |
| `GPIO1` | `PD_CFG2` | Output | Kontrol `CH224K` `CFG2` | Langsung ke `CH224K` pin 2 |
| `GPIO3` | `PD_CFG3` | Output | Kontrol `CH224K` `CFG3` | Langsung ke `CH224K` pin 3 |
| `GPIO4` | `PD_PG` | Input | Status `CH224K` `PG` | Pull-up `10 kΩ` ke `3V3_LOGIC` (Active LOW) |
| `GPIO5` | `LOAD_EN` | Output | Kontrol `Q3` (`MMBT3904`) | Ke `NODE_TRIP` via `R_BASE1 (4.7 kΩ)`, lalu `R_BASE2 (4.7 kΩ)` ke basis `Q3` + `R_PD (10 kΩ)` ke `GND` |
| `GPIO6` | `I2C_SDA` | I/O | Bus I2C Data | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO7` | `I2C_SCL` | Output | Bus I2C Clock | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO10` | `INA_ALERT` | Input (ISR) | Status `INA226` `ALERT` | Pull-up `10 kΩ` ke `3V3_LOGIC` + `BAT54` (katoda ke `ALERT`, anoda ke `NODE_TRIP`) |
| `GPIO20` | `BTN_VOLT` | Input | Tombol pilih tegangan | Non-strapping (ex-UART0 RX), Active-LOW + `10 kΩ` pull-up |
| `GPIO21` | `BTN_OCP` | Input | Tombol pilih `OCP LIMIT` | Non-strapping (ex-UART0 TX), Active-LOW + `10 kΩ` pull-up |
| `GPIO9` | `BTN_ONOFF` | Input | Tombol Output ON/OFF | Strapping `BOOT`: Active-LOW + `10 kΩ` pull-up |
| `GPIO2 / GPIO8` | `STRAP_PU` | — | Strapping Pins | Pull-up `10 kΩ` ke `3V3_LOGIC` |
| `GPIO18 / 19` | `USB_D- / D+` | I/O | Native USB Serial/JTAG | Ke header debug `J4` (flashing & console log) |
| `EN` | `CHIP_PU` | Input | Reset IC | `10 kΩ` pull-up + `1 µF` ke `GND` |

---

## 3. State Machine Firmware, Clear-Latch & Penanganan Fault

```mermaid
stateDiagram-v2
    [*] --> BOOT_5V_OFF
    BOOT_5V_OFF --> SENSOR_FAULT : INA226 Init Fail (Output terkunci OFF)
    BOOT_5V_OFF --> STANDBY_OFF : I2C & INA226 Init OK

    STANDBY_OFF --> PD_NEGOTIATING : User tekan VOLT (Output wajib OFF)
    PD_NEGOTIATING --> STANDBY_OFF : PG LOW & V_BUS valid (atau PD FAIL -> 5V terverifikasi)

    STANDBY_OFF --> OUTPUT_ON : User tekan ON/OFF (Cek sensor & ALERT HIGH + LOAD_EN=1)
    OUTPUT_ON --> STANDBY_OFF : User tekan ON/OFF (LOAD_EN=0)
    OUTPUT_ON --> SENSOR_FAULT : I2C NACK / Hang (LOAD_EN=0 segera)

    OUTPUT_ON --> TRIPPED_LATCHED : INA226 ALERT / Overcurrent (ISR set LOAD_EN=0)
    TRIPPED_LATCHED --> STANDBY_OFF : ON/OFF -> Verifikasi LOAD_EN=0 -> Clear Latch -> Cek ALERT HIGH
```

### Aturan Urutan Aman (*Clear-Latch* & *Fail-Safe*)
1. **Urutan Clear-Latch Wajib (P0-04)**:
   - Saat interrupt `INA_ALERT` aktif, ISR **wajib langsung set `GPIO5` (`LOAD_EN = LOW`)** agar `LOAD_EN` tidak tertinggal `HIGH`.
   - Saat user menekan `ON/OFF` pada `TRIPPED_LATCHED`, firmware **wajib memastikan `LOAD_EN == LOW` terlebih dahulu** sebelum membaca register `0x06` untuk *clear latch* `INA226`.
   - Setelah *clear*, firmware memeriksa bahwa `INA_ALERT == HIGH` (fault sudah hilang), `INA226` merespons I2C, dan `V_BUS` valid — barulah masuk ke `STANDBY_OFF` (**tidak boleh langsung `OUTPUT_ON`**; user harus menekan `ON/OFF` sekali lagi).
2. **Anggaran Error & Validasi Tegangan `V_BUS` (±7% Sementara, Belum Tervalidasi)**:
   - Sumber error sebelum `LOAD_EN = ON` (kondisi *no-load*, arus buck `~50 mA`):
     - Toleransi sumber USB-C PD standar: **`±5.0%`**
     - *Gain error* `INA226` (`±0.1%` max) + *offset* (`±2.5 mV` ≈ `±0.05%` @ 5 V) + drop kabel/konektor saat idle (`~15–30 mV` ≈ `0.3–0.6%` @ 5 V) + noise ADC: **`~0.5–0.8%`**.
     - Total *worst-case* analitis: **`~5.5–5.8%`** → jendela **`±7%`** dipilih sebagai batas awal pengujian:
       - `5 V`: `4.65–5.35 V` | `9 V`: `8.37–9.63 V` | `12 V`: `11.16–12.84 V` | `15 V`: `13.95–16.05 V` | `20 V`: `18.60–21.40 V`.
   - Setelah `PD_PG == LOW` (timeout `500 ms`), jika `V_BUS` berada di luar rentang atau gagal, firmware memaksa `CFG1 = HIGH` (**profil 5 V**), memverifikasi `V_BUS` masuk rentang `4.65–5.35 V`, dan tetap di `STANDBY_OFF` (batas final akan diperketat/dikalibrasi setelah uji prototipe).
3. **Penanganan Kegagalan Lengkap (P1-15)**:
   - `INA226` gagal init saat boot / I2C NACK saat `OUTPUT_ON` → `LOAD_EN = LOW`, masuk `SENSOR_FAULT` (output terkunci OFF).
   - `ALERT` stuck-LOW saat user meminta `OUTPUT_ON` → tolak perintah ON, tampilkan `ALERT FAULT`.
   - Tombol ditekan saat `PD_NEGOTIATING` → diabaikan (kecuali `ON/OFF` tetap memaksa OFF).
   - **OLED gagal/terputus** → sistem OCP, `INA226`, dan `LOAD_EN` **tetap berjalan normal** (tidak memblokir proteksi).

---

## 4. Konfigurasi Register `INA226` (Alamat `0x40`)

- **Configuration (`0x00`)**: **`0x4007`** (bit reserved D14=`1`, `AVG=1`, `VBUSCT=140 µs`, `VSHCT=140 µs`, `Mode=Continuous`).
- **Calibration (`0x05`)**: **`0x0800`** (`2048`) untuk `R_shunt = 20 mΩ` → `Current_LSB = 0.125 mA/bit`.
- **Mask/Enable (`0x06`)**: **`0x8001`** (`SOL=1` Shunt Over-Limit, `LEN=1` Latch Enable).

### Tabel Nilai Awal Register `Alert Limit (0x07)`
Dihitung dengan rumus ideal $\text{LimitReg} = \frac{I_{\text{OCP}} \times 0.020\ \Omega}{2.5\ \mu\text{V}}$ *(nilai awal aritmetika sebelum kompensasi toleransi shunt 1% dan kalibrasi prototipe)*:

| Preset `OCP` | `V_shunt` Ambang | Nilai Register `0x07` (Desimal) | Nilai Hex |
| :---: | :---: | :---: | :---: |
| `100 mA` | `2.0 mV` | `800` | `0x0320` |
| `150 mA` | `3.0 mV` | `1200` | `0x04B0` |
| `250 mA` | `5.0 mV` | `2000` | `0x07D0` |
| `500 mA` | `10.0 mV` | `4000` | `0x0FA0` |
| `1.0 A` | `20.0 mV` | `8000` | `0x1F40` |
| `1.5 A` | `30.0 mV` | `12000` | `0x2EE0` |
| `2.0 A` | `40.0 mV` | `16000` | `0x3E80` |
| `3.0 A` | `60.0 mV` | `24000` | `0x5DC0` |

---

## 5. Rancangan UI OLED 0.96" (`128 × 64`) & UX 3-Tombol

```text
+----------------------------------+
| SET: 12.0V   OCP: 0.15A   [OFF]  |  <- Status bar (OFF / ON / TRIP!)
|----------------------------------|
|   12.02 V       0.000 A          |  <- Tegangan & Arus Real-Time
|                 0.00  W          |  <- Daya (Watt)
|----------------------------------|
| [VOLT]     [OCP]      [ON/OFF]   |  <- Petunjuk tombol
+----------------------------------+
```
- **`VOLT` (`GPIO20`)**: Siklus target tegangan `5 V → 9 V → 12 V → 15 V → 20 V` (hanya saat `STANDBY_OFF`).
- **`OCP` (`GPIO21`)**: Siklus ambang *overcurrent cutoff* (`100 mA` – `3.0 A`).
- **`ON/OFF` (`GPIO9`)**: Toggle `STANDBY_OFF ↔ OUTPUT_ON`, atau *Reset Latch* (kembali ke `STANDBY_OFF`) saat `TRIPPED_LATCHED`.
