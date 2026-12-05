# 09 — Audit Safety, Layout PCB & Skematik (Rev-B.1)

| Item | Nilai |
|---|---|
| Tanggal | 2026-12-04 |
| Baseline | Working tree Rev-B.1 ([docs/08](08-perubahan-rev-b1.md)), belum di-commit |
| Metode | Netlist `kicad-cli` + pengukuran geometri `pcbnew` Python (lebar trace, via, zone, ekstensi footprint) + render 3D `kicad-cli pcb render` |
| Sifat | **Read-only**: tidak ada berkas desain yang diubah |

Tingkat: 🔴 perbaiki sebelum fabrikasi · 🟠 perbaiki bila memungkinkan / wajib dimitigasi firmware · 🟢 kosmetik atau informasi.

---

## 1. Safety

Semua tegangan ≤ 20 V DC (SELV), jadi **tidak ada bahaya sengatan listrik**. Risiko yang tersisa ada tiga jenis: panas/kebakaran akibat hubung singkat, kerusakan beban, dan kerusakan sumber (charger).

| ID | Tingkat | Temuan | Dampak | Perbaikan |
|---|---|---|---|---|
| S-1 | 🔴 | `J4.1` = `3V3_LOGIC`, sementara silk `3V3 / D- / D+ / G` mirip pinout USB (`VBUS / D- / D+ / GND`) | Jika kabel/breakout USB dicolok ke `J4`, 5 V masuk ke rail 3.3 V → `ESP32-C3` (abs max 3.6 V) dan OLED rusak | Lepas pin 1 dari `3V3_LOGIC` (debug USB hanya butuh `D-`, `D+`, `GND` karena board sudah ditenagai `J1`), atau setidaknya tandai silk "**NO 5V**" |
| S-2 | 🟠 | OCP **sepenuhnya** bergantung pada konfigurasi `INA226` oleh firmware (limit `SOL` + bit latch `LEN`) | Sebelum firmware men-setup `INA226`, tidak ada batas arus hardware. Tanpa `LEN`, trip akan berosilasi (hiccup) | Firmware wajib: set limit + `LEN` **sebelum** `LOAD_EN = 1`. Default hardware sudah aman: `R14` menahan `Q3` OFF saat boot |
| S-3 | 🟠 | Tidak ada fuse/PTC di `VBUS_PD` (P2-C) | Short di sisi input (MLCC `C2`/`C3` retak, `D1` gagal short) hanya dibatasi OCP charger | Tambah fuse SMD 1206 ~5 A fast-blow di antara `J1` dan backbone |
| S-4 | 🟠 | Baterai terpasang **terbalik** di `J3` → `D2` (SS34) forward-bias langsung ke kutub baterai | Baterai (Li-ion/aki) ter-short lewat `D2` → `D2` terbakar, berisiko api | Aturan pakai: `J3` hanya untuk beban, bukan sumber. Opsional: fuse di `VOUT` |
| S-5 | 🟠 | Back-feed: saat output ON, `Q1`/`Q2` konduksi dua arah | Sumber eksternal > `VBUS` di `J3` akan mendorong arus balik ke charger USB | Firmware: deteksi arus shunt negatif → `LOAD_EN = 0` (bisa via `SUL` alert) |
| S-6 | 🟠 | Pin CC tanpa proteksi short-to-VBUS. CH224K `V_IOCC` abs max **8 V**, sedangkan pin `A4` (VBUS) bersebelahan dengan `A5` (CC) di plug | Plug miring / kabel rusak saat 20 V → `U1` mati | Proteksi CC/ESD (P2-B), misalnya IC `TCPP01-M12` atau sejenis |
| S-7 | 🟠 | Salah pilih tegangan: beban 5 V bisa diberi 20 V | Beban rusak | Sudah termitigasi di hardware (default `CFG1` pull-up → 5 V, `LOAD_EN` default OFF). Firmware wajib: matikan output **sebelum** ganti level PD, dan butuh konfirmasi untuk ≥ 15 V |
| S-8 | 🟢 | `C_bulk` VBUS = 2 × 10 µF + 100 nF (≈ 20 µF nominal) > batas `cSnkBulk` 10 µF Type-C | Inrush saat colok sedikit di atas spesifikasi. Kebanyakan charger toleran | Opsional: `C3` → 4.7 µF |

