# 04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware (Rev-B)

## 1. Logika Negosiasi Tegangan `CH224K` (Level Mode)
`CFG2` dan `CFG3` memiliki *internal pull-down* dan batas tegangan input maksimum **`3.7 V`** (aman dengan GPIO `3.3 V`).

| Target Tegangan | `CFG1` (`GPIO0`) | `CFG2` (`GPIO1`) | `CFG3` (`GPIO3`) | Keterangan |
| :---: | :---: | :---: | :---: | :--- |
| **5 V** | `1` (`HIGH` / Pull-up `10 kΩ`) | `X` | `X` | **Default Boot Aman** saat `GPIO0` Hi-Z |
| **9 V** | `0` (`LOW`) | `0` (`LOW`) | `0` (`LOW`) | |
| **12 V** | `0` (`LOW`) | `0` (`LOW`) | `1` (`HIGH`) | |
| **15 V** | `0` (`LOW`) | `1` (`HIGH`) | `1` (`HIGH`) | |
| **20 V** | `0` (`LOW`) | `1` (`HIGH`) | `0` (`LOW`) | |

---

## 2. Pin Mapping `ESP32-C3-MINI-1-N4` (`C2838502`) — Strapping Aman
Pada Rev-B, tombol `VOLT` dan `OCP` dipindahkan dari pin *strapping* (`GPIO2`, `GPIO8`) ke **`GPIO20` dan `GPIO21`** (non-strapping), karena flashing & debug memakai **Native USB Serial/JTAG (`GPIO18/19`)**. `GPIO2` dan `GPIO8` diberi pull-up `10 kΩ` permanen agar SPI Flash boot selalu stabil.

| Pin `ESP32-C3` | Net Name | Arah | Fungsi | Keterangan Hardware |
| :--- | :--- | :---: | :--- | :--- |
| `GPIO0` | `PD_CFG1` | Output | Kontrol `CH224K` `CFG1` | Pull-up `10 kΩ` ke `CH224K_VDD` (5 V saat boot) |
| `GPIO1` | `PD_CFG2` | Output | Kontrol `CH224K` `CFG2` | Langsung ke `CH224K` pin 2 |
| `GPIO3` | `PD_CFG3` | Output | Kontrol `CH224K` `CFG3` | Langsung ke `CH224K` pin 3 |
| `GPIO4` | `PD_PG` | Input | Status `CH224K` `PG` | Pull-up `10 kΩ` ke `3V3_LOGIC` (Active LOW) |
| `GPIO5` | `LOAD_EN` | Output | Kontrol `Q3` (`MMBT3904`) | Seri `1 kΩ` ke basis `Q3` + `100 kΩ` pull-down |
| `GPIO6` | `I2C_SDA` | I/O | Bus I2C Data | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO7` | `I2C_SCL` | Output | Bus I2C Clock | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO10` | `INA_ALERT` | Input (ISR) | Status `INA226` `ALERT` | Pull-up `10 kΩ` + `BAT54` ke basis `Q3` |
| `GPIO20` | `BTN_VOLT` | Input | Tombol pilih tegangan | **Non-strapping**, Active-LOW + `10 kΩ` pull-up |
| `GPIO21` | `BTN_OCP` | Input | Tombol pilih `OCP LIMIT` | **Non-strapping**, Active-LOW + `10 kΩ` pull-up |
| `GPIO9` | `BTN_ONOFF` | Input | Tombol Output ON/OFF | Strapping `BOOT`: Active-LOW + `10 kΩ` pull-up (tahan saat reset = Download Mode) |
| `GPIO2 / GPIO8` | `STRAP_PU` | — | Strapping Pins | Pull-up `10 kΩ` ke `3V3_LOGIC` (tidak dipakai tombol) |
| `GPIO18 / 19` | `USB_D- / D+` | I/O | Native USB Serial/JTAG | Ke header debug `J4` untuk flashing & serial log |
| `EN` | `CHIP_PU` | Input | Reset IC | `10 kΩ` pull-up + `1 µF` ke `GND` |

