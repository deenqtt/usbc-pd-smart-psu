# 03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math (Rev-B)

Seluruh perhitungan di bawah menggunakan kondisi terburuk (*worst-case* `VBUS_PD = 4.75 V` dan `20.0 V`, `I_OUT = 3.0 A`, serta `T_J = 85 °C` untuk MOSFET).

---

## 1. Matriks Koordinasi Surge Input (`SMBJ22A` + Seluruh Node `VBUS_PD`)

- **TVS `SMBJ22A`**: $V_{\text{RWM}} = 22.0\text{ V}$ (aman di atas `20 V + 5% = 21.0 V`), $V_{\text{BR}} = 24.4–26.9\text{ V}$, $V_{\text{C(max)}} = \mathbf{35.5\text{ V}}$ @ $I_{\text{PP}} = 16.9\text{ A}$ (`10/1000 µs`).

| Node / Komponen pada `VBUS_PD` | Rating Maksimum | `V_C(max)` TVS | Margin Tegangan | Status |
| :--- | :---: | :---: | :---: | :--- |
| Buck **`SCT2632STER`** (`VIN`) | `60.0 V` | `35.5 V` | **`+24.5 V`** | Sangat Aman |
| P-MOSFET **`DMP6023LE-13`** (`V_DS`) | `60.0 V` (`-60 V`) | `35.5 V` | **`+24.5 V`** | Sangat Aman |
| Kapasitor Input Buck (`2× 10 µF`) | `50.0 V` | `35.5 V` | **`+14.5 V`** | Aman |
| Monitor **`INA226`** (`VBUS`, `IN+`, `IN-`) | `40.0 V` (abs max) | `35.5 V` | **`+4.5 V`** | Aman |
| **`CH224K`** Pin 1 (`VDD` via `1.02 kΩ`) | Shunt internal `~3.3 V` | `35.5 V` | Arus pulsa terbatasi `1.02 kΩ` (`~31 mA`) | Aman |
| **`CH224K`** Pin 8 (`VBUS`) | `13.5 V` (abs max!) | — | **Dibiarkan NC** (sesuai datasheet) | Aman |

---

## 2. Power Budget Rail `3V3_LOGIC` & Buck `SCT2632STER`
- **Beban `3V3_LOGIC`**: `ESP32-C3` (`~45 mA` rata-rata, `~350 mA` peak Wi-Fi) + `OLED` (`~20 mA`) + `INA226`/pull-up (`~5 mA`) = **`~70 mA` rata-rata (`~380 mA` peak)**.
- **Parameter `SCT2632STER`**: $V_{\text{IN}} = 4.5–60\text{ V}$, $I_{\text{OUT}} = 3.0\text{ A}$, $V_{\text{FB}} = 0.8\text{ V}$, $f_{\text{SW}} = 500\text{ kHz}$ (via `R_FREQ`).
- **Feedback Divider**: $R_1 = 68\text{ k}\Omega$ (atas), $R_2 = 22\text{ k}\Omega$ (bawah):
  $$V_{\text{OUT}} = 0.8\text{ V} \times \left(1 + \frac{68\text{ k}\Omega}{22\text{ k}\Omega}\right) = 0.8 \times 4.0909 = \mathbf{3.273\text{ V}}\ (-0.82\%)$$
  Aman dalam rentang operasi `ESP32-C3` (`3.0–3.6 V`).
- **Duty Cycle & Ripple Induktor ($L = 10\ \mu\text{H}$)**:
  - $D_{\max}$ @ `4.75 V` = $\frac{3.273}{4.75} = 68.9\%$; $D_{\min}$ @ `20.0 V` = $16.4\%$.
  - $\Delta I_L = \frac{3.273 \times (1 - 0.164)}{10\ \mu\text{H} \times 500\text{ kHz}} = 0.547\text{ A}_{\text{pp}}$ → $I_{\text{peak}} = 0.38 + 0.27 = 0.65\text{ A} \ll I_{\text{sat}} \ge 1.5\text{ A}$.

---

## 3. Resistor Dropper `VDD` pada `CH224K`
- Pada `VBUS_PD = 20 V`, `VDD ≈ 3.3 V`, dengan **2× `510 Ω` `1206` (`0.25 W`) seri** ($R_{\text{total}} = 1020\ \Omega$):
  $$I_{\text{drop}} = \frac{20.0 - 3.3}{1020} = 16.37\text{ mA}, \quad P_{\text{per\_resistor}} = (0.01637)^2 \times 510 = \mathbf{0.137\text{ W}}\ (\text{55\% rating } 0.25\text{ W})$$

---

## 4. High-Side Shunt (`20 mΩ`) & Kalibrasi `INA226`
- **Shunt**: `20 mΩ`, `1%`, `2512` (`1 W`).
- **Tegangan & Daya pada `3.0 A`**:
  $$V_{\text{shunt, 3A}} = 3.0 \times 0.020 = 60.0\text{ mV}, \quad P_{\text{shunt}} = 3.0^2 \times 0.020 = 0.180\text{ W}\ (\text{18\% rating } 1\text{ W})$$
