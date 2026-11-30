# 03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math

Seluruh perhitungan di bawah menggunakan kondisi terburuk (*worst-case* `VBUS_PD = 4.75 V` dan `20.0 V`, `I_OUT = 3.0 A`) dengan margin *derating* minimal **50%** untuk keandalan jangka panjang.

---

## 1. Power Budget Rail `3V3_LOGIC`

| Beban | Arus Rata-Rata | Arus Puncak | Catatan |
| :--- | :---: | :---: | :--- |
| `ESP32-C3-MINI-1-N4` | `~45 mA` (CPU aktif, Wi-Fi OFF) | `~350 mA` (jika Wi-Fi/BLE TX aktif) | Default Rev-A Wi-Fi OFF |
| OLED 0.96" `SSD1306` | `~15–20 mA` | `~25 mA` | Tergantung jumlah piksel menyala |
| `INA226` + `CH224K` + Pull-up | `~5 mA` | `~10 mA` | `CH224K` disuplai dari `VBUS_PD` via dropper |
| **Total `3V3_LOGIC`** | **`~70 mA`** | **`~385 mA`** | Rating buck `SY8303AIC` = `3.0 A` (sangat lega) |

- Daya `3V3_LOGIC` rata-rata: $P_{3V3} = 3.327\text{ V} \times 0.07\text{ A} \approx 0.23\text{ W}$ (puncak `~1.28 W`).
- Arus input buck (`η ≈ 85%`) pada `VBUS = 5 V` hanya `~54 mA` rata-rata (`~300 mA` peak).

---

## 2. Resistor Dropper `VDD` pada `CH224K`
`CH224K` memiliki regulator shunt internal `~3.3 V` pada pin `VDD` yang disuplai dari `VBUS_PD` melalui resistor seri `~1 kΩ`.
- **Kasus terburuk `VBUS_PD = 20 V`**:
  $$I_{\text{drop}} = \frac{20.0\text{ V} - 3.3\text{ V}}{1000\ \Omega} = 16.7\text{ mA}$$
  $$P_{\text{total}} = I_{\text{drop}}^2 \times R = (0.0167)^2 \times 1000 = 0.279\text{ W}$$
- **Mengapa 1× `0603` (`0.1 W`) gagal?** Terbebani `279%` ratingnya dan akan terbakar/putus.
- **Solusi Final**: **2× `510 Ω` paket `1206` (`0.25 W`) dirangkai seri** ($R_{\text{total}} = 1020\ \Omega$):
  $$I_{\text{drop}} = \frac{16.7}{1020} = 16.37\text{ mA}, \quad P_{\text{per\_resistor}} = (0.01637)^2 \times 510 = 0.137\text{ W}$$
  Beban per resistor hanya **55%** dari rating `0.25 W`.

---

## 3. Koordinasi Surge Input (`SMBJ24A` + `SY8303AIC`)
- **`SMBJ24A`**:
  - $V_{\text{RWM}} = 24.0\text{ V}$ (aman di atas `20 V` nominal + toleransi USB-C PD `+5%` = `21.0 V`).
  - $V_{\text{BR}} \approx 26.7\text{ V}$ (mulai tembus).
  - $V_{\text{C(max)}} = 38.9\text{ V}$ pada arus pulsa maks $I_{\text{PP}} = 15.4\text{ A}$ (gelombang `10/1000 µs`).
- **`SY8303AIC`**: Rating input maksimum **`40.0 V`**.
- **Margin**: $V_{\text{C(max)}} = 38.9\text{ V} < V_{\text{IN(max)}} = 40.0\text{ V}$, dan semua kapasitor input memakai rating **`50 V`**.

---

## 4. Buck Converter `3.3 V` (`SY8303AIC`)
- **Parameter IC**: $V_{\text{FB}} = 0.6\text{ V}$, $f_{\text{SW}} = 500\text{ kHz}$, $I_{\text{OUT(max)}} = 3.0\text{ A}$.
- **Feedback Divider**: $R_1 = 100\text{ k}\Omega$ (atas), $R_2 = 22\text{ k}\Omega$ (bawah) — keduanya Basic Parts:
  $$V_{\text{OUT}} = 0.6\text{ V} \times \left(1 + \frac{100\text{ k}\Omega}{22\text{ k}\Omega}\right) = 0.6 \times 5.5455 = 3.327\text{ V}\ (+0.82\%)$$
- **Duty Cycle**:
  - Pada $V_{\text{IN(min)}} = 4.75\text{ V}$: $D_{\max} = \frac{3.327}{4.75} = 70.0\%$.
  - Pada $V_{\text{IN(max)}} = 20.0\text{ V}$: $D_{\min} = \frac{3.327}{20.0} = 16.6\%$.