**Yang sudah benar (keselamatan):** fail-safe OFF saat boot/reset/brownout, trip `ALERT → D4 → Q3` independen dari MCU (tetap memutus walau ESP32 hang), TVS `SMBJ22A` (clamp ≈ 35 V < `INA226` abs max 40 V), rating tegangan semua part ≥ 1.8 × 20 V, clamp zener `D3` pada V<sub>GS</sub>.

---

## 2. Layout PCB

| ID | Tingkat | Temuan (terukur) | Dampak | Perbaikan |
|---|---|---|---|---|
| L-1 | 🔴 | Jalur 3 A `VBUS_PD` lewat **via tunggal** (drill 0.3 mm) di **dua** titik: (11.81, 22.84) dan (25.44, 10.92). Jalur `COMMON_S` sudah 3 via per transisi | Satu via 0.3 mm aman di kisaran ±1 A. Pada 3 A, via memanas dan bisa retak setelah siklus termal | Tambah 3–4 via paralel di tiap titik transisi (contoh: pola `COMMON_S`) |
| L-2 | 🔴 | Antena `U4`: badan modul x = 59.6–79.6 mm, area antena ≈ x 73–79.6. Keepout baru mulai **x = 76.5**, sehingga ±3.5 mm antena berada di atas GND pour `F.Cu` **dan** `B.Cu`. Ujung modul 5.4 mm dari tepi board | Antena detune → jangkauan Wi-Fi turun / tidak stabil | Geser `U4` ±5 mm ke kanan sehingga antena rata/menjorok di tepi board, lalu buat keepout (no copper, 2 layer) di seluruh area antena |
| L-3 | 🟠 | Switch node buck: `U2.PH` → trace **0.2 mm** → **2 via** → `B.Cu` → `C5`/`L1`/`D5`. `C4` (decoupling VIN) terhubung ke `U2.VIN` lewat ±5.7 mm trace 0.2 mm | Hot loop berisi via dan trace tipis → ringing, EMI, noise ke `INA226` | Tempel `C4` langsung di pin `VIN`/`GND`, rute `PH → L1/D5` di `F.Cu` lebar (≥ 0.6 mm) tanpa via (lanjutan P1-D) |
| L-4 | 🟠 | Sense `INA226 Vin+` tidak Kelvin: di-tap di via (25.44, 10.92), ±1.6 mm trace + 1 via **sebelum** pad `R24.1` | Hambatan tembaga ±1–2 mΩ ikut terukur bersama shunt 20 mΩ → arus terbaca **±5–10 % lebih tinggi**, plus drift tempco Cu 0.39 %/°C | Tarik `Vin+` dan `Vin-` langsung dari sisi dalam pad `R24`. Sementara bisa dikalibrasi di firmware |
| L-5 | 🟠 | Zone GND: koneksi pad = *thermal*, spoke **0.2 mm**. Pad GND `J1` (A1/B12, A12/B1) masing-masing hanya punya 1 trace 0.2 mm + spoke | Arus balik 3 A lewat spoke tipis → titik panas kecil, ketahanan short buruk | Spoke zone → 0.5 mm, atau set pad power (`J1` GND, `J3.2`, `D1`/`D2`/`D5`, `C2`–`C4`) ke *solid* |
| L-6 | 🟢 | Backbone `VBUS_PD` 1.0 mm di `B.Cu` sepanjang 17 mm membelah GND plane `B.Cu` secara diagonal | ΔT ≈ +17 °C @3 A, return path memutar | Bisa diterima. Lebih baik rute di `F.Cu` lalu biarkan `B.Cu` utuh |
| L-7 | 🟢 | `C12` (decoupling `INA226`) ±6 mm dari `U3` | Minor | Dekatkan ≤ 2 mm |
| L-8 | 🟢 | Silk board masih "**Rev-B**". `TP3` tertutup modul OLED saat modul terpasang | Kosmetik | Ganti teks ke `Rev-B.1` |

