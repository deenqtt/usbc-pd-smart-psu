# 04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware

## 1. Logika Negosiasi Tegangan `CH224K` (Level Mode)
Pada mode Level/MCU, `CFG2` dan `CFG3` memiliki *internal pull-down* dan batas tegangan input maksimum **`3.7 V`** — kompatibel langsung dengan logika `3.3 V` `ESP32-C3`.

| Target Tegangan | `CFG1` (`GPIO0`) | `CFG2` (`GPIO1`) | `CFG3` (`GPIO3`) | Keterangan |
| :---: | :---: | :---: | :---: | :--- |
| **5 V** | `1` (`HIGH` / Pull-up `10 kΩ`) | `X` | `X` | **Default Boot Aman** saat `GPIO0` Hi-Z |
| **9 V** | `0` (`LOW`) | `0` (`LOW`) | `0` (`LOW`) | |
| **12 V** | `0` (`LOW`) | `0` (`LOW`) | `1` (`HIGH`) | |
| **15 V** | `0` (`LOW`) | `1` (`HIGH`) | `1` (`HIGH`) | |
| **20 V** | `0` (`LOW`) | `1` (`HIGH`) | `0` (`LOW`) | |

- Pin **`PG` (Power Good)** adalah *open-drain* (pull-up `10 kΩ` ke `3V3_LOGIC`). `LOW` menandakan negosiasi PD berhasil dan tegangan VBUS siap.

---

## 2. Pin Mapping `ESP32-C3-MINI-1-N4` (`C2838502`)
`ESP32-C3` memiliki 3 *strapping pin* (`GPIO2`, `GPIO8`, `GPIO9`). Agar proses boot selalu normal (SPI Flash Boot), **ketiga pin tersebut hanya dipakai untuk tombol taktil *active-low*** yang diberi resistor *pull-up* `10 kΩ` ke `3V3_LOGIC` (selalu `HIGH` saat tidak ditekan).

| Pin `ESP32-C3` | Net Name | Arah | Fungsi | Keterangan Hardware |
| :--- | :--- | :---: | :--- | :--- |
| `GPIO0` | `PD_CFG1` | Output | Kontrol `CH224K` `CFG1` | Pull-up `10 kΩ` ke `CH224K_VDD` (5 V saat boot) |
| `GPIO1` | `PD_CFG2` | Output | Kontrol `CH224K` `CFG2` | Langsung ke `CH224K` pin 2 |
| `GPIO3` | `PD_CFG3` | Output | Kontrol `CH224K` `CFG3` | Langsung ke `CH224K` pin 3 |
| `GPIO4` | `PD_PG` | Input | Status `CH224K` `PG` | Pull-up `10 kΩ` ke `3V3_LOGIC` (Active LOW) |
| `GPIO5` | `LOAD_EN` | Output | Kontrol `MMBT3904` (`Q1`) | Seri `1 kΩ` ke basis `Q2` + `100 kΩ` pull-down |
| `GPIO6` | `I2C_SDA` | I/O | Bus I2C Data | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO7` | `I2C_SCL` | Output | Bus I2C Clock | Ke `INA226` + `OLED`, pull-up `4.7 kΩ` |
| `GPIO10` | `INA_ALERT` | Input (ISR) | Status `INA226` `ALERT` | Pull-up `10 kΩ` + `BAT54` ke basis `Q2` |
| `GPIO2` | `BTN_VOLT` | Input | Tombol pilih tegangan | Active-LOW + `10 kΩ` pull-up (strapping aman) |
| `GPIO8` | `BTN_LIMIT` | Input | Tombol pilih limit arus | Active-LOW + `10 kΩ` pull-up (strapping aman) |
| `GPIO9` | `BTN_ONOFF` | Input | Tombol Output ON/OFF | Active-LOW + `10 kΩ` pull-up (tahan saat reset = Bootloader) |
| `GPIO18 / 19` | `USB_D- / D+` | I/O | Native USB Serial/JTAG | Ke header/pad debug untuk flashing |
| `GPIO20 / 21` | `UART_RX / TX` | I/O | UART0 Debug | Ke header 4-pin `J4` |
| `EN` | `CHIP_PU` | Input | Reset IC | `10 kΩ` pull-up + `1 µF` ke `GND` |

---

## 3. State Machine Firmware & Interlock

```mermaid
stateDiagram-v2
    [*] --> BOOT_5V_OFF
    BOOT_5V_OFF --> STANDBY_OFF : I2C & INA226 Init OK

    STANDBY_OFF --> PD_NEGOTIATING : User tekan VOLT (Output wajib OFF)
    PD_NEGOTIATING --> STANDBY_OFF : PG LOW & V_BUS sesuai target (atau PD FAIL fallback 5V)

    STANDBY_OFF --> OUTPUT_ON : User tekan ON/OFF (Set Alert Limit + LOAD_EN=1)
    OUTPUT_ON --> STANDBY_OFF : User tekan ON/OFF (LOAD_EN=0)

    OUTPUT_ON --> TRIPPED_LATCHED : INA226 ALERT / Overcurrent (Hardware sudah memutus FET)
    TRIPPED_LATCHED --> STANDBY_OFF : User tekan ON/OFF (Clear Latch INA226)
