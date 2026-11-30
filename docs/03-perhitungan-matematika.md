# 03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math (Rev-B)

Seluruh perhitungan di bawah adalah **analisis awal (analitis)** pada kondisi terburuk (`VBUS_PD = 4.75 V` dan `20.0 V`, `I_OUT = 3.0 A`). Nilai akhir bergantung pada layout PCB aktual, toleransi komponen, dan verifikasi pengukuran prototipe.

---

## 1. Matriks Koordinasi Surge Input (`SMBJ22A` + Seluruh Node `VBUS_PD`)

- **TVS `SMBJ22A`**: $V_{\text{RWM}} = 22.0\text{ V}$ (di atas `20 V + 5% = 21.0 V`), $V_{\text{BR}} = 24.4–26.9\text{ V}$, $V_{\text{C(max)}} = \mathbf{35.5\text{ V}}$ pada pulsa uji standar $I_{\text{PP}} = 16.9\text{ A}$ (`10/1000 µs`). *(Catatan: tegangan clamping aktual bergantung pada arus pulsa dan impedansi sumber).*

| Node / Komponen pada `VBUS_PD` | Batas Operasi | Batas Absolut Maks | Margin thd `V_C = 35.5 V` | Status |
| :--- | :---: | :---: | :---: | :--- |
| Buck **`SCT2632STER`** (`VIN`) | `60.0 V` | `> 60 V` | **`+24.5 V`** (op) | Memadai |
| P-MOSFET **`DMP6023LE-13`** (`V_DS`) | `60.0 V` | `60.0 V` | **`+24.5 V`** | Memadai |
| Kapasitor Input Buck (`2× 10 µF`) | `50.0 V` | — | **`+14.5 V`** | Memadai |
| Monitor **`INA226`** (`VBUS`, `IN+`, `IN-`) | **`36.0 V`** | `40.0 V` | **`+0.5 V` (op)** / `+4.5 V` (abs) | **Margin tipis — wajib review surge** |
| **`CH224K`** Pin 1 (`VDD` via `1.02 kΩ`) | `~3.3 V` (shunt) | `~3.7 V` | Arus terbatasi `1.02 kΩ` | Perlu uji transien PD |
| **`CH224K`** Pin 8 (`VBUS`) | — | `13.5 V` | **Dibiarkan NC** (`PD-Only`, `DP=DM`) | Aman (tidak terhubung ke 20 V) |

---

## 2. Power Budget Rail `3V3_LOGIC` & Buck `SCT2632STER`
- **Asumsi Beban `3V3_LOGIC`**: `ESP32-C3` (`~45 mA` rata-rata tanpa radio, puncak `~350 mA` saat Wi-Fi/BLE TX) + `OLED` (`~20 mA`) + `INA226`/pull-up (`~5 mA`) = **`~70 mA` rata-rata / `~380 mA` puncak** *(asumsi desain; perlu decoupling cukup dekat pin modul saat radio aktif)*.
- **Parameter `SCT2632STER`**: $V_{\text{IN}} = 4.5–60\text{ V}$, $I_{\text{OUT}} = 3.0\text{ A}$, $V_{\text{FB}} = 0.8\text{ V}$, $f_{\text{SW}} = 500\text{ kHz}$ dengan **`R_FREQ = 200 kΩ (1%)`** *(verifikasi terhadap datasheet resmi SCT)*.
  - *Catatan Input Minimum*: `4.75 V` hanya `0.25 V` di atas batas minimum `4.5 V` — perlu perhatian terhadap drop kabel/konektor saat profil `5 V`.
- **Feedback Divider**: $R_1 = 68\text{ k}\Omega$ (atas), $R_2 = 22\text{ k}\Omega$ (bawah):
  $$V_{\text{OUT}} = 0.8\text{ V} \times \left(1 + \frac{68\text{ k}\Omega}{22\text{ k}\Omega}\right) = \mathbf{3.273\text{ V}}\ (-0.82\%)$$
- **Duty Cycle & Ripple Induktor ($L = 10\ \mu\text{H}$)**:
  - $D_{\max}$ @ `4.75 V` = $68.9\%$; $D_{\min}$ @ `20.0 V` = $16.4\%$.
  - Pada kondisi ripple maksimum ($V_{\text{IN}} = 20\text{ V}$): $\Delta I_L = \frac{3.273 \times (1 - 0.164)}{10\ \mu\text{H} \times 500\text{ kHz}} = 0.547\text{ A}_{\text{pp}}$.
  - **Catatan Pasif**: Kapasitansi efektif MLCC `10 µF / 50 V` dan `22 µF / 16 V` turun akibat *DC bias*; kurva pabrikan dan `I_sat / I_rms / DCR` induktor `10 µH` wajib diperiksa di Phase 3.

---

## 3. Resistor Dropper `VDD` pada `CH224K`
- Asumsi `VBUS_PD = 20 V` dan `VDD ≈ 3.3 V`, dengan **2× `510 Ω` `1206` (`0.25 W`) seri** ($R_{\text{total}} = 1020\ \Omega$):
  $$I_{\text{drop}} = \frac{20.0 - 3.3}{1020} = 16.37\text{ mA}, \quad P_{\text{per\_resistor}} = (0.01637)^2 \times 510 = \mathbf{0.137\text{ W}}\ (\text{55\% rating } 0.25\text{ W})$$
  *(Stabilitas `VDD` saat startup & transisi `5 V → 20 V` wajib diverifikasi di prototipe).*

---