**Yang sudah baik:** GND plane penuh 2 layer, leher `J1` 0.6/0.8 mm, `COMMON_S` 1.4–2.0 mm + 3 via, `VOUT` 1.2 mm, return `D1` 2 via, clearance 0.15 mm cukup untuk ≤ 20 V (IPC-2221 B2 butuh 0.1 mm), `Q1`/`Q2`/`R24` berada di zona yang terpisah dari logic.

---

## 3. Skematik

| ID | Tingkat | Temuan | Perbaikan |
|---|---|---|---|
| SC-1 | 🔴 | = S-1 (`J4.1` di `3V3_LOGIC`) | Lihat S-1 |
| SC-2 | 🟠 | **`R10` = 10 kΩ di skematik**, padahal docs/06–07 menyebut 22 kΩ "sudah benar". Nilai berubah 22 k → 10 k di commit `6be3ead`. Dengan 10 k: \|V<sub>GS</sub>\| @5 V = 5 × 10/12.2 ≈ **4.0 V** (dengan 22 k ≈ 4.5 V). Turn-off lebih cepat (τ ≈ 51 µs vs 113 µs), tetapi R<sub>DS(on)</sub> `DMP6023LE` hanya dispesifikasikan di −4.5 V / −10 V | Putuskan nilai yang benar. Bila tetap 10 k: verifikasi kurva R<sub>DS(on)</sub> @−4 V di datasheet dan cek suhu pada 5 V/3 A. Bila 22 k: kembalikan nilainya. Lalu samakan dokumen |
| SC-3 | 🟠 | Proteksi yang belum ada: ESD (P2-B), fuse (P2-C), UVLO buck (P2-J) | Lihat S-3, S-6 |
| SC-4 | 🟢 | `IO20`/`IO21` (UART0) dipakai tombol → tidak ada log serial. Flash/debug hanya lewat USB `J4` | Info, OK |
| SC-5 | 🟢 | `IO9` = tombol ON/OFF = strap boot. Menahan ON/OFF saat power-up → masuk download mode | Info: dokumentasikan di manual |
| SC-6 | 🟢 | Pinout `J2` = `GND, VCC, SCL, SDA`. Sebagian modul SSD1306 memakai urutan `VCC, GND, …` | Saat membeli modul, cocokkan urutan pin. Modul terbalik = rusak |

**Sudah diverifikasi benar:**
- Back-to-back PMOS: body diode `Q1`/`Q2` saling berlawanan sehingga memblok dua arah saat OFF.
- Zener `D3` 10 V membatasi V<sub>GS</sub> pada 20 V (arus zener ±3.5 mA).
- Trip hardware `ALERT → D4 → NODE_TRIP`: V<sub>B</sub> ≈ 0.18 V → `Q3` OFF.
- CH224K: `DP = DM` dan pin `VBUS` NC sesuai manual §5.5. Default `CFG1` pull-up → 5 V.
- Buck `TPS54260`: FB 68 k/22 k → **3.27 V**, `R_T` 240 k → ±490 kHz, D ≈ 0.165 @20 V (t<sub>on</sub> 0.33 µs > min 130 ns), ripple `L1` ±0.56 A<sub>pp</sub>, EN di-clamp zener 3.6 V.
- `INA226`: shunt 20 mΩ → full-scale 4.096 A, alamat 0x40, `Vbus` di sisi output.
- ESP32: strap `IO2`/`IO8` pull-up, `EN` RC 10 k/1 µF (τ 10 ms).

---

## 4. Prioritas Sebelum Fabrikasi

1. **L-1** via paralel di jalur `VBUS_PD`. Mudah, efeknya besar.
2. **S-1** putuskan `J4.1` dari 3V3.
3. **L-2** geser `U4` + perluas keepout antena.
4. **SC-2** putuskan nilai `R10`.
5. **L-4** Kelvin `INA226`, **L-3** hot loop buck, **L-5** spoke GND.
6. Firmware wajib: S-2, S-5, S-7.

---

## 5. Status Perbaikan (2026-12-05)