- **Ripple Arus Induktor ($L = 10\ \mu\text{H}$)**:
  $$\Delta I_L = \frac{V_{\text{OUT}} \times (1 - D_{\min})}{L \times f_{\text{SW}}} = \frac{3.327 \times (1 - 0.166)}{10\ \mu\text{H} \times 500\text{ kHz}} = \frac{2.775}{5.0} = 0.555\text{ A}_{\text{pp}}$$
  Arus puncak induktor pada beban puncak `0.4 A`: $I_{\text{peak}} = 0.4 + \frac{0.555}{2} = 0.68\text{ A} \ll I_{\text{sat}} \ge 1.5\text{ A}$.
- **Kapasitor Input**: `2× 10 µF / 50 V` (`1206`) dipilih karena pada bias DC `20 V`, kapasitor keramik MLCC `25 V` bisa kehilangan >60% kapasitansi efektifnya, sedangkan rating `50 V` menjaga kapasitansi efektif tetap stabil.

---

## 5. High-Side Shunt (`20 mΩ`) & Kalibrasi `INA226`
- **Shunt**: $R_{\text{shunt}} = 0.020\ \Omega$ (`20 mΩ`), `1%`, `2512` (`1 W`).
- **Tegangan Shunt pada `3.0 A`**:
  $$V_{\text{shunt, 3A}} = 3.0\text{ A} \times 0.020\ \Omega = 60.0\text{ mV}$$
- **Batas Saturasi ADC (`INA226` Full-Scale = `±81.92 mV`)**:
  $$I_{\text{ADC\_sat}} = \frac{81.92\text{ mV}}{0.020\ \Omega} = 4.096\text{ A}$$
  Memberikan ruang `+36.5%` di atas `3.0 A` untuk membaca lonjakan arus *trip* tanpa saturasi.
- **Resolusi & Register Kalibrasi (`CAL`)**:
  - `Shunt Voltage LSB` = $2.5\ \mu\text{V}$ → resolusi fisik:
    $$\Delta I_{\min} = \frac{2.5\ \mu\text{V}}{0.020\ \Omega} = 0.125\text{ mA/LSB}$$
  - Tetapkan `Current_LSB` = `0.000125 A/bit` (`0.125 mA`):
    $$\text{CAL} = \left\lfloor \frac{0.00512}{\text{Current\_LSB} \times R_{\text{shunt}}} \right\rfloor = \frac{0.00512}{0.000125 \times 0.020} = 2048\ (\text{0x0800})$$
  - `Power_LSB` = $25 \times \text{Current\_LSB} = 25 \times 0.125\text{ mA} = 3.125\text{ mW/LSB}$.
  - `Bus Voltage LSB` = $1.25\text{ mV/LSB}$ (rentang `0–40.96 V`).
- **Disipasi Daya Shunt (`3.0 A`)**:
  $$P_{\text{shunt}} = 3.0^2 \times 0.020 = 0.180\text{ W}\quad (\text{18\% dari rating 1 W})$$

---

## 6. P-MOSFET `AO4407A` & Gate Clamp Zener
- **Parameter `AO4407A`**: $V_{\text{DS(max)}} = -30\text{ V}$, $I_D = -12\text{ A}$, $V_{\text{GS(max)}} = \pm 20\text{ V}$, $R_{\text{DS(on)}} \le 17\text{ m}\Omega$ @ $V_{\text{GS}} = -4.5\text{ V}$, $C_{\text{iss}} \approx 2.2\text{ nF}$.
- **Rugi Konduksi & Suhu pada `3.0 A`**:
  $$P_{\text{FET}} = 3.0^2 \times 0.017 = 0.153\text{ W}$$
  $$\Delta T = P_{\text{FET}} \times R_{\theta\text{JA}} = 0.153 \times 75\text{ }^\circ\text{C/W} \approx 11.5\text{ }^\circ\text{C}$$
