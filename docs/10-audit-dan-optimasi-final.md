# 10 — Audit Kelistrikan ("Will It Blow Up?"), Verifikasi Datasheet & Optimasi Final (Rev-B.2)

| Item | Nilai |
|---|---|
| Tanggal | 2026-12-17 |
| Revisi | **Rev-B.2** (naik dari Rev-B.1) |
| Dimensi & Stackup | `85.0 × 54.0 mm`, 2-Layer FR-4 1.6 mm, 1 oz Cu, Single-Side SMD (`64 SMD + 3 THT`, `R25/R26` DNP) |
| Gerbang ERC | `kicad-cli sch erc --severity-all` → **0 errors, 0 warnings** |
| Gerbang DRC | `kicad-cli pcb drc --severity-all --schematic-parity` → **0 errors, 0 unconnected, 0 parity errors** *(2 warning `lib_footprint_mismatch` disengaja: thermal via 0.3 mm JLC pada `U2`, `U4`)* |
| Datasheet Primer Diverifikasi | WCH `CH224DS1` v1F + `CH224A` pinout, Diodes `DMP6023LE` (`DS37199`), HJC `HT06P460S` (`C49066909`), TI `INA226` (`SBOS547C` Rev. Aug 2026), TI `TPS54260` (`SLVSA86D`), Littelfuse `SMBJ22A` & `0440005.WRA` |

---

## 1. Executive Verdict — "Will It Blow Up?"

| Kondisi | Rev-B.1 (Sebelum Audit) | **Rev-B.2 (Setelah Optimasi)** |
|---|---|---|
| **Apakah meledak / terbakar?** | **TIDAK meledak**, tetapi menyimpan **4 cacat fungsional/reliabilitas kritis** (1 bug PD `Rd = 2.55 kΩ`, 0 stok JLCPCB `CH224K`/`DMP6023LE`, margin fasa buck marginal `38.5°`, serta tanpa fuse input & tanpa proteksi `dV/dt` INA226) | **NO — AMAN & PRODUCTION-READY** (seluruh cacat kritis ditutup dengan bukti matematis & datasheet primer, 100% komponen aktif in-stock di JLCPCB) |

### 6 Masalah Nyata yang Ditemukan & Ditutup di Rev-B.2

1. **Bug Kritis USB-C `Rd = 2.55 kΩ` (`R25/R26`) — DITUTUP**:
   - Pemeriksaan langsung skematik resmi **WCH `CH224DS1` v1F §6.1–6.2** (hal. 4–5) membuktikan bahwa `CH224K` dan `CH224A` **mengintegrasikan pull-down `5.1 kΩ` (`Rd`) internal** pada `CC1`/`CC2` (berbeda dengan `CH224D` dan `CH221K` yang pada halaman sama menggambar resistor eksternal `5.1 kΩ`).
   - Memasang `R25/R26 = 5.1 kΩ` secara paralel menghasilkan $R_{d,\text{eff}} = 5.1\text{ k}\Omega \parallel 5.1\text{ k}\Omega = \mathbf{2.55\text{ k}\Omega}$, jatuh di zona ilegal di antara `Ra` (`0.8–1.2 kΩ`) dan `Rd` (`4.59–5.61 kΩ` ±10%). Charger USB-C PD ketat (Apple, Anker, UGREEN, port laptop) dapat menolak menyalakan 5 V atau gagal negosiasi PD.
   - **Perbaikan**: `R25` dan `R26` diberi status **`DNP` (`Do Not Populate`)** di skematik & PCB (pad 0603 dipertahankan untuk debug/rework, dikeluarkan dari BOM & CPL).