## 4. High-Side Shunt (`20 mΩ`) & Kalibrasi `INA226`
- **Shunt**: `20 mΩ`, `1%`, `2512` (`1 W`).
- **Tegangan & Daya Ideal (`3.0 A`)**: $V_{\text{shunt}} = 60.0\text{ mV}$ (di bawah full-scale `±81.92 mV`), $P_{\text{shunt}} = 0.180\text{ W}$ (rating `1 W`, tetap butuh *thermal derating* & *Kelvin pad*).
- **Saturasi ADC**: $I_{\text{ADC\_sat}} = \frac{81.92\text{ mV}}{0.020\ \Omega} = \mathbf{4.096\text{ A}}$.
- **Kalibrasi**: `Current_LSB = 0.125 mA/bit` *(resolusi register, bukan akurasi absolut — akurasi dipengaruhi toleransi shunt 1%, TCR, dan offset `INA226`)* → $\text{CAL} = \mathbf{2048\ (\text{0x0800})}$; `Power_LSB = 3.125 mW/bit`.

---

## 5. Back-to-Back P-MOSFET (`Q1, Q2 = 2× DMP6023LE-13`) & Gate Clamp
Topologi **Common-Source** (`VBUS_PD → Drain1 —|>|— COMMON_S —|<|— Drain2 → VOUT`, `Gate1 = Gate2 = Q_GATE`):
1. **Parameter Datasheet `DMP6023LE-13`**: $V_{\text{DS(max)}} = -60\text{ V}$, $V_{\text{GS(max)}} = \pm 20\text{ V}$, $R_{\text{DS(on)}} \le 35\text{ m}\Omega$ @ $V_{\text{GS}} = -4.5\text{ V}$, $\le 28\text{ m}\Omega$ @ $-10\text{ V}$, **$C_{\text{iss, typ}} = 2.569\text{ nF}$** (`2569 pF`), **$Q_{\text{g, typ}} = 26.5\text{ nC}$** @ `-4.5 V` (**`53.1 nC`** @ `-10 V`).
2. **Gate Clamp (`R_GS = 22 kΩ`, `R_G_pull = 2.2 kΩ`, Zener `BZT52C10` = `10 V`)**:
   - Pada `4.75 V`: $|V_{\text{GS}}| \approx (4.75 - 0.15) \times \frac{22}{24.2} = \mathbf{4.18\text{ V}}$.
   - **Catatan P1-02**: `4.18 V` sedikit di bawah titik uji datasheet `-4.5 V` (`35 mΩ`), sehingga `R_DS(on)` aktual pada mode `5 V` dapat lebih tinggi dari `35 mΩ`.
   - Pada `20.0 V`: Zener menjepit `|V_GS| = 10.0 V` (50% dari batas `±20 V`); $I_{\text{pull}} = 4.48\text{ mA}$; $P_{R\text{pull}} = 44.2\text{ mW}$; $P_Z = 40.3\text{ mW}$.
3. **Estimasi Awal Termal (Asumsi Layout, Belum Tervalidasi)**:
   - Dengan asumsi faktor kenaikan panas `1.35×` (`~47 mΩ`/FET @ `5 V`, `~38 mΩ`/FET @ `12–20 V`) dan `R_θJA ≈ 65 °C/W`: estimasi awal disipasi `~0.34–0.42 W`/FET (`~0.68–0.85 W` total pasangan). Angka ΔT aktual bergantung pada area tembaga PCB `85 × 54 mm` dan wajib diukur pada prototipe.

---

## 6. Estimasi Awal Waktu Hardware Fast-Trip (Belum Tervalidasi)
Proses pemutusan arus oleh `INA226 ALERT` dipisahkan per tahap:
1. **Deteksi `INA226` (`SOL`)**: Pada mode *Continuous* dengan `VSHCT = 140 µs`, `VBUSCT = 140 µs`, `AVG = 1`, `INA226` mengevaluasi *Shunt Over-Limit* setelah konversi shunt (`140 µs`); jarak antar-sampel shunt adalah `280 µs` karena diselingi konversi bus.
2. **Jalur `ALERT → BAT54 → Q3`**: `Q3` mati saat basis terjepit ke `~0.40 V` (`< V_BE 0.65 V`).
3. **Pengosongan Gate `Q1 + Q2`**: Dengan `C_iss, total ≈ 5.14 nF` (`2 × 2.569 nF`) dan total muatan gate **`Q_g, total ≈ 53 nC`** (`@ 4.5 V`) hingga **`106.2 nC`** (`@ 10 V`) yang dibuang lewat `R_GS = 22 kΩ`: waktu turn-off bergantung pada arus discharge aktual (orde ratusan mikrodetik hingga `~1 ms`).
- **Status**: Tidak ada angka waktu trip total yang diklaim sebagai jaminan sebelum **diukur dengan osiloskop pada prototipe**.

---

## 7. Energi Kapasitor Lokal `C_OUT` & Lebar Trace PCB
- **Energi `C_OUT` Lokal (`1.1 µF` @ `20 V`)**: $E_{\text{C\_OUT}} = \frac{1}{2} C V^2 = \mathbf{0.22\text{ mJ}}$. *(Catatan: ini **hanya** energi dari kapasitor lokal `1.1 µF`, **bukan** energi fault total karena sumber PD, kapasitor input, kabel, dan kapasitor beban tetap menyuplai arus selama waktu trip).*
- **Target Awal Trace Daya (`3.0 A`, 1 oz Cu)**: Minimal IPC-2152 `~1.3 mm` → target awal layout **`≥ 2.0 mm`** + *polygon pour*; seluruh jalur termasuk via, pad konektor, dan terminal dievaluasi di Phase 4.
- **Kelvin Sense**: Jalur `IN+` dan `IN-` ditarik dari sisi dalam pad `R_SHUNT` (`2512`) langsung ke `INA226`.