- **Rangkaian Gate Driver** ($R_{\text{GS}} = 22\text{ k}\Omega$, $R_{\text{G\_pull}} = 2.2\text{ k}\Omega$, Zener `BZT52C10` = `10 V`, $V_{\text{CE(sat)}} \approx 0.15\text{ V}$):
  1. **Saat `VBUS_PD = 4.75 V` (Turn-On Minimum)**: Zener `10 V` belum konduksi:
     $$|V_{\text{GS}}| = (4.75 - 0.15) \times \frac{22\text{ k}\Omega}{22\text{ k}\Omega + 2.2\text{ k}\Omega} = 4.60 \times 0.9091 = 4.18\text{ V}$$
     MOSFET menyala penuh dengan `R_DS(on)` rendah.
  2. **Saat `VBUS_PD = 20.0 V` (Clamped oleh Zener `10 V`)**:
     - Tegangan Gate dijepit di `10.0 V` di bawah Source → **`|V_GS| = 10.0 V`** (50% dari batas `±20 V`).
     - Arus melalui `R_G_pull`: $I_{\text{pull}} = \frac{20.0 - 10.0 - 0.15}{2200} = 4.48\text{ mA}$.
     - Daya pada `R_G_pull`: $P_{R\text{pull}} = (4.48\text{ mA})^2 \times 2200 = 44.2\text{ mW}$ (rating `0805` = `125 mW`).
     - Arus lewat `R_GS`: $I_{\text{GS}} = \frac{10.0}{22000} = 0.45\text{ mA}$ → arus ke Zener: $I_Z = 4.48 - 0.45 = 4.03\text{ mA}$.
     - Daya Zener: $P_Z = 10.0 \times 4.03\text{ mA} = 40.3\text{ mW}$ (rating `SOD-123` = `500 mW`, hanya 8%).
  3. **Konstanta Waktu Turn-Off**:
     $$\tau_{\text{off}} = R_{\text{GS}} \times C_{\text{iss}} = 22\text{ k}\Omega \times 2.2\text{ nF} = 48.4\ \mu\text{s}$$

---

## 7. Hardware Fast-Trip (`INA226 ALERT` → `BAT54` → `MMBT3904`)
- Saat *overcurrent* terjadi, `INA226` menarik pin open-drain `ALERT` ke `GND` ($V_{\text{OL}} \approx 0.1\text{ V}$).
- Tegangan basis `MMBT3904` dijepit melalui `BAT54` ($V_F \approx 0.3\text{ V}$):
  $$V_{\text{Base, trip}} = V_{\text{OL(ALERT)}} + V_{F\text{(BAT54)}} \approx 0.1\text{ V} + 0.3\text{ V} = 0.40\text{ V}$$
  Karena $0.40\text{ V} < V_{\text{BE(on)}} \approx 0.65\text{ V}$, `MMBT3904` **langsung mati** meskipun `GPIO5` (`LOAD_EN`) masih `HIGH` (`3.3 V`).
- Arus dari `GPIO5` melalui resistor seri `1 kΩ` ke `ALERT`:
  $$I_{\text{GPIO5}} = \frac{3.3\text{ V} - 0.40\text{ V}}{1000\ \Omega} = 2.9\text{ mA}$$
  Aman untuk pin GPIO `ESP32-C3` (batas `40 mA`) dan sink capability `ALERT` `INA226`.

---

## 8. Energi Pelepasan Output (`C_OUT`) saat Short
Energi yang tersimpan di kapasitor `VOUT` akan langsung terbuang ke titik *short* pada DUT sebelum e-Fuse bereaksi:
- Jika `C_OUT = 1.1 µF` (`1 µF + 100 nF`) pada `20 V`:
  $$E_{\text{fault}} = \frac{1}{2} C V^2 = 0.5 \times 1.1\ \mu\text{F} \times (20)^2 = 0.22\text{ mJ}$$
- Bandingkan jika memakai `100 µF`: $E = 20\text{ mJ}$ (90× lebih besar, berisiko memercikkan bunga api/merusak jalur tipis PCB DUT). Karena itu `C_OUT` sengaja dijaga minimal.

---

## 9. Lebar Trace PCB & Kelvin Sense (IPC-2152)
- **Jalur Daya (`VBUS_PD`, `VOUT`, `GND` Return)** untuk `3.0 A` pada tembaga luar (`F.Cu`, `1 oz = 35 µm`, kenaikan suhu `ΔT = 15–20 °C`):
  - Lebar minimum IPC-2152: `~1.3 mm`.
  - **Aturan Desain Board**: Gunakan trace **`≥ 2.0 mm`** (atau *polygon copper pour* lebar).
- **Kelvin Connection (`IN+`, `IN-`)**:
  - Ditarik langsung dari sisi dalam pad `R_SHUNT` (`2512`) menuju pin `IN+` dan `IN-` `INA226` dengan lebar `0.25–0.3 mm` sejajar (*differential pair*) agar jatuh tegangan di trace `3 A` tidak ikut terukur.

---

## Checklist Review — File 03
- [ ] Seluruh komponen memiliki margin derating memadai (terutama dropper `2× 510 Ω 1206` dan kapasitor input `50 V`).
- [ ] Resolusi `INA226` (`0.125 mA/LSB`, maks `4.096 A`) dan nilai `CAL = 2048` sudah sesuai target.
- [ ] Tegangan Gate `AO4407A` aman di seluruh rentang `4.75 V – 20 V` (`4.18 V` hingga `10.0 V`).