- **Saturasi ADC**: $I_{\text{ADC\_sat}} = \frac{81.92\text{ mV}}{0.020\ \Omega} = \mathbf{4.096\text{ A}}$ (`+36.5%` headroom di atas `3.0 A`).
- **Kalibrasi**: `Current_LSB = 0.125 mA/bit` → $\text{CAL} = \frac{0.00512}{0.000125 \times 0.020} = \mathbf{2048\ (\text{0x0800})}$; `Power_LSB = 3.125 mW/bit`.

---

## 5. Back-to-Back P-MOSFET (`Q1, Q2 = 2× DMP6023LE-13`) & Gate Clamp
Topologi **Common-Source** (`VBUS_PD → Drain1 —|>|— COMMON_S —|<|— Drain2 → VOUT`, `Gate1` & `Gate2` digabung ke `Q_GATE`):
1. **Blokir Arus Balik saat OFF**: Ketika `Q3` (`MMBT3904`) OFF, `R_GS` (`22 kΩ`) menghubungkan `Q_GATE` ke `COMMON_S` (`V_GS = 0 V`). Kedua kanal MOSFET mati dan kedua *body diode* saling berhadapan — memblokir tegangan eksternal dari `VOUT` maupun dari `VBUS_PD`.
2. **Rugi Konduksi & Derating Suhu (`T_J = 85 °C`, faktor `~1.35×`)**:
   - Datasheet `DMP6023LE-13`: `R_DS(on) ≤ 35 mΩ` @ `V_GS = -4.5 V`, `≤ 28 mΩ` @ `V_GS = -10 V` (`25 °C`).
   - Pada kondisi panas (`85 °C`):
     - Skenario `5 V` (`|V_GS| = 4.18 V`): $R_{\text{DS(on), hot}} \approx 35 \times 1.35 \approx 47\text{ m}\Omega$/FET → $P_{\text{per\_FET}} = 3^2 \times 0.047 = \mathbf{0.423\text{ W}}$ (`0.85 W` total, $\Delta T \approx 27.5\text{ }^\circ\text{C}$ pada SOT-223 dengan `R_θJA ≈ 65 °C/W`).
     - Skenario `12–20 V` (`|V_GS| = 10.0 V`): $R_{\text{DS(on), hot}} \approx 28 \times 1.35 \approx 38\text{ m}\Omega$/FET → $P_{\text{per\_FET}} = 3^2 \times 0.038 = \mathbf{0.342\text{ W}}$ (`0.68 W` total, $\Delta T \approx 22\text{ }^\circ\text{C}$).
   - Drop tegangan total pada `3 A`: `~0.23–0.28 V` (masih sangat baik; area tembaga Drain pada PCB akan membantu pendinginan SOT-223).
3. **Gate Clamp (`R_GS = 22 kΩ`, `R_G_pull = 2.2 kΩ`, Zener `BZT52C10` = `10 V`)**:
   - Pada `4.75 V`: $|V_{\text{GS}}| = (4.75 - 0.15) \times \frac{22}{24.2} = \mathbf{4.18\text{ V}}$.
   - Pada `20.0 V`: Zener menjepit `|V_GS| = 10.0 V` (50% dari batas `±20 V`); $I_{\text{pull}} = 4.48\text{ mA}$; $P_{R\text{pull}} = 44.2\text{ mW}$; $P_Z = 40.3\text{ mW}$.

---

## 6. Waktu Respons Hardware Fast-Trip Total (Realistis)
Total waktu pemutusan arus dari saat *short* terjadi hingga MOSFET mati penuh merupakan penjumlahan dari:
1. **Deteksi `INA226`**: Dengan `VSHCT = 140 µs`, **`VBUSCT = 140 µs`**, `AVG = 1`, mode *Continuous*, satu siklus konversi lengkap = **`280 µs`** (latensi deteksi `140–280 µs` tergantung fase siklus).
2. **Transisi `ALERT → BAT54 → Q3`**: `Q3` (`MMBT3904`) mati dalam `< 1 µs` saat basis terjepit ke `0.40 V` (`< V_BE 0.65 V`).
3. **Pengosongan Gate `Q1 + Q2`**: Total kapasitansi input 2× `DMP6023LE` adalah $C_{\text{iss, total}} \approx 2 \times 1.4\text{ nF} = 2.8\text{ nF}$. Dengan `R_GS = 22 kΩ`:
   $$\tau_{\text{off}} = 22\text{ k}\Omega \times 2.8\text{ nF} = 61.6\ \mu\text{s} \implies t_{\text{cutoff}} \approx 2.5–3\tau \approx \mathbf{150–185\ \mu\text{s}}$$
- **Total Waktu Hardware Fast-Trip Realistis**: **`~0.35–0.50 ms` (`350–500 µs`)**.

---

## 7. Energi Pelepasan `C_OUT` & Lebar Trace PCB
- **Energi `C_OUT` (`1.1 µF` @ `20 V`)**: $E = \frac{1}{2} C V^2 = 0.5 \times 1.1\ \mu\text{F} \times 400 = \mathbf{0.22\text{ mJ}}$.
- **Trace Daya (`3.0 A`, 1 oz Cu)**: Minimal IPC-2152 `~1.3 mm` → desain PCB target **`≥ 2.0 mm`** + *polygon pour* untuk `VBUS_PD`, `COMMON_S`, `VOUT`, dan `GND`.
- **Kelvin Sense**: Jalur `IN+` dan `IN-` ditarik dari sisi dalam pad `R_SHUNT` (`2512`) langsung ke `INA226`.
