# 06 — Audit Teknis: Datasheet, Math, Logic, Safety & PCB (Rev-B)

**Dokumen audit teknis independen** yang memverifikasi desain Rev-B terhadap **datasheet resmi pabrikan** dan mengukur **geometri PCB aktual** — bukan hanya kebersihan ERC/DRC.

| Item | Nilai |
|---|---|
| Tanggal audit | 2026-12-03 |
| Baseline | Working tree di atas commit `b546302` (P0-1 TPS54260 sudah diterapkan, **belum di-commit**) |
| Tool | `kicad-cli 9.0.9` (ERC, DRC, BOM, netlist) + parsing langsung `.kicad_sch` / `.kicad_pcb` + render SVG→PNG untuk inspeksi visual |
| Cakupan | Rating komponen vs datasheet (§2), math & logic & safety (§3), geometri PCB (§4), prioritas temuan (§5), **analisis mekanikal & orientasi OLED (§7)** |
| Datasheet yang dibaca | WCH CH224 (v1F/DS1), TI TPS54260 (SLVSA86D), TI INA226 (SBOS547), Diodes DMP6023LE (DS37199), Espressif ESP32-C3-WROOM-02 (v1.7), Littelfuse/YAGEO SMBJ series |
| Sifat pekerjaan | Read-only — tidak ada berkas desain yang diubah |
| Hubungan dengan dokumen lain | Melengkapi & mengoreksi [`05-audit-komprehensif-rev-b.md`](05-audit-komprehensif-rev-b.md); temuan di sini yang paling baru |

> **Catatan metode**: server MCP KiCad tidak tersedia di environment audit ini. Verifikasi dilakukan dengan `kicad-cli` CLI + parsing file + render gambar, yang mencakup seluruh kapabilitas yang dibutuhkan (ERC, DRC, netlist, pengukuran lebar trace per net, via, zone, keepout, panjang rute).