2. **Ketersediaan Stok JLCPCB & Migrasi Aman `U1` (`CH224K` → `CH224A`) + `Q1/Q2` (`DMP6023LE-13` → `HT06P460S`) — DITUTUP**:
   - `CH224K` (`C970725`) dan `DMP6023LE-13` (`C154901`) **stok 0** di JLCPCB.
   - **`U1` → `WCH CH224A` (`C42459160`, >46k stok, ESSOP-10 pin-kompatibel)**: Pin 1 pada `CH224A` adalah **`VHV`** (input LDO tegangan tinggi hingga 30 V, **bukan** shunt regulator 3.3 V seperti `CH224K`), dan Pin 8 (`VBUS`) wajib terhubung ke `VHV`. Jika `CH224A` dipasang pada skematik Rev-B.1 tanpa modifikasi, `R3` (10 kΩ ke Pin 1) akan menyuntikkan **20 V ke GPIO ESP32-C3**!
   - **Perbaikan**: (a) `R3` dipindah dari Pin 1 ke **`3V3_LOGIC`**; (b) `U1.8 (VBUS)` disambungkan ke `U1.1` (`CH224_VHV`); (c) `C1` ditingkatkan menjadi **`1 µF 50 V`** (`C15849` BASIC); (d) `R1/R2` diubah dari `510 Ω` → **`10 Ω` 1206** (`C17903` BASIC) sebagai filter RC `20 Ω / 1 µF` ($f_c \approx 8\text{ kHz}$), **menghapus 273 mW panas buangan permanen** pada profil 20 V!
   - **`Q1/Q2` → `HT06P460S` (`C49066909`, SOT-223 drop-in, >2.2k stok)**: `-60 V / -8 A`, $V_{GS} = \pm 20\text{ V}$, $R_{DS(on)} = 26\text{ m}\Omega\text{ @}-10\text{ V}$, $V_{GS(th)} \approx -1.5\text{ V}$ (logic-level), $Q_g = 37.6\text{ nC}$ (**29% lebih cepat turn-off** daripada `DMP6023LE-13` `53.1 nC`), $P_D = 3\text{ W}$ (vs 2 W). Pinout SOT-223 identik (`1=G, 2/Tab=D, 3=S`), sehingga `DMP6023LE-13` tetap kompatibel 100% sebagai alternatif drop-in.
3. **Solusi Kebutaan Tegangan Pre-Switch `VBUS_PD` — DITUTUP**:
   - Di Rev-B.1, `U3.8 (INA226 Vbus)` terpasang di `VOUT` (setelah `Q1/Q2`), sehingga saat output OFF MCU tidak bisa memverifikasi tegangan kontrak PD aktual sebelum menyalakan beban.
   - **Perbaikan**: `PD_CFG1` dipindah dari `U4.18 (IO0)` ke **`U4.7 (IO8)`** (menghapus `R17` redundan karena `R3` 10 kΩ ke `3V3_LOGIC` sekaligus memenuhi strap `IO8=HIGH` untuk USB Download Mode dan default aman `CFG1=HIGH → 5 V`). Pin **`U4.18 (IO0 / ADC1_CH0)`** yang bebas kini membaca `VBUS_PD` melalui pembagi **`R27 = 100 kΩ 1%`**, **`R28 = 10 kΩ 1%`**, dan filter **`C18 = 100 nF 50 V`** (semua JLCPCB Basic Part).
   - Rasio pembagi $1/11$: `5 V → 0.455 V`, `20 V → 1.818 V` (tengah rentang linear `ADC_ATTEN_DB_12` ESP32-C3), dan saat lonjakan penuh TVS **`35.5 V → 3.227 V` (< `3.3 V` VDD, 100% tahan surge tanpa overvoltage GPIO)**.
4. **Proteksi Arus Lebih Input (`F1`) & Proteksi `dV/dt` INA226 (`R29/R30`) — DITUTUP**:
   - Ditambahkan fuse fast-acting **`F1` (`5 A / 63 V DC`, `1206`, Littelfuse `0440005.WRA` / `C1972666`)** tepat di belakang `J1` **sebelum `D1`**, sehingga kegagalan short pada `D1` atau retaknya MLCC `C2/C3` memutus input dengan aman (`63 V DC` > clamp TVS `35.5 V`).
   - Sesuai **TI `INA226` Datasheet `SBOS547C` §6.4.2**, hubung singkat keras tanpa elektrolit besar dapat memicu ESD internal akibat `dV/dt` tinggi; ditambahkan resistor seri **`R29 = 10 Ω`** dan **`R30 = 10 Ω`** (`0603` BASIC) pada jalur Kelvin `IN+`/`IN−` (galat offset akibat $I_{OS} = 1\ \mu\text{A}$ hanya $10\ \mu\text{V} = 0.5\text{ mA}$, dapat diabaikan).
5. **Optimasi Stabilitas Loop Buck `TPS54260DGQ` (`R6`, `C7`) — DITUTUP**:
   - Pada Rev-B.1 (`R6 = 15 kΩ`, `C7 = 3.3 nF`, `C8 = 100 pF`), dengan derating bias DC MLCC ($C_{out,\text{eff}} \approx 25\text{–}35\ \mu\text{F}$), frekuensi crossover terdorong ke `54–76 kHz` sehingga **phase margin turun ke `38.5°–50.1°`** (marginal terhadap beban burst Wi-Fi ESP32-C3).
   - **Perbaikan**: `R6` → **`10 kΩ`** (`C25804` BASIC) dan `C7` → **`4.7 nF`** (`C53987` BASIC). Phase margin naik menjadi **`60.0°–69.9°`** di seluruh rentang $C_{out} = 25\text{–}55\ \mu\text{F}$ sekaligus **menghemat 2 baris BOM unik**!