| ID | Perubahan | Status |
|---|---|---|
| L-1 | Titik transisi `VBUS_PD` (11.81, 22.84): **+4 via** (blok tembaga 1.0 mm di `F.Cu` dan `B.Cu`). Titik (25.44, 10.92): **+3 via**. Total via `VBUS_PD` 4 → 11 | ✅ Tertutup |
| S-1 / SC-1 | `J4.1` dilepas dari `3V3_LOGIC` (skematik: *no-connect*; PCB: net `unconnected-(J4-Pin_1-Pad1)`). Jalur 3V3 ke OLED `J2.2`, yang sebelumnya numpang lewat pad `J4.1`, dirutekan ulang lewat via baru di (7.1, 36.0). Silk `3V3` → `NC` | ✅ Tertutup |
| L-2 | Keepout antena diperluas dari x 76.5–85 / y 20–44 menjadi **x 73.2–85 / y 17–47** (tracks, vias, pour dilarang). Terverifikasi **0 titik fill GND** di bawah area antena pada kedua layer. Modul tidak dipindah (memindahkan berarti merutekan ulang 19 pin); antena kini berada di atas FR-4 tanpa tembaga sampai tepi board | ✅ Tertutup (opsi keepout) |
| SC-2 | `R10` dikembalikan ke **22 kΩ** (skematik + PCB), sesuai analisis gate-drive docs/06 (\|V<sub>GS</sub>\| ≈ 4.5 V @5 V, R<sub>DS(on)</sub> terspesifikasi). Perubahan ke 10 k di `6be3ead` tidak terdokumentasi dan dianggap tidak disengaja | ✅ Tertutup |
| L-8 | Silk judul → `Rev-B.1` | ✅ Tertutup |
| L-3 | Hot loop buck: `D5` diputar 180° sehingga katoda tepat di sebelah `U2.PH`. Switch node kini **100 % `F.Cu`, 0 via**, total ±8.4 mm (0.3 → 0.8 → 1.0 mm), sebelumnya 0.2 mm + 2 via lewat `B.Cu`. `C4` dipindah menempel di pin `VIN` (±2.3 mm, sebelumnya ±5.7 mm trace 0.2 mm) dengan 2 via GND langsung ke plane. Anoda `D5` turun ke plane lewat 2 via | ✅ Tertutup |
| L-4 | Sense `INA226 Vin+` kini Kelvin: trace 0.25 mm langsung dari sisi bawah pad `R24.1`, lalu via tersendiri dan `B.Cu` ke `U3.10`. Cabang lama yang men-tap jalur arus utama dihapus. `Vin-` sudah ter-tap di pad `R24.2` | ✅ Tertutup |
| L-5 | Spoke thermal zone GND 0.2 → **0.5 mm** (gap 0.25). Pad power SMD (`J1` GND ×4, `D1.2`, `D2.2`, `D5.2`) dan 6 thermal via EPAD `U2` diset **solid**. Pad THT (`J3.2`, shield `J1`) tetap thermal agar mudah disolder | ✅ Tertutup |
| DFM JLC | Aturan DRC diperketat ke batas JLC 2 layer (drill ≥ 0.3 mm, via ≥ 0.5 mm, lubang ke lubang ≥ 0.5 mm). Thermal via `U2` 0.2 → 0.3/0.6 mm. Thermal via modul `U4` 12 × 0.2 mm → 6 × 0.3/0.6 mm (grid 1.1 mm). 2 kelompok via `COMMON_S` dirapikan (jarak lubang 0.4 → ≥ 0.5 mm) | ✅ Tertutup |
| P1-I | Paket manufaktur JLCPCB dibuat: [`manufacturing/`](../manufacturing/README.md) (Gerber zip, BOM, CPL, daftar THT) | ✅ Tertutup |
| S-2…S-8 | Firmware / opsi hardware lanjutan | ⏳ |

**Gerbang setelah perbaikan:** ERC **0** · DRC **0 error / 0 unconnected / 0 parity** · 1 warning (`ESP32-C3-WROOM-02` lib mismatch, disengaja).

Case 3D-print dan mockup OLED: lihat [`mechanical/README.md`](../mechanical/README.md).