---

## 3. State Machine Firmware & Interlock

```mermaid
stateDiagram-v2
    [*] --> BOOT_5V_OFF
    BOOT_5V_OFF --> STANDBY_OFF : I2C & INA226 Init OK

    STANDBY_OFF --> PD_NEGOTIATING : User tekan VOLT (Output wajib OFF)
    PD_NEGOTIATING --> STANDBY_OFF : PG LOW & V_BUS cocok (atau PD FAIL -> 5V)

    STANDBY_OFF --> OUTPUT_ON : User tekan ON/OFF (Set Alert Limit + LOAD_EN=1)
    OUTPUT_ON --> STANDBY_OFF : User tekan ON/OFF (LOAD_EN=0)

    OUTPUT_ON --> TRIPPED_LATCHED : INA226 ALERT / Overcurrent (Hardware memutus Q1/Q2)
    TRIPPED_LATCHED --> STANDBY_OFF : User tekan ON/OFF (Clear Latch INA226)
```

### Aturan Interlock & Penanganan Fault Wajib
1. **Voltage-Change Interlock**: `CFG1/2/3` dilarang diubah saat `OUTPUT_ON`. Tombol `VOLT` diabaikan selama `OUTPUT_ON` maupun `PD_NEGOTIATING`.
2. **Validasi Tegangan Aktual**: Setelah mengubah `CFG1/2/3`, firmware menunggu `PD_PG == LOW` (timeout `500 ms`) lalu memverifikasi `V_BUS` `INA226` dalam toleransi `±10%`. Jika gagal, tampilkan `PD FAIL` dan kembali ke `5 V` (Output tetap OFF).
3. **Fail-Safe I2C / Sensor**: Jika inisialisasi `INA226` gagal saat boot atau transaksi I2C macet/NACK selama `OUTPUT_ON`, firmware **wajib langsung set `LOAD_EN = LOW`** dan menampilkan `SENSOR ERR`.
4. **Zero-Auto-Restart**: Pada `TRIPPED_LATCHED`, output terkunci mati hingga user menekan `ON/OFF` untuk *clear latch* `INA226`.

---

## 4. Konfigurasi Register `INA226` (Alamat `0x40`)

| Register | Alamat | Nilai / Konfigurasi | Tujuan |
| :--- | :---: | :--- | :--- |
| **Configuration** | `0x00` | `AVG = 1` (`000`), **`VBUSCT = 140 µs` (`000`)**, **`VSHCT = 140 µs` (`000`)**, `Mode = Continuous` (`111`) → **`0x4007`** | Siklus sampling tercepat (`280 µs` total) agar latensi *hardware trip* minimal |
| **Calibration** | `0x05` | `0x0800` (`2048`) | Dengan `R_shunt = 20 mΩ` → `Current_LSB = 0.125 mA/bit` |
| **Mask/Enable** | `0x06` | `SOL = 1` (bit 15), `LEN = 1` (bit 0) → **`0x8001`** | *Shunt Over-Limit* + *Latch Enable* pada pin `ALERT` |
| **Alert Limit** | `0x07` | $\text{LimitReg} = \frac{I_{\text{OCP}} \times R_{\text{shunt}}}{2.5\ \mu\text{V}}$ | Contoh `OCP = 150 mA`: `1200` (`0x04B0`) |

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
- **`OCP` (`GPIO21`)**: Siklus ambang *overcurrent cutoff* `100 mA → 150 mA → 250 mA → 500 mA → 1.0 A → 1.5 A → 2.0 A → 3.0 A` (bukan *constant-current*).
- **`ON/OFF` (`GPIO9`)**: Toggle `STANDBY_OFF ↔ OUTPUT_ON`, atau *Reset Latch* saat `TRIPPED_LATCHED`.