6. **Optimasi Layout PCB 2-Layer (Jalur 3 A Tanpa Via & GND Plane Utuh) — DITUTUP**:
   - Jalur daya 3 A `VBUS_PD` (`J1 → F1 → D1 → R24.1`) kini **100% di `F.Cu` selebar `1.6 mm` dengan 0 via** (ΔT < 7 °C @ 3 A), menghapus jalur diagonal `1.0 mm` lama di `B.Cu` sehingga **GND plane `B.Cu` utuh tanpa belahan**.
   - Jalur `VBUS_PD` ke buck diperlebar dari `0.20 mm` → `0.35–0.50 mm`, plus **+12 via stitching GND** (`0.6/0.3 mm`) terverifikasi clearance penuh.

---

## 2. Verifikasi Matematika & Datasheet Independen

### 2.1 SOA & Pemanasan Transien MOSFET (`Q1/Q2`) Saat Hard Short 20 V / 3 A

Pada topologi back-to-back common-source (`Q1` drain=`VBUS_SHUNT`, `Q2` drain=`VOUT`):
- Saat short keras di `J3` (`VOUT = 0 V`), **`Q2` menanggung penuh $V_{DS} = -20\text{ V}$** saat mode linear turn-off (body diode `Q1` tetap konduksi maju ~0.8 V).
- Gate pull-up turn-off: `R10 = 22 kΩ`, clamp zener `D3 = 10 V`, `V_plateau ≈ 3.1 V`.
- **Worst-case dengan `DMP6023LE-13`** ($Q_g = 53.1\text{ nC}$, $Q_{gd} = 12.6\text{ nC}$):
  - Arus pengosongan Miller: $I_{\text{dis}} = 3.1\text{ V} / 22\text{ k}\Omega = 141\ \mu\text{A}$
  - Durasi Miller + fall: $t_{\text{miller}} = 12.6\text{ nC} / 141\ \mu\text{A} = 89\ \mu\text{s}$; total waktu linear $t_{\text{lin}} \approx \mathbf{176\ \mu\text{s}}$
  - Dari kurva **Figure 13 Transient Thermal Resistance** (`DS37199` hal. 5): untuk single pulse $t_1 = 200\ \mu\text{s}$, $r(t) \approx 0.0042 \Rightarrow Z_{\theta JA}(200\ \mu\text{s}) = 0.0042 \times 101 = \mathbf{0.424\text{ °C/W}}$.
  - Dari kurva **Figure 12 SOA** (`DS37199` hal. 4) pada $V_{DS} = 20\text{ V}$: batas arus $I_{D,\max} \approx \mathbf{25\text{ A}}$ (@ 100 µs) dan **8 A** (@ 1 ms).

| Skenario Short (`20 V`) | $P_{\text{peak}}$ | $P_{\text{avg}}$ (segitiga) | Energi $E_{\text{sw}}$ | $\Delta T_j$ Pulsa (`DMP6023LE`) | $\Delta T_j$ Pulsa (`HT06P460S`, $Q_g$ −29%) | Status SOA |
|---|---|---|---|---|---|---|
| **Nominal PD 3.0 A** | 60 W | 30 W | 5.27 mJ | **+12.7 °C** | **+9.0 °C** | ✅ Margin > 4× |
| **Charger 100W 5.0 A** | 100 W | 50 W | 8.78 mJ | **+21.2 °C** | **+15.0 °C** | ✅ Margin > 2.5× |
| **Spike MLCC 10.0 A** | 200 W | 100 W | 17.57 mJ | **+42.4 °C** | **+30.1 °C** | ✅ $T_j < 90\text{ °C} \ll 150\text{ °C}$ |

- **Steady-state 3 A kontinu** ($R_{DS(on),\text{hot}} \approx 1.25 \times$ @ 80 °C, $R_{\theta JA} \approx 75\text{ °C/W}$):
  - `20 V` ($V_{GS} = -10\text{ V}$): $P_{\text{each}} \approx 3^2 \times 32.5\text{ m}\Omega = \mathbf{293\text{ mW}}$ ($\Delta T \approx +22\text{ °C}$).
  - `5 V` ($V_{GS} = -4.23\text{ V}$): $P_{\text{each}} \approx 3^2 \times 43.8\text{ m}\Omega = \mathbf{394\text{ mW}}$ ($\Delta T \approx +30\text{ °C}$).
