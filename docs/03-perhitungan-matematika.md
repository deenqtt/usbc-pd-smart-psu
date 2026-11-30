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
- **Analisis Margin Input Minimum 5 V (P1)**:
  - Batas bawah spesifikasi USB-C PD 5 V adalah `4.75 V` (margin nominal `0.25 V` di atas `V_IN(min) = 4.5 V` `SCT2632STER`).
  - Pada beban `VOUT = 5 V / 3.0 A`, jika kabel + konektor memiliki resistansi total $R_{\text{kabel}} \approx 0.10–0.15\ \Omega$, drop tegangan mencapai **$0.30–0.45\text{ V}$** sehingga $V_{\text{IN}}$ di pin `SCT2632STER` bisa turun ke **`4.30–4.45 V`** (di bawah `4.5 V`).
  - *Mitigasi*: Pada beban `3 A`, disarankan kabel USB-C pendek/berkualitas (`≤ 0.08 Ω`), dan uji *dropout / UVLO* buck pada kondisi `5 V / 3 A` menjadi pengujian wajib di prototipe.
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

## 6. Pembuktian Dominasi Hardware `ALERT` atas `GPIO5 = HIGH` & Estimasi Worst-Case Fast-Trip

### 6.1 Rangkaian Pembagi Basis `Q3` (`GPIO5` vs `INA226 ALERT`)
Untuk menjamin `ALERT` selalu mengalahkan `GPIO5 = HIGH` bahkan pada kondisi terburuk, basis `Q3` (`MMBT3904`) menggunakan topologi **2-resistor + pull-down**:
`GPIO5` $\rightarrow$ **`R_BASE1 (4.7 kΩ)`** $\rightarrow$ `NODE_TRIP` (terhubung ke Anoda `BAT54`; Katoda `BAT54` ke `INA226 ALERT`) $\rightarrow$ **`R_BASE2 (4.7 kΩ)`** $\rightarrow$ Basis `Q3`, dengan **`R_PD (10 kΩ)`** dari Basis `Q3` ke `GND`.

1. **Kondisi Normal ON (`GPIO5 = 3.27 V`, `ALERT = Hi-Z`)**:
   - Arus dari `GPIO5` melewati `4.7 kΩ + 4.7 kΩ = 9.4 kΩ` menuju Basis `Q3` ($V_{\text{BE}} \approx 0.65\text{ V}$):
     $$I_{\text{GPIO}} = \frac{3.27 - 0.65}{9400} = 0.279\text{ mA}, \quad I_{\text{R\_PD}} = \frac{0.65}{10000} = 0.065\text{ mA}$$
     $$I_{B\text{(Q3)}} = 0.279 - 0.065 = \mathbf{0.214\text{ mA}}$$
   - Dengan $h_{\text{FE(min)}} = 100$ (`MMBT3904`), kemampuan sink kolektor = $0.214 \times 100 = \mathbf{21.4\text{ mA}} \gg 4.48\text{ mA}$ yang dibutuhkan gate clamp (**saturasi penuh**).
2. **Kondisi Hardware Trip (`GPIO5` macet `HIGH = 3.30 V`, `ALERT = LOW`)**:
   - Arus yang diserap pin `ALERT` `INA226` (dengan $V_{\text{NODE\_TRIP}} \approx 0.45\text{ V}$):
     $$I_{\text{ALERT}} = \frac{3.30 - 0.45}{4700} \approx \mathbf{0.61\text{ mA}}\ (\text{hanya 20\% dari batas sink 3 mA datasheet INA226})$$
   - Pada kasus terburuk ($V_{\text{OL, max(INA226)}} = 0.40\text{ V}$ dan $V_{F\text{, max(BAT54)}} = 0.35\text{ V}$):
     $$V_{\text{NODE\_TRIP(max)}} = 0.40 + 0.35 = 0.75\text{ V}$$
   - Pembagi `R_BASE2 (4.7 kΩ)` dan `R_PD (10 kΩ)` menjepit tegangan Basis `Q3` ke:
     $$V_{\text{Base(Q3), max}} = 0.75\text{ V} \times \frac{10\text{ k}\Omega}{4.7\text{ k}\Omega + 10\text{ k}\Omega} = \mathbf{0.51\text{ V}}\ (\text{tipikal } \approx 0.27\text{ V}) < V_{\text{BE(on)}} \approx 0.65\text{ V}$$
   - **Kesimpulan Analitis**: `Q3` dipastikan **OFF secara hardware** walaupun `GPIO5` tertinggal `HIGH` pada `3.3 V`.

### 6.2 Estimasi Waktu Worst-Case Hardware Fast-Trip (Belum Tervalidasi Osiloskop)
Skenario terburuk: *overcurrent* terjadi **tepat sesudah** sampel shunt selesai diambil:
1. **Latensi Deteksi `INA226` (`SOL`, `VSHCT = 140 µs`, `VBUSCT = 140 µs`, `AVG = 1`)**: Harus menunggu 1 konversi bus + 1 konversi shunt berikutnya = **`280 µs` worst-case** (atau `140 µs` jika konversi shunt baru dimulai).
2. **Respons `ALERT → BAT54 → Q3` OFF**: Orde **`< 5 µs`**.
3. **Pengosongan Gate `Q1 + Q2` (`2× DMP6023LE-13`, `Q_g, total = 53–106 nC`, `R_GS = 22 kΩ`)**:
   - Arus discharge rata-rata melalui `22 kΩ` dari `10 V` menuju plateau/threshold (`~2 V`): $I_{\text{dis}} \approx \frac{5\text{ V}}{22\text{ k}\Omega} \approx 0.23\text{ mA}$ (atau lebih kecil saat `4.18 V`), sehingga waktu cutoff berdasarkan muatan gate (`Q_g`) berada di orde **`~450–900 µs`**.
- **Estimasi Total Worst-Case Analitis**: **`~0.75–1.2 ms`** (*belum merupakan angka terjamin; wajib diukur menggunakan osiloskop pada prototipe*).

---

## 7. Energi Kapasitor Lokal `C_OUT` & Lebar Trace PCB
- **Energi `C_OUT` Lokal (`1.1 µF` @ `20 V`)**: $E_{\text{C\_OUT}} = \frac{1}{2} C V^2 = \mathbf{0.22\text{ mJ}}$. *(Catatan: ini **hanya** energi dari kapasitor lokal `1.1 µF`, **bukan** energi fault total karena sumber PD, kapasitor input, kabel, dan kapasitor beban tetap menyuplai arus selama waktu trip).*
- **Target Awal Trace Daya (`3.0 A`, 1 oz Cu)**: Minimal IPC-2152 `~1.3 mm` → target awal layout **`≥ 2.0 mm`** + *polygon pour*; seluruh jalur termasuk via, pad konektor, dan terminal dievaluasi di Phase 4.
- **Kelvin Sense**: Jalur `IN+` dan `IN-` ditarik dari sisi dalam pad `R_SHUNT` (`2512`) langsung ke `INA226`.