> ⚠️ **ERRATUM (revisi #1, 2026-12-03)** — dua rekomendasi di versi pertama dokumen ini **salah dan sudah dibatalkan**:
> 1. **§3.3 L-2**: anjuran menukar `R10 = 2.2 kΩ` / `R11 = 22 kΩ` **batal**. Gate drive adalah pembagi tegangan; nilai tersebut menghasilkan \|V<sub>GS</sub>\| = 0.42 V @4.75 V dan **MOSFET tidak akan pernah menyala**. Nilai sekarang (`22 k` / `2.2 k`) **sudah benar**.
> 2. **§3.3 L-3**: nilai `R13 = 10 kΩ` / `R14 = 22 kΩ` **salah** (menghasilkan 0.516 V, bukan 0.375 V). Yang benar: `R13 = R14 = 10 kΩ`.
>
> Temuan lain (§2, §3.1, §3.2, §4, §7) tidak terpengaruh koreksi ini.

---

## 1. Fungsi & Kegunaan Project

### 1.1 Produk

**Programmable USB-C PD mini bench power supply** berukuran kartu nama (**85 × 54 mm**, 2-layer FR-4 1.6 mm). Mengubah charger/powerbank **USB-C Power Delivery** menjadi sumber tegangan profil tetap **5 / 9 / 12 / 15 / 20 V** (hingga **3 A**) dengan **e-fuse overcurrent cutoff** (`OCP LIMIT` 100 mA – 3 A) dan monitoring **V / I / P** real-time di OLED 0.96".

Bukan *constant-current regulator*, bukan *buck/boost* kontinu. Fitur batas arus bekerja sebagai **ambang trip** (memutus output penuh → `TRIPPED_LATCHED`), bukan menurunkan tegangan untuk menjaga arus konstan.

### 1.2 Tiga pemakaian nyata

| # | Skenario | Cara pakai | Nilai |
|---|---|---|---|
| 1 | **Safe bring-up board baru** | Set 12 V + limit **150 mA**, sambung ke DUT | Jika ada short, output trip dalam ~0.5 ms sebelum DUT terbakar |
| 2 | **Pengganti adaptor meja** | Set 12 V + limit 2 A | Uji relay, LED strip, kipas, router tanpa PSU besar |
| 3 | **Power profiling** | Set 5 V + limit 500 mA, pantau arus | Ukur konsumsi ESP32/sensor saat sleep vs Wi-Fi aktif |

### 1.3 Penilaian

Arsitektur **tepat sasaran**: TVS → shunt → back-to-back P-MOSFET → INA226 `ALERT` → driver NPN, ditambah back-to-back yang memblokir *back-feed*. Dokumentasi jujur soal batasan (FMEA menandai "Belum diverifikasi" dan "Limitasi Desain", bukan mengklaim semua aman).

**Konsep: sound. Eksekusi: belum.** Tiga cacat blocker fabrikasi + satu cacat ampasitas termal masih ada, dan **semuanya lolos ERC/DRC**.

---

## 2. Verifikasi Datasheet Komponen

Seluruh rating yang dipakai di `docs/03` dicek ulang ke datasheet pabrikan.

### 2.1 Tabel verifikasi

| Ref | Komponen | Klaim di dokumen | Datasheet asli | Status |
|---|---|---|---|---|
| **U1** | CH224K — VDD | Shunt ~3.3 V, abs max **3.7 V** | Internal regulator V<sub>LDO</sub> = **3.24 / 3.3 / 3.36 V**; VDD operasi **3.0–3.6 V**; I<sub>LDO</sub> (draw on VDD) **0–30 mA**; P<sub>D</sub> max **400 mW**; T<sub>A</sub> max 90 °C | ⚠️ abs max sebenarnya **3.6 V**, bukan 3.7 V |
| **U1** | CH224K — GND | Net `GND` = pin 11 (EPAD) | Datasheet §4.3: **"Pin 0 — GND. Ground. Heat dissipation EPAD."** Satu-satunya GND | ✅ logika benar — **tetapi lihat P0-A (tidak ada pad)** |
| **U1** | CH224K — CFG | CFG1 pull-up 10 kΩ ke VDD; CFG2/3 ≤ 3.7 V | V<sub>IOCC</sub> (CC1/CC2/**CFG1**) abs max **8 V**; V<sub>IOHV</sub> (CFG+VBUS HV) **13.5 V**; V<sub>IOUX</sub> (DP/DM/CFG2/CFG3) **VDD+0.5 V** | ✅ aman untuk GPIO 3.3 V |
| **U1** | CH224K — PD-only | DP=DM disatukan, pin 8 (VBUS) NC | §5.5: *"the DP pin on CH224 is required to be shorted to the DM… For CH224K, the VBUS pin **can be NC**"* | ✅ sesuai manual resmi |
| **U1** | CH224K — truth table | 1XX=5V, 000=9V, 001=12V, 011=15V, 010=20V | **Identik** (§5.2.2) | ✅ |
| **U2** | TPS54260 — rating | VIN 3.5–60 V, 2.5 A, V<sub>REF</sub> 0.8 V | **Cocok 100%** (I<sub>LIM</sub> 3.5–6.1 A, D<sub>max</sub> 98%) | ✅ |
| **U2** | TPS54260 — EN abs max | **5 V** | Abs max table: `EN –0.3 … 5 V`; source current EN 100 µA | ✅ **P0-1 adalah temuan valid** |
| **U2** | R_T = 240 kΩ → 500 kHz | 500 kHz | EC table: R_T 200 kΩ → f<sub>SW</sub> **450 / 581 / 720 kHz**; TI SLVA412: **237 kΩ = 500 kHz** | ✅ 240 kΩ tepat |
| **U2** | C_SS 4.7 nF ≈ **3.5 ms** | 3.5 ms | SS/TR charge current **2 µA typ** → t = 4.7 nF × 0.8 V / 2 µA = **1.88 ms** | ❌ dokumen salah ~2× |
| **U3** | INA226 — rating | 36 V op / 40 V abs max, shunt ±81.92 mV | Abs max: V<sub>VS</sub> 6 V, **V<sub>IN±</sub> common-mode −0.3…40 V**, V<sub>VBUS</sub> −0.3…40 V, I<sub>IN</sub> 5 mA; bus range **0–36 V**; shunt **±81.9175 mV**; V<sub>OS</sub> ±2.5/±10 µV | ✅ |
| **U3** | CAL / Power_LSB | CAL 2048, I<sub>LSB</sub> 0.125 mA, P<sub>LSB</sub> 3.125 mW | CAL = 0.00512/(I<sub>LSB</sub>·R<sub>SHUNT</sub>) = **2048**; P<sub>LSB</sub> = 25·I<sub>LSB</sub> = **3.125 mW** | ✅ |
| **U3** | Config `0x4007` | AVG=1, VBUSCT=140 µs, VSHCT=140 µs, continuous | Bit14=1 + AVG 000 + VBUSCT 000 + VSHCT 000 + MODE 111 = **0x4007** | ✅ |
| **Q1/Q2** | DMP6023LE-13 | −60 V, ±20 V, 35 mΩ @ −4.5 V, 28 mΩ @ −10 V, Q<sub>g</sub> 26.5/53.1 nC, C<sub>iss</sub> 2569 pF | **Identik**. Tambahan penting: **V<sub>GS(th) max = 3 V**, R<sub>θJA</sub> ≈ 65 °C/W, P<sub>D</sub> 2 W | ✅ (lihat P1-B soal overdrive) |
| **U4** | ESP32-C3-WROOM-02 | Pinout GPIO0/1/2/3/4/5/6/7/8/9/10/18/19/20/21 | Table 3-1: 1=3V3, 2=EN, 3=IO4, 4=IO5, 5=IO6, 6=IO7, 7=IO8, 8=IO9, 9/19=GND, 10=IO10, 11=IO20, 12=IO21, 13=IO18, 14=IO19, 15=IO3, 16=IO2, 17=IO1, 18=IO0 — **19/19 pin cocok** | ✅ |
| **D1** | SMBJ22A | V<sub>RWM</sub> 22 V, V<sub>BR</sub> 24.4–26.9 V, V<sub>C</sub> 35.5 V @ 16.9 A, 600 W | **Identik** (10/1000 µs) | ✅ |
| **J1** | HRO TYPE-C-31-M-12 | 20 V / 5 A, 16P | Tidak ada datasheet pabrikan yang dapat diverifikasi publik | ⚠️ belum terverifikasi |
| **L1** | Wuerth MAPI-5030 10 µH | I<sub>sat</sub> ≥ 1.5 A | Tidak diverifikasi. Catatan: beban rail 3V3 hanya ~380 mA puncak → sangat longgar | ⚠️ cukup, angka belum dicek |

### 2.2 Kesimpulan bagian datasheet

Pemilihan komponen dan rating yang dipakai dalam kalkulasi **mayoritas benar dan konsisten**. Yang salah hanya **dua angka di dokumen** (abs-max CH224K dan soft-start buck) — bukan rating komponen di rangkaian.

Temuan blocker (P0-A, P0-B) **bukan** soal pemilihan part, melainkan **ketidaklengkapan implementasi terhadap datasheet**: EPAD GND tidak punya pad dan Rd CC tidak dipasang.

---

## 3. Audit Kelistrikan, Matematika & Logika

### 3.1 Yang sudah benar (jangan diubah)

| Item | Perhitungan | Hasil | Verdict |
|---|---|---|---|
| Feedback divider | 0.8 × (1 + 68k/22k) | **3.2727 V** (−0.82% vs 3.3 V) | ✅ di dalam 3.0–3.6 V ESP32-C3 |
| Duty cycle | 3.273/4.75 → 3.273/20.0 | 68.9% @5 V / 16.4% @20 V | ✅ |
| Ripple induktor @20 V | V<sub>out</sub>(1−D)/(L·f) = 3.273×0.836/(10µ·500k) | **0.547 A<sub>pp</sub>** | ✅ |
| Beban induktor puncak | 0.38 A + 0.27 A | 0.65 A | ✅ jauh di bawah I<sub>sat</sub> |
| Shunt @3 A | 60 mV, P = I²R = 0.180 W | rating 1 W | ✅ sisa 5.5× |
| ADC saturasi | 81.92 mV / 20 mΩ | **4.096 A** | ✅ > 3 A |
| Resolusi OCP | 2.5 µV / 20 mΩ | 0.125 mA/bit | ✅ |
| Register `Alert Limit` | I<sub>OCP</sub> × 0.020 / 2.5 µV | 100 mA→800, 3.0 A→24000 | ✅ seluruh 8 baris benar |
| Dropper CH224K | (20 − 3.3)/1020 = **16.37 mA**; P/resistor = 0.137 W | 55% rating 1206 0.25 W | ✅ |
| Gate drive @5 V | 4.75 × 22/24.2 = **−4.23 V** | vs V<sub>GS(th) max</sub> 3 V | ✅ (margin overdrive tipis) |
| Clamp @20 V | \|V<sub>GS</sub>\| = 10 V; P<sub>Z</sub> = 40 mW; P<sub>R11</sub> = 45 mW | rating 500 mW / 125 mW | ✅ |
| Dominasi ALERT (tipikal) | (0.20 + 0.25) × 10/14.7 = **0.31 V** | < V<sub>BE</sub> 0.65 V | ✅ (lihat L-3 untuk worst-case) |
| I<sub>B</sub> Q3 normal | (3.27 − 0.65)/9.4k − 0.65/10k = **0.214 mA** | hFE 100 → 21 mA ≫ 4.5 mA | ✅ saturasi penuh |
| Kelvin tap shunt | IN+/IN− dari sisi dalam pad 2512 | — | ✅ |
| Back-to-back blocking | Source-source tied, body diode saling meniadakan dua arah | — | ✅ topologi benar |

### 3.2 Tiga kesalahan matematika di dokumen lama

#### M-1 — "Disipasi CH224K ±273 mW (68% dari 400 mW)" — salah alamat

273 mW adalah disipasi **dua resistor dropper**, bukan chip:

$$P_{R1+R2} = (20 - 3.3) \times 16.37\text{ mA} = 273\ \text{mW} \quad\text{(di resistor)}$$
$$P_{CH224K} = V_{VDD} \times I = 3.3\text{ V} \times 16.37\text{ mA} = \mathbf{54\ mW}\ (13.5\%\ \text{dari } 400\ \text{mW})$$

Jadi P2-4 di dokumen lama **bukan margin tipis**. Yang benar-benar marginal: **R1/R2 di 137 mW pada 1206 0.25 W (55%)**, dan rating itu turun derating di ambient >60 °C.

Catatan tambahan: total 327 mW terbuang terus-menerus saat profil 20 V aktif. Ini konsekuensi tak terhindarkan dari dropper resistor; LDO tidak lebih baik.

#### M-2 — Soft-start buck: 3.5 ms → **1.88 ms**

I<sub>SS(typ)</sub> = **2 µA** (bukan 5 µA):

$$t_{SS} = \frac{C_{SS} \times V_{REF}}{I_{SS}} = \frac{4.7\text{ nF} \times 0.8\text{ V}}{2\ \mu\text{A}} = \mathbf{1.88\ ms}$$

#### M-3 — Estimasi fast-trip 0.75–1.2 ms terlalu pesimis

Dokumen memakai arus pengosongan berbasis R = 22 kΩ (0.23 mA) → 450–900 µs. Dengan **Q<sub>g</sub> nyata** (Q<sub>g</sub> = 53.1 nC @ −10 V per FET, 106 nC untuk dua FET) dan fakta bahwa FET sudah mati begitu \|V<sub>GS</sub>\| turun di bawah 3 V:

| Tahap | Estimasi |
|---|---|
| Latensi deteksi INA226 (1× bus + 1× shunt @140 µs) | **280 µs** |
| Respons ALERT → BAT54 → Q3 | < 5 µs |
| Pengosongan gate dari −10 V ke −3 V (~32 nC, ~0.3 mA rata-rata) | **~110–150 µs** |
| **Total realistis** | **≈ 0.42 ms** (worst-case ~0.6 ms) |

### 3.3 Temuan logika schematic **baru** (tidak ada di `docs/05`)

#### L-1 — `INA226 VBUS` membaca sisi **input**, bukan output ⚠️ penting

Netlist: `VBUS_SHUNT = Q1.2(D) + R_SHUNT.2 + U3.8(Vbus) + U3.9(Vin−)`.

Pin `Vbus` INA226 berada di **drain Q1 — sebelum MOSFET**, bukan di `VOUT`. Konsekuensi:

1. **Saat output OFF**, OLED tetap menampilkan `12.02 V` padahal VOUT = 0 V.
2. **Saat berbeban**, tampilan over-read sebesar (20 mΩ + 2 × 35 mΩ) × 3 A = **0.27 V**. Di profil 5 V, layar menunjukkan 5.00 V sementara DUT benar-benar menerima **4.73 V**.

Untuk alat *bring-up* ini berbahaya secara persepsi: user menyetel 5 V, DUT dapat 4.73 V, dan user tidak punya cara melihatnya.

**Perbaikan:** pindahkan net `Vbus` ke `VOUT` (20 V, masih di dalam 36 V INA226). `IN+`/`IN−` tidak berubah. Validasi rentang PD di firmware tetap bisa memakai `VOUT` saat output ON, dan `VBUS_SHUNT` bila perlu status pre-switch.

#### L-2 — Turn-off adalah jalur lambat, tetapi **JANGAN tukar R10/R11**

> ⚠️ **Koreksi (revisi #1)**: versi pertama dokumen ini menganjurkan tukar `R10 = 2.2 kΩ` / `R11 = 22 kΩ` dan mengklaim \|V<sub>GS</sub>\| = 4.33 V. **Anjuran itu salah** — perhitungannya membingungkan tegangan node gate dengan tegangan gate-source. Anjuran dibatalkan.

Gate drive adalah **pembagi tegangan**, bukan dua jalur independen. Saat Q3 saturasi (`V_CE,sat ≈ 0.1 V`), arus mengalir `COMMON_S → R10 → gate → R11 → kolektor Q3`, sehingga:

$$|V_{GS}| = (V_{COMMON} - V_{CE,sat}) \times \frac{R_{10}}{R_{10} + R_{11}}$$

**\|V<sub>GS</sub>\| ditentukan oleh R10**, bukan oleh R11. Makin besar `R10` relatif terhadap `R11`, makin kuat gate drive. Karena itu nilai sekarang **sudah benar**:

| Kondisi | Perhitungan | \|V<sub>GS</sub>\| |
|---|---|---|
| 4.75 V (worst-case USB) | 4.65 × 22/24.2 | **−4.23 V** |
| 20 V (zener `D3` clamp) | dibatasi `D3` | **−10 V** |

**Bila ditukar** (`R10 = 2.2 kΩ`, `R11 = 22 kΩ`):

| Kondisi | Perhitungan | \|V<sub>GS</sub>\| | Akibat |
|---|---|---|---|
| 4.75 V | 4.65 × 2.2/24.2 | **−0.42 V** | di bawah V<sub>GS(th) max</sub> 3 V |
| 20 V | 19.9 × 2.2/24.2 | **−1.81 V** | di bawah V<sub>GS(th) max</sub> 3 V |

→ **MOSFET tidak akan pernah menyala di tegangan berapa pun; output board mati total.** Zener 10 V juga tidak aktif karena \|V<sub>GS</sub>\| hanya 1.81 V.

**Yang tetap benar dari observasi awal:** turn-off memang jalur lambat (τ = R10·C<sub>iss</sub> = 22 k × 5.14 nF = **113 µs**) dan turn-on memang cepat (~10 µs) sehingga inrush ke beban kapasitif tidak dibatasi → **trip OCP palsu**. Tetapi keduanya adalah konsekuensi tak terhindarkan dari gate drive yang kuat, **bukan kesalahan nilai komponen**.

Anggaran waktu trip pada 20 V:

| Tahap | Waktu |
|---|---|
| Deteksi INA226 (1× bus + 1× shunt @140 µs) | **280 µs** |
| `ALERT` → BAT54 → Q3 | < 5 µs |
| Gate discharge dari −10 V ke −3 V: t = τ·ln(10/3) | **136 µs** |
| **Total** | **≈ 420 µs** |

Pada profil 5 V gate hanya mencapai −4.23 V, sehingga gate discharge = 113·ln(4.23/3) = **39 µs** → total ≈ 325 µs. **Turn-off paling lambat justru di 20 V**, tepat saat energi fault paling besar.

**Opsi bila trip ingin dipercepat** (semua tetap memenuhi R10 ≫ R11):

| R10 / R11 | \|V<sub>GS</sub>\| @4.75 V | τ<sub>off</sub> | t(−10 V → −3 V) | Catatan |
|---|---|---|---|---|
| **22 k / 2.2 k** (sekarang) | −4.23 V | 113 µs | 136 µs | baseline; gate drive terkuat |
| 10 k / 2.2 k | −3.81 V | 51 µs | 61 µs | overdrive di atas V<sub>GS(th)</sub> tinggal 0.81 V → R<sub>DS(on)</sub> naik di profil 5 V |
| 15 k / 1.5 k | −4.23 V | 77 µs | 93 µs | rasio tetap, drive tidak berubah; P<sub>R11</sub> naik ke 65 mW (0805 ✓) |
| ~~2.2 k / 22 k~~ | ~~−0.42 V~~ | — | — | ❌ **FET mati total — jangan** |

**Penghematan terbesar bukan di gate.** Deteksi INA226 menyumbang **280 µs (67 %)** dari total. Mengubah `MODE` dari `111` (shunt + bus) ke **`101` (shunt saja, continuous)** memotong deteksi menjadi **140 µs** — hemat 140 µs, lebih besar daripada semua perubahan resistor di atas, dan **gratis**. Konsekuensinya pembacaan `Vbus`/power harus lewat pergantian mode sesekali. Config berubah dari `0x4007` → **`0x4005`**.

#### L-3 — Margin dominasi ALERT bergantung suhu

Worst-case (V<sub>OL,max INA226</sub> 0.40 V + V<sub>F,max BAT54</sub> 0.35 V):

$$V_{NODE\_TRIP} = 0.75\text{ V},\qquad V_{Base} = 0.75 \times \frac{10\text{k}}{4.7\text{k}+10\text{k}} = 0.51\text{ V}$$

Tipikal hanya 0.31 V (aman). Tapi **V<sub>BE(on)</sub> turun ~2 mV/°C**: di T<sub>j</sub> ≈ 85 °C, V<sub>BE</sub> ≈ 0.50 V — **margin habis**. Bila itu terjadi, Q3 konduksi parsial dan FET tidak ikut mati meski `ALERT` aktif → proteksi hardware gagal.

**Perbaikan:** `R14` adalah pull-down ke GND, sehingga V<sub>Base</sub> = V<sub>NODE_TRIP</sub> × R14/(R13+R14). Untuk menurunkan V<sub>Base</sub>, **R13 harus diperbesar** relatif terhadap R14.

> ⚠️ **Koreksi (revisi #1)**: versi pertama dokumen ini menulis `R13 = 10 kΩ`, `R14 = 22 kΩ` → 0.375 V. Itu **salah**; nilai tersebut sebenarnya menghasilkan 0.75 × 22/32 = **0.516 V** (lebih buruk dari sekarang). Yang benar adalah **`R13 = R14 = 10 kΩ`**.

| R13 / R14 | V<sub>Base,max</sub> | I<sub>B</sub> normal | forced β (4.5 mA / I<sub>B</sub>) | Verdict |
|---|---|---|---|---|
| 4.7 k / 10 k (sekarang) | 0.510 V | 0.214 mA | 21 | ❌ margin habis di T<sub>j</sub> ≥ 85 °C |
| ~~10 k / 22 k~~ | ~~0.516 V~~ | — | — | ❌ salah hitung, justru lebih buruk |
| **10 k / 10 k** | **0.375 V** | **0.113 mA** | **40** | ✅ margin ≈ 55 mV @ T<sub>j</sub> 100 °C |
| 10 k / 6.8 k | 0.303 V | ≈ 0.085 mA | ≈ 53 | ✅ margin terbesar, drive paling tipis |

Dengan `R13 = R14 = 10 kΩ`: `V_NODE_TRIP` saat ON naik ke **2.43 V**, `I_R13` = 178 µA, `I_B` = 178 − 65 = **113 µA**, `V_CE(sat)` tetap ≈ 0.1 V pada I<sub>C</sub> 4.5 mA (h<sub>FE(min)</sub> ≈ 100 pada 4.5 mA, forced β 40 → saturasi penuh). Arus yang ditarik dari `ALERT` INA226 **tidak berubah** (0.61 mA, tetap 20 % dari batas sink 3 mA).

#### L-4 — Klaim "CFG2/CFG3 punya internal pull-down" tidak didukung datasheet CH224K

Datasheet hanya menyatakan bahwa **CH224A** punya pull-up internal di CFG2/CFG3 dan CH224K **tidak**. State pin saat MCU reset tidak terdefinisi. Secara fungsi tetap aman (CFG1 = 1 → 5 V, CFG2/3 = don't-care), tetapi tambahkan **100 kΩ pull-down eksplisit** agar state saat reset/brownout terdokumentasi, dan perbaiki klaim di `docs/04 §1`.

#### L-5 — Tidak ada UVLO pada buck

`R23 = 10 kΩ` seri + zener 3.6 V membuat `EN` naik mengikuti VBUS sejak ~1.35 V. Buck akan mencoba start jauh di bawah V<sub>IN(min)</sub> 3.5 V (mode dropout 100% duty), dan **tidak bisa dimatikan sama sekali**. Untuk VBUS yang selalu 0 V atau ≥5 V ini tidak berbahaya, tetapi ini bukan implementasi EN yang benar. Bila ingin diperbaiki: tambahkan divider UVLO pada `EN` (mis. 100 kΩ/22 kΩ → nyala @ ~7 V) dan biarkan zener tetap sebagai clamp.

### 3.4 Safety — status per aspek

| Aspek | Implementasi | Verdict |
|---|---|---|
| Back-feed saat OFF / USB dicabut | Back-to-back common-source, body diode saling memblokir dua arah | ✅ terbukti dari netlist |
| Safe OFF saat boot / reset / brownout | R10 ke source + R12/R13/R14 ke GND → V<sub>GS</sub> = 0 | ✅ fail-safe |
| MCU hang saat OCP | `ALERT` latch → BAT54 → Q3 (tanpa CPU) | ✅ dengan syarat INA226 hidup (lihat L-3) |
| Proteksi arus independen | **tidak ada** komparator/fuse analog | ⚠️ limitasi desain yang diakui |
| Surge margin INA226 | 36 V operasi vs V<sub>C</sub> TVS 35.5 V | ⚠️ **+0.5 V** — perlu review surge / klaim arus |
| ESD di port | tidak ada di VBUS, CC, D+, D−, VOUT | ⚠️ P2-2 |
| Fuse/PTC input | tidak ada | ⚠️ P2-5 |
| **SOA MOSFET saat trip** | 3 A × 20 V = 60 W di linear mode selama ~130 µs | ⚠️ **belum dianalisis di FMEA**. ΔT estimasi 10–20 °C per event (Z<sub>th</sub> SOT-223 @100 µs ≈ 3–5 °C/W) — aman untuk trip tunggal, tetapi tanpa data SOA tidak bisa dinyatakan lulus |
| **Inrush ke beban kapasitif** | tidak ada soft-start output (turn-on 11 µs) | ❌ **trip palsu hampir pasti** — lihat L-2 |
| Isolasi input-output saat OFF | — | ✅ tidak ada jalur DC (hanya body diode yang saling meniadakan) |

---

## 4. Audit PCB

### 4.1 Statistik terukur

| Metrik | Nilai |
|---|---|
| Footprint | **66** (62 komponen + 4 mounting hole) — dokumen lama menyebut 61, sudah usang setelah D6 ditambahkan |
| Net | 40 di PCB (47 di schematic, termasuk 8 net NC) |
| Segmen track | **519**, total **1 810 mm** (F.Cu **1 085 mm** / B.Cu **725 mm**) |
| Via | **55**, semua 0.6 mm / drill 0.3 mm — **hanya 4 untuk GND** |
| Zone copper | **2**: GND penuh `F.Cu` (polygon −0.05…85.05 / −0.05…54.05); antenna keepout `x 78–85, y 20–44` di **kedua** layer |
| **GND plane `B.Cu`** | **TIDAK ADA** — 725 mm routing B.Cu tanpa reference plane |
| Komponen di `B.Cu` | 0 (single-side assembly) |
| Outline | 85 × 54 mm |
| Antenna keepout | 0 track / 0 via di dalam area — bersih |
| ERC | **0 violation / 0 error / 0 warning** |
| DRC | **6 warning / 0 error / 0 unconnected** |
| Test point / fiducial | **0** |

Distribusi lebar trace: `0.20 mm × 448`, `0.25 × 2`, `0.35 × 33`, `0.50 × 2`, `0.60 × 5`, `0.80 × 4`, `1.00 × 9`, `1.20 × 16`.

### 4.2 DRC mentah

```
** Found 6 DRC violations **
[lib_footprint_issues]   MountingHole_3.2mm × 4 (MH1, MH2, MH3, MH4) — footprint tidak ada di library
[lib_footprint_mismatch] ESP32-C3-WROOM-02 (nilai "-N4" vs footprint library) @ U4
[silk_edge_clearance]    Polygon J3 on F.Silkscreen terpotong board edge @ (69.0, 0.48)   ← BARU
** Found 0 unconnected pads **
```

BOM export masih menghasilkan: `Warning: schematic has annotation errors` → reference **`R_SHUNT?`**.

### 4.3 Temuan PCB paling serius — ampasitas `COMMON_S`

`COMMON_S` adalah node **source-source** yang membawa **seluruh arus beban 3 A**. Trace aktual (dari parsing koordinat):

| Segmen | Lebar | Panjang | Kapasitas IPC-2221 (1 oz, ΔT 10 °C) |
|---|---|---|---|
| Q1.S (37.85, 13.8) → (44.2, 13.8) | 0.35 mm | 7.1 mm | **1.12 A** |
| (44.9, 13.8) → (49.5, 9.2) — diagonal antar-FET | **0.20 mm** | 6.5 mm | **0.74 A** |
| (49.5, 9.2) → Q2.S (57.15, 9.2) | 0.35 mm | 7.6 mm | **1.12 A** |

ΔT yang diperkirakan pada 3 A:

| Lebar | ΔT @ 3 A |
|---|---|
| 1.20 mm | +12 °C |
| 1.00 mm | +17 °C |
| 0.35 mm | **+95 °C** |
| 0.20 mm | **+240 °C** |

Ini **bukan sekadar "di bawah target ≥2.0 mm"** (label P1-1 di dokumen lama) — ini **risiko degradasi FR-4 / pelelehan timah** pada node yang membawa arus terbesar di board.

### 4.4 Lebar jalur daya vs target desain

`docs/03 §7` menetapkan target **≥ 2.0 mm** untuk jalur 3 A. Pengukuran aktual:

| Net | Lebar dominan | Panjang | Kapasitas @ΔT 10 °C | ΔT @3 A | Verdict |
|---|---|---|---|---|---|
| `COMMON_S` | 0.20–0.35 mm | 21 mm | 0.74–1.12 A | **+95…+240 °C** | ❌ **Blocker** |
| `VBUS_PD` | 1.00 mm (+60 mm @0.2) | 110 mm | 2.39 A | +17 °C | ⚠️ di bawah target |
| `VBUS_SHUNT` | 1.20 mm | 8 mm | 2.73 A | +12 °C | ⚠️ di bawah target |
| `VOUT` | 1.20 mm (+5.6 mm @0.8) | 46 mm | 2.73 A | +12 °C | ⚠️ di bawah target |

*(Untuk 3 A pada ΔT 10 °C diperlukan lebar ≈ 1.35 mm. Segmen 0.2 mm di `VBUS_PD`/`VBUS_SHUNT` yang merupakan Kelvin sense INA226 dan stub dropper/pull-up **memang boleh tipis** — hanya jalur arus utama yang harus lebar.)*

### 4.5 Kerapian & efisiensi routing

**Yang baik:**

1. **Board fully routed** — 0 unconnected, tanpa via-in-pad, tanpa 90° tajam di jalur daya.
2. **Aliran daya logis kiri → kanan**: J1 (x 4.5) → D1 (14) → shunt (27) → Q1 (41) → Q2 (54) → J3 (69). Tidak ada jalur balik-mutar.
3. **Antenna keepout dihormati**: 0 track/via di `x 78–85, y 20–44`.
4. **Orientasi modul benar**: U4 di `rot −90` menempatkan antena (fp_text "Antenna" @ lokal `0, −10`) di **x = 76.5** menghadap tepi board, bukan ke tengah.
5. **Dua mounting hole tidak menabrak** keepout atau jalur daya.
6. **Efisien**: 1 810 mm track untuk 40 net / 62 komponen, 55 via saja — tidak ada spam via atau routing berputar.

**Yang buruk:**

| # | Temuan | Dampak |
|---|---|---|
| 1 | **Tidak ada GND plane `B.Cu`**; 725 mm routing (40% total) berjalan tanpa reference plane, F.Cu pour terpotong ratusan track | Loop balik besar → EMI buck 500 kHz, jitter ADC INA226, kualitas D+/D− |
| 2 | **Hanya 4 via GND** untuk board 85 × 54 | Stitching praktis tidak ada; impedansi return tinggi |
| 3 | **Hot loop buck ≈ 20 mm**: U2 (37,38) → C2/C3 (22–27,34) → D5 (42,38.5) → L1 (48,38) | di/dt tinggi pada loop luas → EMI; C_IN harus menempel VIN/GND U2 |
| 4 | **D1 TVS 10 mm dari J1** | Induktansi jalur clamp mengurangi efektivitas surge (dokumen mewajibkan "dekat port") |
| 5 | **`COMMON_S` memutar 21 mm @0.2–0.35 mm** akibat orientasi tab-berhadapan (drain di tengah) | Ampasitas buruk **dan** loop arus daya membesar |
| 6 | **J3 keluar dari tepi board** (silkscreen terpotong @ y = 0.48) | Terminal block tidak punya ruang masuk kabel; muncul warning DRC baru |
| 7 | **Keepout antena mulai x = 78, modul berakhir x = 76.5** | **1.5 mm copper GND tepat di depan antena** → detuning; keepout seharusnya mulai di 76.5 |
| 8 | **SOT-223 Q1/Q2 membuang ~0.42 W masing-masing** tanpa copper `B.Cu` | ΔT ≈ +27 °C (lulus, tanpa margin) |

---

## 5. Ringkasan Temuan Berprioritas

### P0 — Blocker fabrikasi (board tidak akan berfungsi)

| ID | Temuan | Bukti |
|---|---|---|
| **P0-A** | **CH224K tanpa GND fisik.** Footprint terpasang `Package_SO:SSOP-10_3.9x4.9mm_P1.00mm` hanya berisi pad 1–10. Datasheet CH224K §4.3: *"Pin 0 — GND. Heat dissipation EPAD"* = satu-satunya GND. Netlist `U1.11 → GND` tidak punya pad solder. **Chip tidak akan hidup.** | enumerasi pad footprint + netlist + datasheet |
| **P0-B** | **Tidak ada Rd 5.1 kΩ di CC1/CC2.** `USB_CC1` = (J1.A5, U1.7) — 2 node saja; `USB_CC2` = (J1.B5, U1.6) — 2 node saja. Schematic referensi WCH §6.1/§6.2 memasang 5.1 kΩ ke GND di kedua CC. Tanpa Rd, banyak charger **tidak mengaktifkan VBUS** → board mati total, dan perangkat non-compliant USB-C. | netlist + datasheet referensi |
| **P0-C** | **Ampasitas `COMMON_S` 0.2–0.35 mm @ 3 A** → ΔT 95–240 °C. Risiko termal/kerusakan pada node arus utama, bukan hanya drop tegangan. | pengukuran PCB + IPC-2221 |

> **Status P0-1 (dari `docs/05`)**: `EN` TPS54260 **sudah diperbaiki dengan benar dan terverifikasi** di working tree — `BUCK_EN = D6.1(K) + R23.2 + U2.3(EN)`, `D6.2(A) = GND`, `R23 = 10 kΩ` dari `VBUS_PD`. ERC 0 violation. **Tetapi perubahan ini belum di-commit.**

### P1 — Harus diperbaiki sebelum fabrikasi

| ID | Temuan |
|---|---|
| P1-A | `INA226 Vbus` membaca sisi input (`VBUS_SHUNT`), bukan `VOUT` → display menyesatkan saat OFF, over-read 0.27 V @3 A (L-1) |
| P1-B | Turn-off gate adalah jalur lambat (136 µs @20 V, total trip ≈ 420 µs) — **ini normal, JANGAN tukar R10/R11**. Inrush tanpa soft-start tetap masalah nyata → trip OCP palsu ke beban kapasitif. Percepatan termurah: `MODE` INA226 → `101` (L-2) |
| P1-C | Tidak ada GND plane `B.Cu`; hanya 4 via GND |
| P1-D | Hot loop buck ≈ 20 mm; C_IN jauh dari VIN/GND U2 |
| P1-E | `R_SHUNT?` belum dianotasi → BOM/CPL gagal (warning BOM masih muncul) |
| P1-F | Margin dominasi `ALERT` hilang di T<sub>j</sub> ≥ 85 °C; fix: `R13 = R14 = 10 kΩ` (L-3) |
| P1-G | Tidak ada test point & fiducial |
| P1-H | D1 TVS 10 mm dari J1; J3 keluar tepi board (warning DRC baru) |
| P1-I | `firmware/` dan `manufacturing/` masih **kosong** |
| P1-J | `J2` memakai **`PinHeader` (male)**, sedangkan modul OLED 0.96" standar sudah membawa **male** header → male↔male tidak bisa disambung. Harus `PinSocket_1x04_P2.54mm_Vertical` (female) — lihat §7.5 |
| P1-K | **Posisi `J2` (16.5, 49.5) membuat modul OLED menutupi separuh `SW1`** → tombol `VOLT` tidak bisa ditekan, dan case tidak bisa dirancang. Lihat §7.2 |

### P2 — Penyempurnaan & ketahanan

| ID | Temuan |
|---|---|
| P2-A | Drift dokumen: `docs/02` masih menyebut `SCT2632STER` + `ESP32-C3-MINI-1-N4`; soft-start 3.5 ms (harusnya 1.88 ms); abs-max CH224K 3.7 V (harusnya 3.6 V); jumlah komponen 61 (aktual 62) |
| P2-B | Tidak ada ESD protection di VBUS, CC, D+/D−, VOUT |
| P2-C | Tidak ada fuse/PTC di input |
| P2-D | `C_OUT` lokal hanya 1.1 µF — wajar untuk switch (bulk ada di charger), tapi HF decoupling tipis |
| P2-E | Keepout antena kurang 1.5 mm dari tepi modul |
| P2-F | 5 warning library DRC (`MountingHole` ×4, `ESP32-C3-WROOM-02` mismatch) |
| P2-G | Title block masih `Rev-B (Pra-PCB)` padahal PCB sudah routed |
| P2-H | Tidak ada `LICENSE` |
| P2-I | Tidak ada prosedur bring-up & kriteria lulus |
| P2-J | Tidak ada UVLO pada buck (L-5) |
| P2-K | Klaim "CFG2/CFG3 internal pull-down" tidak didukung datasheet CH224K (L-4) |
| P2-L | `J4` (USB debug) terpasang padahal dokumen menyebut DNP |

---

## 6. Verdict

| Tahap | Status | Alasan |
|---|---|---|
| Konsep & arsitektur | ✅ **Layak** | Proteksi berlapis, FMEA jujur, kalkulasi inti benar |
| Verifikasi datasheet | ✅ **Lulus** | Hanya 2 angka dokumen yang salah; rating komponen di rangkaian benar |
| Logika schematic | ⚠️ **1 bug fungsional + 1 bug pengukuran** | CC Rd hilang, `Vbus` di sisi input. **Gate network R10/R11 terbukti benar** (koreksi revisi #1) |
| Safety | ⚠️ **Belum bisa diklaim aman** | Inrush, SOA trip, dan margin suhu ALERT belum tertutup |
| ERC / DRC | ✅ **0 violation / 0 error** | Tapi keduanya **tidak menangkap satu pun P0 di atas** |
| PCB | ❌ **Belum layak fab** | `COMMON_S` 0.2 mm @3 A + tanpa GND plane bawah |
| Mekanikal / case 3D | ⚠️ **Belum bisa dirancang** | Modul OLED di posisi sekarang menutupi `SW1`; tidak ada area 28 × 28 kosong di board (§7) |
| Firmware / manufacturing | ❌ Kosong | — |

### Urutan perbaikan tercepat (3–5 jam kerja)

1. Ganti footprint `U1` ke varian **EPAD** (`SSOP-10_3.9x4.9mm_P1.00mm_EPAD` atau footprint resmi WCH), pad EPAD diberi nomor `11`/`0` agar masuk netlist `GND`, + 4 via thermal 0.3 mm di bawahnya.
2. Tambah `R_CC1`, `R_CC2` = **5.1 kΩ ±5%** dari `USB_CC1`/`USB_CC2` ke `GND`, sedekat mungkin ke `J1`.
3. Lebarkan `COMMON_S` ke ≥ **1.5 mm** (atau 2 oz Cu / copper pour), lalu `VBUS_PD`, `VBUS_SHUNT`, `VOUT` ke ≥ 2.0 mm.
4. **Jangan** tukar R10/R11 (lihat L-2 — nilai sekarang sudah benar). Bila trip ingin dipercepat: ubah `MODE` INA226 ke `101` dan/atau `R13 = R14 = 10 kΩ` untuk L-3.
5. Pindahkan net `Vbus` INA226 ke `VOUT`.
6. Tambah **GND zone `B.Cu`** + via stitching keliling board dan di sekitar buck (tetap kosongkan keepout antena, dan perlebar keepout sampai x = 76.5).
7. Re-annotate `R_SHUNT` → `R24`, perbarui dokumen.
8. Rerun `kicad-cli sch erc` dan `kicad-cli pcb drc`; target 0 violation / 0 error / 0 unconnected.
9. **Putuskan orientasi OLED dulu (§7.6) sebelum menyentuh `J2`** — pilihan "layar di tutup case" nol perubahan layout, sedangkan "layar di PCB" menuntut relokasi ~6 komponen. Wajib sekalian ganti `J2` ke **socket female** (P1-J).

---

## 7. Analisis Mekanikal — Orientasi OLED & Case 3D

Bagian ini menjawab pertanyaan: **layar OLED nanti menghadap ke mana, dan apakah pin/header-nya perlu diubah?** Kesimpulannya diturunkan dari geometri PCB aktual, bukan preferensi visual.

### 7.1 Fakta yang mengunci keputusan

| Fakta | Angka | Konsekuensi |
|---|---|---|
| `SW1–SW3` = PTS645 **top-actuated**, tinggi aktuator **4.3 mm** | pad di (35.02/42.98, 47.75/52.25) dst. | Semua tombol **ditekan dari `+Z` (atas board)** |
| Modul OLED 0.96" | PCB **27.8 × 27.3 mm**, tebal 1.6 mm | Carrier besar — **tapi kaca aktifnya hanya 21.7 × 10.9 mm** |
| `J2` sekarang | (16.5, 49.5), baris pin **sepanjang X** (16.5 → 24.12) | Modul memanjang ke **−Y**, menutupi tengah board |
| USB-C `J1` | tepi kiri, x 3.2–9.2, y 21–33 | Butuh ruang plug ~12 mm keluar kiri |
| Terminal `J3` / antena | tepi atas (y 0–10) / tepi kanan (x ≥ 76.5) | Dua sisi terkunci |

> **Arah hadap sudah terkunci: `+Z`, sebidang dengan tombol.** Karena aktuator tombol ada di `+Z`, layar tidak boleh dibuat tegak atau miring tanpa memindahkan tombol — dan tidak ada sisi board yang masih bebas untuk itu.

### 7.2 Masalah posisi `J2` saat ini

Dengan `J2` di y = 49.5, modul menempati **x 14–42, y 24–51.5**. Yang tertutup:

| Zona | Isi | Masalah |
|---|---|---|
| x 14–42, y 24–47 | U1 CH224K, C1–C4, R2–R6, C6–C8, **U2 buck**, R23, D6 | Tertutup, tidak bisa di-probe; buck 500 kHz tertutup → panas terkurung |
| x 13.96–41.76, **y 47–53** | **`SW1` (x 35–43, y 47–53)** | ❌ **Separuh `SW1` tertutup → tombol `VOLT` tidak bisa ditekan** |
| Kaca aktif (x 17–39, y 26–37) | di atas U1 / C2 / C3 / U3 | Ini sendiri tidak masalah (semua ≤ 1.1 mm) |

Bila modul dibalik menghadap `+Y`, ia menggantung **27.3 mm keluar tepi bawah** → case menjadi **~81 mm** dalam. Keduanya tidak layak.

### 7.3 Data ruang kosong board (penentu)

Scan seluruh 85 × 54 mm dengan grid 0.5 mm, margin 0.6 mm per footprint:

```text
Rectangle bebas terbesar (axis-aligned): 8.5 × 29.5 mm, pusat (80, 31.5)
→ berada DI DALAM antenna keepout (x ≥ 78) = tidak boleh dipakai
```

**Tidak ada satu pun area 28 × 27.3 mm yang kosong.** Board benar-benar penuh: 66 footprint di 4 590 mm². Konsekuensinya: menaruh modul 0.96" datar di PCB **tidak bisa** dilakukan hanya dengan menggeser `J2`.

Peta keterisian (1 sel = 1 mm, `#` = terisi footprint + margin, `.` = kosong):

```text
    0         1         2         3         4         5         6         7         8
    0123456789012345678901234567890123456789012345678901234567890123456789012345678901234
  0 ...............................................................############..........
  1 ...............................................................############..........
  2 ...............................................................############..........
  3 ...............................................................############..........
  4 ...............................................................############..........
  5 ...............................................................############..........
  6 ...............................................................############..........
  7 ....................................##########...##########....############..........
  8 ....................................##########...##########....############..........
  9 ......................##########....##########...##########....#############.........
 10 ......................##########....##########...##########....###################...
 11 ......................##########....##########...##########.............##########...
 12 ......................##########....##########...##########.............##########...
 13 ......................##########....##########...##########.............##########...
 14 ............####....................##########...##########.............####.####....
 15 ............####....................##########...##########.............####.####....
 16 ............####........................................................####.####....
 17 ............####..............................###....................................
 18 ............####.......########...............#########..............................
 19 ............####...############.........####..#########..............................
 20 ............####...############.........####..#########..............................
 21 ##########..####...############.........####..#########..............................
 22 ##########..####...############..........########.####...###################.........
 23 ##########.........####..................########.####...###################.........
 24 ##########.........####..................#############...###################.........
 25 ##########.........####..........#####################...###################.........
 26 ##########.......................#################.#####.###################.........
 27 ##########.......................#################.#####.###################.........
 28 ##########.########..........................#####.#####.###################.........
 29 ##########.########................................#####.###################.........
 30 ##########.########...............########.........#####.###################.........
 31 ##########.########...............########.........#####.###################.........
 32 ##########.#################################.......#####.###################.........
 33 ...####....#######################......####.......#####.###################.........
 34 ...####....#######################......####.......#####.###################.........
 35 ...####..........#################......####.###########.###################.........
 36 ...####..........####............###########.###########.###################.........
 37 ...####..........####............###########.###########.###################.........
 38 ...####.....####.####..####..###############.###########.###################.........
 39 ...####.....####.####..#####################.###########.###################.........
 40 ...####.....####.####..##########.......####.###########.###################.........
 41 ...####.....####.......##########.......####.......#####.###################.........
 42 ...####.#############..##########.###############..#####.............................
 43 ........#############..##########.###############..#####.............................
 44 ........#############..#################################.............................
 45 ........#############.....####################..########.............................
 46 .............................#########..........########.............................
 47 .............................####..########...#########...########...................
 48 ............#########..............########...#########...########...................
 49 ............#########..............########...#########...########...................
 50 ............#########..............########...#########...########...................
 51 ...................................########...#########...########...................
 52 ...................................########...#########...########...................
 53 .....................................................................................
```

### 7.4 Tiga opsi + konsekuensinya pada case

#### Opsi 1 — Layar dipegang **tutup case**, bukan PCB ✅ *rekomendasi*

Hanya `J2` (4 pin) yang tetap di board; modul dipegang tutup, disambung 4 kabel pendek.

| | |
|---|---|
| Perubahan PCB | **Nol layout.** Cukup ganti footprint `PinHeader` → `PinSocket` atau `JST-SH 4-pin` |
| Dimensi case | **89 × 58 × ~13 mm** |
| Window | 22 × 11 mm di tengah tutup |
| Kesulitan model 3D | **Paling rendah** |

> **Penting:** anggapan bahwa "layar tidak di PCB → case lebih susah" justru **terbalik**. Yang membuat case susah adalah modul 28 × 28 melayang di atas header di tengah board padat, lalu window di tutup harus segaris presisi dengan posisi modul (toleransi menumpuk: posisi board + posisi hole + posisi modul). Bila modul dipegang tutup, tutup hanya perlu bezel + 2 post, dan PCB bebas total. Bonus: tanpa socket 8.5 mm, case ~5 mm lebih tipis daripada Opsi 2.

#### Opsi 2 — Layar datar di PCB, `J2` dipindah (minimal change)

Pindahkan `J2` dari **y = 49.5 → y ≈ 44**, sehingga modul menempati **x 14–42, y 18.7–46**:

| Cek | Hasil |
|---|---|
| `SW1` (y mulai 47) | ✅ bebas, clearance **1.75 mm** |
| 4 mounting hole (x ≤ 4 / x ≥ 81) | ✅ bebas |
| Jalur plug USB-C (x 9.2) | ✅ bebas, gap 4.7 mm |
| Antenna keepout (x ≥ 78) | ✅ bebas (x ≤ 41.76) |
| R1, R2, R5, R6, C6, R20 | ⚠️ **harus direlokasi + reroute** (~6 part) karena jalur `J2` baru menabraknya |

| | |
|---|---|
| Dimensi case | **89 × 58 × ~15 mm** |
| Window | 22 × 11 mm di x 17–39 / y 28–39 |
| Tambahan | Wajib ganti `J2` ke **socket female** (lihat §7.5) |

Trik memipihkan: **lepas header male modul, solder 4 pin pendek / 4 standoff M2** → tinggi turun dari 8.5 mm menjadi ~4–5 mm. **Catatan:** dengan standoff 4 mm modul akan menimpa tombol (4.3 mm), jadi hanya boleh bila posisinya bebas tombol — dan di Opsi 2 ini sudah bebas.

#### Opsi 3 — Layar **tegak** dengan header right-angle

Hanya butuh strip **30 × 6 mm**, dan strip itu tersedia: `y 0–6, x 0–62` kosong.

| | |
|---|---|
| Dimensi case | **89 × 58 × ~33 mm** (gaya "jam meja") |
| Kelebihan | Sudut pandang paling enak; footprint meja terkecil |
| Kekurangan | Modul 27 mm berdiri hanya ditopang 4 pin → case **wajib** menjepit; case jauh lebih tinggi |

### 7.5 Soal "pin perlu dibalik?" — tiga hal berbeda

**a) Urutan pin: JANGAN dibalik.**
Sekarang `1 = GND, 2 = 3V3, 3 = SCL, 4 = SDA` — itu varian **paling umum** untuk modul 0.96". Dibalik justru tidak cocok dengan mayoritas modul.

**b) Tipe konektor: INI YANG SALAH — harus diubah (P1-J).**

> `J2` = `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` → **male**
> Modul 0.96" standar sudah membawa header **male** di punggungnya

Male ↔ male tidak bisa disambung. Harus `PinSocket_1x04_P2.54mm_Vertical` (female). Ini bug BOM/footprint nyata, terlepas dari keputusan mekanikal.

**c) Sisi board: jangan dipindah ke `B.Cu`.**
Layar akan menghadap ke dalam case bawah → tidak terbaca.

**Risiko varian modul.** Modul 0.96" beredar dalam beberapa urutan pin — `GND-VCC-SCL-SDA` (paling umum), `VCC-GND-SCL-SDA`, dan varian 7-pin (ada `RESET`). Bila varian VCC-first dipasang di board GND-first: **3V3 board masuk ke GND modul, dan VCC modul masuk ke GND board** → dapat menarik rel 3V3 ke ground dan membuat MCU brownout. Mitigasi: silkscreen urutan pin di samping `J2` + kotak pada pin 1 (pad kotak sudah ada) + cantumkan varian yang dipakai di `docs/02`.

### 7.6 Keputusan yang dibutuhkan sebelum layout diubah

| # | Pertanyaan | Opsi |
|---|---|---|
| 1 | Case model apa? | **flat/sandwich** (duduk di meja) atau **standing** |
| 2 | Layar dipegang siapa? | **tutup case** (Opsi 1) atau **nempel di PCB** (Opsi 2) |

**Tidak disarankan:** memaksakan modul di posisi sekarang (`SW1` tidak bisa ditekan) atau membaliknya ke `+Y` (case 81 mm).

---

## 8. Lampiran — Data Pengukuran

### 8.1 Netlist kunci (hasil `kicad-cli sch export netlist`)

| Net | Anggota |
|---|---|
| `VBUS_PD` | C2.1, C3.1, C4.1, D1.1, J1.A4/A9/B4/B9, R1.1, R23.1, **R_SHUNT.1**, U2.2(VIN), U3.10(IN+) |
| `VBUS_SHUNT` | Q1.2(D), R_SHUNT.2, **U3.8(Vbus)**, U3.9(IN−) |
| `COMMON_S` | D3.1(K), Q1.3(S), Q2.3(S), R10.1 |
| `VOUT` | C13.1, C14.1, D2.1(K), J3.1, Q2.2(D) |
| `Q_GATE` | D3.2(A), Q1.1(G), Q2.1(G), R10.2, R11.1 |
| `Q3_COL` | Q3.3(C), R11.2 |
| `Q3_BASE` | Q3.1(B), R13.2, R14.1 |
| `NODE_TRIP` | D4.2(A), R12.2, R13.1 |
| `LOAD_EN` | R12.1, U4.4(IO5) |
| `INA_ALERT` | D4.1(K), R9.2, U3.3(ALERT), U4.10(IO10) |
| `BUCK_EN` | D6.1(K), R23.2, U2.3(EN) |
| `USB_CC1` | J1.A5, U1.7 — **hanya 2 node (tidak ada Rd)** |
| `USB_CC2` | J1.B5, U1.6 — **hanya 2 node (tidak ada Rd)** |
| `GND` | 43 node termasuk **U1.11 (EPAD)**, U4.9/19, U2.9/11, U3.1/2/7 |

### 8.2 Pin mapping ESP32-C3-WROOM-02 (terverifikasi 19/19)

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | `3V3_LOGIC` | 11 | `BTN_VOLT` (IO20) |
| 2 | `CHIP_PU` (EN) | 12 | `BTN_OCP` (IO21) |
| 3 | `PD_PG` (IO4) | 13 | `USB_DN` (IO18) |
| 4 | `LOAD_EN` (IO5) | 14 | `USB_DP` (IO19) |
| 5 | `I2C_SDA` (IO6) | 15 | `PD_CFG3` (IO3) |
| 6 | `I2C_SCL` (IO7) | 16 | `STRAP_IO2` (IO2) |
| 7 | `STRAP_IO8` (IO8) | 17 | `PD_CFG2` (IO1) |
| 8 | `BTN_ONOFF` (IO9) | 18 | `PD_CFG1` (IO0) |
| 9, 19 | `GND` | 10 | `INA_ALERT` (IO10) |

### 8.3 Rating acuan yang dipakai audit ini

| Komponen | Parameter | Nilai |
|---|---|---|
| CH224K | GND | **Pin 0 / EPAD** (satu-satunya) |
| CH224K | VDD | 3.0–3.6 V; regulator internal 3.24/3.3/3.36 V |
| CH224K | I<sub>LDO</sub> (draw on VDD) | 0–30 mA |
| CH224K | V<sub>IOCC</sub> (CC1/CC2/CFG1) | −0.5…8 V |
| CH224K | V<sub>IOUX</sub> (CFG2/CFG3) | −0.5…VDD+0.5 V |
| CH224K | P<sub>D</sub> max | 400 mW |
| TPS54260 | V<sub>IN</sub> | 3.5–60 V, 2.5 A |
| TPS54260 | EN abs max | **5 V** |
| TPS54260 | V<sub>REF</sub> / I<sub>SS</sub> | 0.8 V / 2 µA |
| TPS54260 | R_T untuk 500 kHz | 237 kΩ |
| INA226 | Bus / abs max | 36 V / 40 V |
| INA226 | Shunt full-scale | ±81.92 mV |
| INA226 | CAL | 0.00512/(I<sub>LSB</sub>·R) |
| DMP6023LE | V<sub>DS</sub> / V<sub>GS</sub> | −60 V / ±20 V |
| DMP6023LE | R<sub>DS(on)</sub> @ −10 V / −4.5 V | 28 mΩ / 35 mΩ |
| DMP6023LE | V<sub>GS(th) max</sub> | **3 V** |
| SMBJ22A | V<sub>RWM</sub> / V<sub>C</sub> | 22 V / 35.5 V @ 16.9 A |
| USB-C sink | Rd pada CC | **5.1 kΩ** |

### 8.4 Perintah verifikasi yang dijalankan

```bash
kicad-cli sch erc   hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/erc.rpt --severity-all
kicad-cli pcb drc   hardware/usbc_pd_smart_psu.kicad_pcb -o /tmp/an/drc.rpt --severity-all
kicad-cli sch export bom     hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/bom.csv
kicad-cli sch export netlist hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/net.net
kicad-cli sch export pdf     hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/sch.pdf
kicad-cli pcb export svg --mode-single -l F.Cu,Edge.Cuts -o /tmp/an/fcu.svg --fit-page-to-board usbc_pd_smart_psu.kicad_pcb
kicad-cli pcb export svg --mode-single -l B.Cu,Edge.Cuts -o /tmp/an/bcu.svg --fit-page-to-board usbc_pd_smart_psu.kicad_pcb
```

---

*Dokumen ini dibuat dari audit read-only. Tidak ada berkas desain (`.kicad_sch`, `.kicad_pcb`, `.kicad_pro`) yang diubah.*