- **Mitigasi Inrush Beban Kapasitif**: Karena turn-on gate cepat ($R_{11} = 2.2\text{ k}\Omega \Rightarrow t_{\text{on}} \approx 5\text{–}10\ \mu\text{s}$), beban kapasitif besar ($> 100\ \mu\text{F}$) dapat memicu nuisance OCP trip. Mitigasi wajib di firmware: gunakan urutan blanking singkat (`VSHCT = 588 µs` atau baca `VBUS_ADC` pre-switch + aktifkan latch OCP setelah settle awal `≤ 1 ms`, lalu kembali ke mode cepat `0x4005` / `140 µs` shunt-only untuk proteksi short < 0.4 ms).

### 2.2 Margin Surge `D1 (SMBJ22A)` vs `INA226`

- `D1 (SMBJ22A)`: $V_{RWM} = 22\text{ V}$, $V_{BR} = 24.4\text{–}26.9\text{ V}$, $V_C = \mathbf{35.5\text{ V}}$ @ $I_{PP} = 16.9\text{ A}$ (600 W, 10/1000 µs).
- `U3 (INA226)`: operasi `0–36 V`, **abs max `-0.3…+40 V`**, batas arus clamp input **`±5 mA`** (`SBOS547C` §5.1).
- Margin tegangan: $40.0 - 35.5 = \mathbf{+4.5\text{ V}}$ di bawah abs max (`+0.5 V` di bawah batas operasi 36 V).
- Dengan **`R29 = R30 = 10 Ω`** pada `IN+`/`IN−` (sesuai `SBOS547C` §6.4.2), proteksi terhadap pemicuan ESD internal akibat `dV/dt` saat hard short terpenuhi hingga penuh rating 40 V, sedangkan galat shunt hanya $I_{OS} \cdot 10\ \Omega \approx 10\ \mu\text{V}$ (`0.5 mA`).

### 2.3 Stabilitas Loop, Termal & EN Clamp Buck `TPS54260DGQ`

- **Output voltage**: $V_{\text{out}} = 0.8 \times (1 + 68\text{k}/22\text{k}) = \mathbf{3.273\text{ V}}$ (−0.8% dari 3.3 V, valid untuk ESP32-C3 `3.0–3.6 V`).
- **Kompensasi Tipe 2A (TI `SLVSA86D` Eq. 42–48, $g_{m,ea} = 310\ \mu\text{S}$, $g_{m,ps} = 10.5\text{ S}$, $f_{sw} = 490\text{ kHz}$)**:

| Konfigurasi COMP | $C_{out,\text{eff}}$ | $f_{co}$ | $f_{sw}/f_{co}$ | $f_z$ | $f_{p,hf}$ | **Phase Margin** |
|---|---|---|---|---|---|---|
| Rev-B.1 (`15k / 3.3n / 100p`) | 25 µF (derated) | 76.0 kHz | 6.4 | 3.22 kHz | 106 kHz | ⚠️ **38.5°** |
| Rev-B.1 (`15k / 3.3n / 100p`) | 35 µF | 54.3 kHz | 9.0 | 3.22 kHz | 106 kHz | 50.1° |
| **Rev-B.2 (`10k / 4.7n / 100p`)** | **25 µF** | **50.7 kHz** | **9.7** | **3.39 kHz** | **159 kHz** | ✅ **60.0°** |
| **Rev-B.2 (`10k / 4.7n / 100p`)** | **35 µF** | **36.2 kHz** | **13.5** | **3.39 kHz** | **159 kHz** | ✅ **66.0°** |
| **Rev-B.2 (`10k / 4.7n / 100p`)** | **45 µF** | **28.1 kHz** | **17.4** | **3.39 kHz** | **159 kHz** | ✅ **68.7°** |

- **EN Clamp (`R23 = 10 kΩ`, `D6 = BZT52C3V6`)**:
  - Pada `20 V`: $I_{R23} = (20 - 3.6)/10\text{k} = 1.64\text{ mA}$, $P_{R23} = 26.9\text{ mW}$ (27% rating 0603 `100 mW`), $P_{D6} = 5.9\text{ mW}$ (1.2% rating SOD-123F `500 mW`), $V_{EN} = 3.6\text{ V} < 5.0\text{ V}$ abs max ✅.