```

### Aturan Interlock Wajib di Firmware
1. **Voltage-Change Interlock**: Tegangan PD **tidak boleh diubah** saat `OUTPUT_ON`. Jika user ingin mengganti tegangan, output harus dimatikan (`LOAD_EN = LOW`) terlebih dahulu.
2. **Validasi Tegangan Aktual**: Setelah mengubah `CFG1/2/3`, firmware menunggu `PD_PG == LOW` (maks `500 ms`), lalu membaca `V_BUS` dari `INA226`. Jika charger tidak mendukung `15 V` atau `20 V` (misalnya charger 18 W hanya mentok di `12 V`), layar menampilkan peringatan `NOT SUPPORTED` dan mencegah output menyala pada tegangan yang salah.
3. **Zero-Auto-Restart**: Setelah `TRIPPED_LATCHED`, output **dilarang** menyala otomatis; user wajib menekan `BTN_ONOFF` untuk melakukan *clear latch*.

---

## 4. Konfigurasi Register `INA226` (Alamat `0x40`)

| Register | Alamat | Nilai / Konfigurasi | Tujuan |
| :--- | :---: | :--- | :--- |
| **Configuration** | `0x00` | `AVG = 1` (`000`), `VBUSCT = 1.1 ms`, `VSHCT = 140 µs` (`000`), `Mode = Continuous` (`111`) | Deteksi *overcurrent* tercepat (`140 µs`) tanpa *averaging* yang memperlambat trip |
| **Calibration** | `0x05` | `0x0800` (`2048`) | Dengan `R_shunt = 20 mΩ`, menghasilkan `Current_LSB = 0.125 mA/bit` |
| **Mask/Enable** | `0x06` | `SOL = 1` (bit 15: *Shunt Voltage Over-Limit*), `LEN = 1` (bit 0: *Alert Latch Enable*) | Mengunci `ALERT = LOW` saat melebihi batas hingga MCU membaca register `0x06` |
| **Alert Limit** | `0x07` | $\text{LimitReg} = \frac{I_{\text{limit}} \times R_{\text{shunt}}}{2.5\ \mu\text{V}}$ | Contoh `I_limit = 150 mA`: $\frac{0.15 \times 0.02}{0.0000025} = 1200$ (`0x04B0`) |

---

## 5. Rancangan UI OLED 0.96" (`128 × 64`) & UX 3-Tombol

### Tampilan Layar
```text
+----------------------------------+
| SET: 12.0V   LIM: 0.15A   [OFF]  |  <- Status bar (OFF / ON / TRIP!)
|----------------------------------|
|   12.02 V       0.000 A          |  <- Tegangan & Arus Real-Time
|                 0.00  W          |  <- Daya (Watt)
|----------------------------------|
| [VOLT]    [LIMIT]    [ON/OFF]    |  <- Petunjuk tombol
+----------------------------------+
```
Saat terjadi *overcurrent*, baris status berkedip **`[TRIP!]`** dan menampilkan arus puncak terakhir sebelum terputus agar user tahu penyebab *short*.

### Fungsi 3 Tombol
- **`VOLT` (`GPIO2`)**: Siklus target tegangan `5 V → 9 V → 12 V → 15 V → 20 V` (hanya aktif saat `STANDBY_OFF`).
- **`LIMIT` (`GPIO8`)**: Siklus batas e-Fuse `100 mA → 150 mA → 250 mA → 500 mA → 1.0 A → 1.5 A → 2.0 A → 3.0 A` (bisa diubah saat `OFF`, atau diturunkan kapan saja).
- **`ON/OFF` (`GPIO9`)**: Toggle `STANDBY_OFF ↔ OUTPUT_ON`, atau melakukan *Reset Latch* saat status `TRIPPED_LATCHED`.

---

## Checklist Review — File 04
- [ ] Pemetaan GPIO `ESP32-C3-MINI-1` (termasuk *strapping pin* `GPIO2/8/9`) sudah jelas dan aman.
- [ ] Logika *voltage-change interlock* dan *zero-auto-restart* saat `TRIP` sesuai ekspektasi.
- [ ] Preset limit arus (`100 mA – 3.0 A`) dan alur 3-tombol sudah nyaman digunakan.