- **Disipasi Termal Buck (`20 V → 3.27 V`, beban puncak Wi-Fi `0.38–0.50 A`)**:
  - $P_{IC} = 82\text{–}97\text{ mW}$ ($\Delta T_j \approx +3.3\text{–}3.9\text{ °C}$ dengan PowerPAD + 6 thermal via 0.3 mm, $R_{\theta JA} \approx 40\text{ °C/W}$), $P_{D5} = 143\text{–}188\text{ mW}$, efisiensi $\approx \mathbf{84\%}$ ✅.

### 2.4 Catu `U1 (CH224A)` vs Dropper `CH224K`

- Pada Rev-B.1 (`CH224K` + `R1/R2 = 510 Ω`): arus shunt `16.37 mA @ 20 V` membuang `137 mW` per resistor 1206 (55% rating, `273 mW` total panas terus-menerus).
- Pada Rev-B.2 (`CH224A` + `R1/R2 = 10 Ω` + `C1 = 1 µF 50 V`): `CH224A` menggunakan LDO HV internal ($I_{VHV} \approx 1\text{–}2\text{ mA}$), sehingga $P_{R1} = P_{R2} < 0.04\text{ mW}$ (**eliminasi panas dropper 99.9%**!).

---

## 3. Ringkasan Perubahan Pinout ESP32-C3 (Untuk Firmware Rev-B.2)

| Pin `U4` | GPIO | Rev-B.1 | **Rev-B.2** | Catatan Firmware |
|---|---|---|---|---|
| Pin 7 | `IO8` | `STRAP_IO8` (NC/pull-up) | **`PD_CFG1`** | Pulled HIGH by `R3 (10 kΩ → 3V3_LOGIC)` → aman 5 V saat boot & memenuhi strap `IO8=1` untuk USB download mode |
| Pin 18 | `IO0` (`ADC1_CH0`) | `PD_CFG1` | **`VBUS_ADC`** | Pembagi `100k/10k` + `100nF` ($V_{\text{BUS}} = 11.0 \times V_{\text{ADC}}$). Baca **sebelum** mengaktifkan `LOAD_EN`! |
| Pin 16 | `IO2` | `STRAP_IO2` | `STRAP_IO2` | Tetap pull-up `R16 (10 kΩ)` untuk SPI Flash boot |
| Pin 3 | `IO4` | `PD_PG` | `PD_PG` | Tetap |
| Lainnya | `IO1,3,5,6,7,9,10,18,19,20,21` | Sama | **Sama** | 100% kompatibel |

---

## 4. Artefak Ekspor & Gerbang Verifikasi Final

- **Skematik & PCB**: [`hardware/usbc_pd_smart_psu.kicad_sch`](../hardware/usbc_pd_smart_psu.kicad_sch), [`hardware/usbc_pd_smart_psu.kicad_pcb`](../hardware/usbc_pd_smart_psu.kicad_pcb)
- **Gerber + Excellon Drill JLCPCB**: [`manufacturing/gerber/`](../manufacturing/gerber/) & [`manufacturing/usbc_pd_smart_psu_rev-b2_gerber.zip`](../manufacturing/usbc_pd_smart_psu_rev-b2_gerber.zip)
- **Pick & Place Raw (`pos.csv`)**: [`hardware/exports/pos.csv`](../hardware/exports/pos.csv) (`67` komponen terpasang: `64 SMD + 3 THT`, `R25/R26` DNP dikecualikan)
- **Model 3D & Render**:
  - [`hardware/exports/usbc_pd_smart_psu.glb`](../hardware/exports/usbc_pd_smart_psu.glb) (untuk Blender marketing)
  - [`hardware/exports/usbc_pd_smart_psu.step`](../hardware/exports/usbc_pd_smart_psu.step) (CAD mekanikal)
  - [`hardware/exports/pcb_top.png`](../hardware/exports/pcb_top.png), [`hardware/exports/pcb_bottom.png`](../hardware/exports/pcb_bottom.png), [`hardware/exports/pcb_iso.png`](../hardware/exports/pcb_iso.png)
- **Verifikasi CLI Final**:
  - `kicad-cli sch erc hardware/usbc_pd_smart_psu.kicad_sch --severity-all` → **0 errors, 0 warnings**
  - `kicad-cli pcb drc hardware/usbc_pd_smart_psu.kicad_pcb --severity-all --schematic-parity` → **0 errors, 0 unconnected, 0 schematic parity issues**
