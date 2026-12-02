# Audit Komprehensif — USB-C PD Mini Smart Power Supply (Rev-B)

**Dokumen konsolidasi seluruh temuan audit.**

| Item | Nilai |
|---|---|
| Tanggal audit | 2026-12-01 |
| Commit yang diaudit | `b546302` — *fix(pcb): assign 3D STEP model to USB-C receptacle J1* |
| Tool verifikasi | `kicad-cli 9.0.9` (ERC, DRC, BOM, netlist) + parsing langsung `.kicad_sch` / `.kicad_pcb` |
| Cakupan | Seluruh dokumentasi `docs/`, schematic, PCB, project settings |
| Sifat pekerjaan | Read-only (tidak ada file desain yang diubah) |
| Total temuan | **3 P0 · 6 P1 · 10 P2** (19 temuan) |
| Status perbaikan | **1 dari 3 P0 selesai** (P0-1 ✅) |

> Dokumen ini menggabungkan seluruh temuan dari audit terbaru ke dalam satu rujukan tunggal. Dokumen review lama (`review-usb-c-pd-mini-smart-power-supply.md`, `review-terbaru-usb-c-pd-mini-smart-power-supply.md`) tetap dipertahankan sebagai riwayat, tetapi **dokumen ini yang menjadi acuan status terkini**.

---

## 1. Ringkasan Eksekutif

Proyek ini secara dokumentasi sudah matang (arsitektur, FMEA, kalkulasi, pin mapping, state machine), dan secara KiCad **bersih dari pelanggaran ERC maupun DRC** (`0 violation` / `0 error` / `0 unconnected`). Namun kebersihan tool tidak sama dengan kebenaran rangkaian: ada **tiga cacat fungsional/safety yang tidak terdeteksi ERC/DRC** karena aturan DRC tidak memeriksa rating absolut komponen, kesesuaian pad dengan pin net, atau kecukupan komponen wajib USB-C.

Ketiganya adalah **blocker fabrikasi**: board Rev-B dalam kondisi sekarang berisiko merusak IC, tidak berfungsi sebagai perangkat USB-C PD yang valid, dan/atau gagal pada pengujian pertama.

### Verdict kesiapan

| Tahap | Status | Alasan |
|---|---|---|
| Dokumentasi konsep & arsitektur | ✅ Siap | Lengkap, konsisten secara internal, FMEA ada |
| Schematic (ERC) | ⚠️ Lulus tool, **gagal engineering** | ERC 0 violation, tetapi 3 cacat P0 tidak terdeteksi |
| PCB (DRC) | ⚠️ Lulus tool, **belum layak fab** | DRC 0 error, tetapi lebar daya di bawah target & tanpa GND plane bawah |
| BOM / produksi | ❌ Belum siap | Annotation error (`R_SHUNT?`), referensi non-standar, CPL belum ada |
| Firmware | ❌ Kosong | Folder `firmware/` tidak berisi apa pun |
| Manufacturing | ❌ Kosong | Folder `manufacturing/` tidak berisi apa pun |

**Kesimpulan:** jangan kirim ke fabrikasi sebelum P0 diperbaiki dan diverifikasi ulang. Estimasi perbaikan P0: perubahan kecil di schematic + footprint (1–2 jam kerja), lalu rerun ERC/DRC.

---

## 2. Metodologi & Batas Verifikasi

### Yang benar-benar dijalankan

```bash
kicad-cli sch erc  hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/erc.rpt
kicad-cli pcb drc  hardware/usbc_pd_smart_psu.kicad_pcb -o /tmp/an/drc.rpt
kicad-cli sch export bom     hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/bom.csv
kicad-cli sch export netlist hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/an/net.net
```

### Hasil mentah

| Pemeriksaan | Hasil |
|---|---|
| ERC | `Found 0 violations` |
| DRC | `Found 5 violations`, `Found 0 unconnected items` |
| DRC — rincian 5 warning | 4× footprint `MountingHole_3.2mm` tidak ditemukan di library; 1× mismatch `ESP32-C3-WROOM-02` (nilai `-N4` vs footprint) |
| BOM | 39 baris, `Warning: schematic has annotation errors`, reference `R_SHUNT?` |
| Netlist | 40 net, mapping pin ESP32-C3 / CH224K / INA226 diperiksa manual |

### Batas (yang **tidak** diverifikasi)

- Tidak ada simulasi SPICE (loop kompensasi, transient load step, stabilitas buck).
- Tidak ada pengukuran fisik, tidak ada prototipe.
- Tidak ada thermal simulation; angka termal di dokumen adalah perhitungan tangan.
- Tidak ada review DFM fabrikasi ( annular ring, solder mask, panelisasi).
- Rating komponen diverifikasi dari datasheet publik, bukan dari dokumen proyek.

---

## 3. Peta Proyek

### Struktur berkas

| Path | Isi | Status |
|---|---|---|
| `README.md` | Ringkasan proyek | Judul masih "Pra-PCB", mengklaim firmware/manufacturing sudah berisi output |
| `docs/01`–`04` | Arsitektur, BOM, kalkulasi, firmware | Rev-B, tetapi ada drift komponen |
| `docs/design-spec.md` | Spesifikasi Phase 1 & roadmap | Masih Rev-A (`INA219`, `SMBJ24A`) |
| `docs/phase2-engineering-bom.md` | Konsolidasi Phase 2 | Masih Rev-A (`SY8303`, `AO4407A`, `MINI-1`) |
| `docs/PROJECT_OVERVIEW.md` | Ringkasan konsep | Masih Rev-A |
| `docs/review-*.md` | Riwayat review | Sebagian temuan lama masih relevan |
| `hardware/usbc_pd_smart_psu.kicad_sch` | Schematic | 61 komponen |
| `hardware/usbc_pd_smart_psu.kicad_pcb` | PCB routed | 85 × 54 mm |
| `hardware/usbc_pd_smart_psu.kicad_pro` | Aturan DRC/ERC | `drc_exclusions: []` |
| `firmware/` | — | **Kosong** |
| `manufacturing/` | — | **Kosong** |

### Statistik PCB terukur

| Metrik | Nilai |
|---|---|
| Total footprint | 65 (61 komponen + 4 mounting hole) |
| Net | 40 |
| Segmen track | 518 |
| Via | 55 × (0.6 mm / 0.3 mm drill) |
| Zone copper | 2 (keduanya GND di `F.Cu`) |
| Outline | 85 × 54 mm, 4 garis + 4 arc |
| Layer komponen | Semua footprint di `F.Cu` (single-side assembly) |
| Antenna keepout | `x = 78–85`, `y = 20–44` (di belakang modul ESP32) |

---

## 4. Kekuatan Proyek

Perlu dicatat agar perbaikan tidak menghapus hal yang sudah benar:

1. **Dokumentasi berlapis dan saling merujuk** — arsitektur → BOM → kalkulasi → firmware, dengan indeks di `docs/README.md`.
2. **FMEA sudah ada** dengan status verifikasi yang ditulis jujur (bukan semua "OK").
3. **Kalkulasi teknik ada angkanya** — koordinasi surge, dropper CH224K, kalibrasi shunt 20 mΩ, gate charge, fast-trip OCP.
4. **Arsitektur proteksi berlapis** — TVS + back-to-back FET + eFuse/OCP + INA226 alert.
5. **Pemilihan PD-Only yang tepat** — `CH224K` dengan `DP=DM` strap, bukan chip PD sink penuh yang overkill.
6. **PCB sudah fully routed** — bukan ratsnest; 0 unconnected.
7. **ERC bersih** dan DRC hanya menyisakan warning library, bukan pelanggaran geometri.
8. **Pemisahan daya/sinyal sudah dicoba** — zona GND `F.Cu`, antenna keepout dihormati.
9. **ESP32-C3 native USB** dipakai untuk D+/D− (bukan USB-UART bridge tambahan).
10. **Riwayat review terdokumentasi** — jarang ada proyek hobby yang menyimpan jejak keputusan seperti ini.

---

## 5. TEMUAN P0 — Blocker Fabrikasi

> P0 = board tidak boleh difabrikasi sebelum diperbaiki. Berdampak pada keselamatan komponen atau fungsi inti.

### P0-1 — Pin `EN` TPS54260 terhubung langsung ke `VBUS_PD` 20 V (melebihi absolute maximum 5 V)

> **Status: ✅ DIPERBAIKI (2026-12-01)**
> - `R23` diubah dari `100 kΩ` → **`10 kΩ`** (seri dari `VBUS_PD` ke `BUCK_EN`).
> - Ditambah **`D6` = `BZT52C3V6`** (zener 3.6 V, SOD-123F) dari `BUCK_EN` ke `GND` sebagai clamp.
> - Hasil: pada `VBUS 5 V` → `EN ≈ 3.4 V` (buck hidup), pada `VBUS 20 V` → `EN ≈ 3.6 V` (margin **1.4 V** di bawah abs max 5 V).
> - Divider resistor murni **tidak dipakai** karena rentang `5–20 V` (4:1) menuntut rasio tepat `0.25` di kedua ujung — tidak ada margin. Clamp zener adalah satu-satunya opsi yang aman untuk kedua ujung.
> - Verifikasi: ERC `0 violation`, DRC `0 error / 0 unconnected` (hanya 5 warning library lama), netlist `BUCK_EN` = `D6` pin 1 (K) + `R23` pin 2 + `U2` pin 3, BOM memuat `D6`/`R23 10k`.

**Bukti (kondisi awal)**

- Schematic: `R23` = `100k`, pin 1 → net `VBUS_PD`, pin 2 → net `BUCK_EN` → `U2` pin 3 (`EN`).
- Netlist: `BUCK_EN` hanya berisi `R23` pin 2 dan `U2` pin 3. **Tidak ada resistor ke GND** — jadi tidak ada divider, hanya seri.
- Karena `EN` berimpedansi tinggi (source current typ. 100 µA), tidak ada pembagi: tegangan `EN` akan naik mendekati `VBUS_PD`.
- Datasheet TPS54260: **absolute maximum `EN` = 5 V**.

**Dampak**

Saat PD menegosiasikan 20 V, `EN` akan melihat ±20 V → melanggar absolute maximum, arus injeksi ke pin melebihi rating, IC berpotensi rusak permanen atau perilaku tak terdefinisi (buck bisa mati total atau justru selalu aktif). Ini adalah kegagalan yang **tidak muncul di ERC** karena ERC tidak memeriksa rating absolut.

**Perbaikan yang disarankan (dan yang diterapkan)**

- **Diterapkan:** `R23` `10 kΩ` seri + zener `3.6 V` ke GND. Ini memberi `EN` di kisaran `3.4–3.6 V` untuk seluruh rentang `5–20 V`.
- Pembagi resistor murni ditolak secara analitis: `V_EN = VBUS · R_bot/(R_top+R_bot)`. Agar buck hidup di `5 V` perlu rasio ≥ `0.25`; agar `EN ≤ 5 V` di `20 V` perlu rasio ≤ `0.25`. Keduanya hanya bertemu tepat di batas — tanpa margin.
- Opsi lain bila ingin tanpa zener: aktifkan buck dari rail yang memang terbatas (mis. `CH224K_VDD ~3.3 V`), tetapi ini menambah ketergantungan start-up pada `CH224K` sehingga tidak dipilih.
- **Belum diterapkan (opsional):** kapasitor `1–10 nF` dari `EN` ke GND untuk filtering noise. Tidak wajib untuk fungsi, tetapi disarankan bila `BUCK_EN` panjang.

---

### P0-2 — CH224K tidak punya koneksi GND fisik (EPAD hilang di footprint)

**Bukti**

- Datasheet CH224K: satu-satunya pin GND adalah **pin 0 / EPAD** (pin 11 pada simbol).
- Simbol/schematic: `U1` pin 11 terhubung ke net `GND` (benar secara logika).
- Footprint terpasang: `Package_SO:SSOP-10_3.9x4.9mm_P1.00mm` — hasil parsing blok footprint hanya berisi **pad `1`–`10`**, **tidak ada pad EPAD/thermal pad**.
- Akibatnya net `GND` untuk `U1` tidak punya pad solder sama sekali.

**Dampak**

Chip tidak mendapat ground → tidak akan berfungsi. Lebih buruk: seluruh arus return chip harus lewat jalur parasitic, dan jika ada jalur alternatif (mis. lewat pin lain yang terhubung ke ground sistem) arus bisa mengalir lewat struktur yang tidak dirancang untuk itu. Ini adalah **kegagalan total fungsi PD**, bukan sekadar degradasi.

**Perbaikan yang disarankan**

- Ganti footprint ke varian dengan EPAD, mis. `Package_SO:SSOP-10_3.9x4.9mm_P1.00mm_EPAD` (atau footprint WCH resmi dari library mereka).
- Pastikan pad EPAD diberi nomor `11` (atau `0`) agar net `GND` benar-benar tersambung.
- Tambahkan via thermal di bawah EPAD (minimal 4× via 0.3 mm) dan solder paste opening yang memadai.
- Rerun DRC dan cek "unconnected items" — saat ini 0 karena KiCad menganggap pin 11 tidak punya pad, bukan karena tersambung.

---

### P0-3 — Tidak ada resistor `Rd` 5.1 kΩ di `CC1`/`CC2` (perangkat bukan sink USB-C yang valid)

**Bukti**

- Netlist: `USB_CC1` = `J1` pin A5 + `U1` pin 7. `USB_CC2` = `J1` pin B5 + `U1` pin 6. **Hanya dua node per net** — tidak ada resistor ke GND.
- Referensi desain WCH untuk female port / sink PD menempatkan **5.1 kΩ Rd** dari masing-masing CC ke GND.
- `CH224K` memakai CC untuk mendeteksi orientasi & peran, tetapi Rd tetap diperlukan agar source (charger/host) bisa mendeteksi bahwa perangkat adalah sink dan mengaktifkan VBUS pada level yang benar.

**Dampak**

- Source USB-C tidak akan mendeteksi perangkat sebagai sink valid → **VBUS mungkin tidak pernah aktif** (tergantung source; banyak charger portabel menolak memberi daya tanpa Rd).
- Negosiasi PD bisa gagal atau tidak stabil.
- Berisiko sebagai **perangkat non-compliant USB-C** — tidak lulus pengujian compliance, dan bisa berperilaku aneh dengan charger tertentu (mis. charger GaN yang strict).
- Ini juga tidak terdeteksi ERC karena ERC tidak tahu aturan USB-C.

**Perbaikan yang disarankan**

- Tambahkan `R_CC1` dan `R_CC2`, masing-masing **5.1 kΩ ±5%** dari `USB_CC1`/`USB_CC2` ke `GND`, ditempatkan sedekat mungkin ke konektor `J1`.
- Gunakan 1% jika ingin margin deteksi lebih baik; 5.1 kΩ adalah nilai standar USB-C untuk sink.
- Perhatikan: `CH224K` punya pin CC sendiri — pastikan resistor tidak mengganggu pembacaan chip. Referensi WCH menempatkan Rd paralel terhadap pin CC chip, jadi aman.
- Tambahkan juga kapasitor kecil (mis. 100 pF–1 nF) ke GND untuk ESD/EMI jika ruang memungkinkan.

---

## 6. TEMUAN P1 — Harus Diperbaiki Sebelum Fabrikasi

> P1 = tidak langsung merusak, tetapi menurunkan keandalan, kualitas daya, atau meninggalkan jebakan produksi.

### P1-1 — Lebar trace daya di bawah target desain

**Target dokumen:** `docs/03` menetapkan ≥ 2.0 mm untuk jalur daya.

**Aktual terukur di PCB:**

| Net | Lebar maksimum terukur | Arus desain | Catatan |
|---|---|---|---|
| `COMMON_S` | **0.35 mm** | hingga 3 A | Paling kritis — jauh di bawah target, berisiko drop tegangan & pemanasan |
| `VBUS_PD` | 1.0 mm | hingga 3 A | Di bawah target |
| `VBUS_SHUNT` | 1.2 mm | hingga 3 A | Di bawah target |
| `VOUT` | 1.2 mm | hingga 3 A | Di bawah target |

**Dampak**

- `COMMON_S` 0.35 mm pada 3 A (1 oz Cu) ≈ resistansi tinggi, drop tegangan dan panas lokal signifikan, plus potensi electromigration pada jangka panjang.
- Semua jalur daya < 2.0 mm berarti **dokumen dan PCB tidak konsisten**, dan rantai kelistrikan tidak sesuai kalkulasi.
- Pada beban 3 A kontinu, kenaikan suhu trace bisa melampaui asumsi desain.

**Perbaikan**

- Lebarkan `COMMON_S`, `VBUS_PD`, `VBUS_SHUNT`, `VOUT` ke ≥ 2.0 mm (atau gunakan copper pour untuk jalur utama).
- Jika ruang tidak cukup, ubah ke 2 oz Cu, atau pakai via/pour ganda, atau turunkan rating arus kontinu yang diklaim di dokumen.
- Verifikasi ulang dengan kalkulator lebar trace (IPC-2221) dan catat asumsi suhu.

### P1-2 — Tidak ada GND plane di `B.Cu`

**Bukti:** hanya 2 zone, keduanya GND di `F.Cu`. `B.Cu` tidak punya zone.

**Dampak**

- Impedansi return tinggi, loop area besar → EMI lebih buruk, terutama untuk buck switching dan USB.
- Tidak ada shielding di bawah modul ESP32 (antenna keepout tetap harus dihormati, tetapi area lain bisa diisi).
- Kualitas sinyal D+/D− dan stabilitas ADC INA226 berpotensi terpengaruh.

**Perbaikan**

- Tambahkan zone GND penuh di `B.Cu`, sambungkan ke `F.Cu` dengan via stitching di sekeliling board dan di sekitar buck.
- Tetap kosongkan area antenna keepout `x = 78–85, y = 20–44`.

### P1-3 — Annotation error & reference non-standar (`R_SHUNT`)

**Bukti**

- BOM export: `Warning: schematic has annotation errors`.
- Reference komponen shunt adalah string `R_SHUNT`, bukan format prefix + angka (`R` + nomor).
- Akibatnya muncul `R_SHUNT?` di BOM dan CPL akan gagal/kacau.

**Dampak**

- BOM/CPL tidak bisa dipakai langsung untuk assembly; posisi komponen bisa salah atau komponen terlewat.
- Tool pick-and-place dan fabrikasi umumnya memerlukan reference format standar.

**Perbaikan**

- Re-annotate schematic (Tools → Annotate Schematic) sehingga menjadi mis. `R24`.
- Perbarui semua rujukan di dokumen (`R_SHUNT` → `R24`).
- Rerun export BOM sampai tidak ada warning annotation.

### P1-4 — Dokumentasi drift: Rev-A vs Rev-B

**Bukti**

| Dokumen | Masih menyebut | Aktual PCB |
|---|---|---|
| `docs/PROJECT_OVERVIEW.md` | `INA219`, `SMBJ24A`, single FET | `INA226`, `SMBJ22A`, back-to-back |
| `docs/design-spec.md` | `INA219`, `SMBJ24A` | `INA226`, `SMBJ22A` |
| `docs/phase2-engineering-bom.md` | `SY8303`, `AO4407A`, `ESP32-C3-MINI-1` | `TPS54260DGQ`, `DMP6023LE`, `WROOM-02` |
| `docs/02-komponen-dan-bom.md` | `SCT2632STER`, `MINI-1-N4` | `TPS54260DGQ`, `WROOM-02-N4` |
| `docs/01` (baris surge) | `SCT2632` | `TPS54260DGQ` |
| `docs/README.md` | "sebelum Phase 3" | Sudah Phase 3/4 (PCB routed) |
| `README.md` | "Pra-PCB", firmware & manufacturing "berisi" | PCB sudah routed, folder kosong |
| `docs/04` | EN "10 kΩ pull-up + 1 µF" | `R23` 100k seri ke `VBUS_PD` |

**Dampak**

Siapa pun yang membaca dokumen akan mendapat BOM dan arsitektur yang salah. Ini adalah risiko nyata saat produksi atau saat orang lain mengambil alih proyek.

**Perbaikan**

- Pilih satu baseline (Rev-B aktual) dan perbarui seluruh dokumen, atau tandai dokumen lama secara eksplisit sebagai "arsip Rev-A — jangan dipakai".
- Perbarui `docs/README.md` agar mencerminkan status sebenarnya (Phase 3 selesai, PCB routed, Phase 4/5 berjalan).
- Perbaiki `README.md` (judul + klaim firmware/manufacturing).

### P1-5 — Phase 5, firmware, dan manufacturing kosong

**Bukti:** `firmware/` dan `manufacturing/` kosong; `docs/design-spec.md` Phase 5 belum dicentang.

**Dampak**

- Board tanpa firmware = tidak bisa menguji OCP, voltage setting, atau telemetri.
- Tanpa output manufacturing (Gerber, drill, CPL, BOM final), board tidak bisa diproduksi.

**Perbaikan**

- Isi minimal: firmware ESP32-C3 (inisialisasi I2C INA226, baca V/I/P, kontrol `LOAD_EN`, handle alert), dokumentasi pin, dan skrip build.
- Hasilkan Gerber + drill + BOM + CPL ke `manufacturing/` setelah P0/P1 selesai.
- Centang checklist Phase 5 hanya setelah artefak benar-benar ada.

### P1-6 — Tidak ada test point & fiducial

**Bukti:** tidak ada footprint test point maupun fiducial di PCB (hanya 61 komponen + 4 mounting hole).

**Dampak**

- Bring-up dan debugging sulit (harus probe langsung ke pad komponen).
- Assembly otomatis presisi rendah tanpa fiducial; pick-and-place bisa offset.

**Perbaikan**

- Tambahkan test point untuk minimal: `VBUS_PD`, `VBUS_SHUNT`, `VOUT`, `BUCK_EN`, `3V3`, `GND`, `SDA`, `SCL`, `ALERT`, `USB_DP`, `USB_DN`.
- Tambahkan 3 fiducial (2 diagonal + 1) di sisi komponen, dan 3 di sisi solder jika double-side assembly.

---

## 7. TEMUAN P2 — Penyempurnaan & Ketahanan

> P2 = bukan blocker, tetapi meningkatkan kualitas, keselamatan jangka panjang, atau kesiapan produksi.

### P2-1 — `J4` terpasang padahal dokumen menyebut DNP
PCB memasang `J4`, sementara dokumen menyatakan DNP. Perlu keputusan eksplisit: pasang (dan perbarui dokumen) atau set `dnp` di schematic/PCB.

### P2-2 — Tidak ada ESD protection pada D+/D−, CC, dan output
Tidak ada TVS/ESD array pada jalur USB data, CC, atau output. Untuk perangkat yang sering dicolok, ini risiko kerusakan ESP32-C3/CH224K. Pertimbangkan ESD array (mis. `USBLC6-2SC6` untuk data+CC, atau TVS kecil di output).

### P2-3 — Kapasitansi output hanya 1.1 µF
Untuk buck 3 A, 1.1 µF output sangat kecil — ripple tinggi dan respons load step buruk. Evaluasi ulang nilai output cap terhadap ripple target dan stabilitas loop (ikuti rekomendasi datasheet TPS54260).

### P2-4 — Disipasi CH224K mendekati batas
Perhitungan dropper menunjukkan disipasi ±273 mW terhadap absolute max package 400 mW (**±68%**). Margin tipis, terutama pada ambient tinggi. Pertimbangkan dropper resistor eksternal atau pakai LDO kecil, atau verifikasi ulang dengan VDD aktual.

### P2-5 — Tidak ada fuse/PTC di input
Tidak ada proteksi arus input selain eFuse/OCP sisi output. PTC atau fuse kecil di `VBUS_PD` akan melindungi terhadap short di board dan melengkapi TVS.

### P2-6 — Title block tanpa revision
Title block schematic/PCB tidak mencantumkan revision yang jelas. Untuk proyek yang punya Rev-A/Rev-B, ini menyulitkan pelacakan. Isi `Rev: B` dan tanggal.

### P2-7 — Tidak ada `LICENSE`
Repo publik tetapi tanpa berkas lisensi → status hukum penggunaan ulang tidak jelas. Tambahkan `LICENSE` (mis. CERN-OHL-S untuk hardware, MIT untuk firmware).

### P2-8 — Semua komponen di `F.Cu`
Single-side assembly bagus untuk biaya, tetapi menambah kepadatan di sisi atas. Bukan masalah, hanya perlu dicatat agar tidak dianggap double-side saat memesan assembly.

### P2-9 — DRC warning library belum dibereskan
4× `MountingHole_3.2mm` tidak ditemukan, 1× mismatch `ESP32-C3-WROOM-02` (`-N4`). Ini akan muncul lagi setiap DRC dan menyamarkan warning nyata. Perbaiki nama footprint / sinkronkan library.

### P2-10 — Tidak ada dokumentasi urutan bring-up & kriteria lulus
Belum ada prosedur bring-up (urutan power, titik ukur, nilai harapan) dan kriteria lulus uji (ripple, akurasi OCP, suhu). Ini penting agar board pertama bisa diuji secara sistematis, bukan trial-and-error.

---

## 8. Matriks Temuan & Prioritas

| ID | Temuan | Kategori | Dampak | Blocker fab? |
|---|---|---|---|---|
| P0-1 ✅ | `EN` TPS54260 ke `VBUS_PD` 20 V | Safety/rating | IC rusak | ✅ Ya (sudah diperbaiki) |
| P0-2 | CH224K tanpa EPAD/GND | Fungsi inti | Chip mati | ✅ Ya |
| P0-3 | Tidak ada Rd 5.1 kΩ di CC | Compliance/fungsi | Tidak dapat daya | ✅ Ya |
| P1-1 | Lebar trace daya < target | Kualitas daya | Drop/panas | ⚠️ Sebaiknya |
| P1-2 | Tanpa GND plane `B.Cu` | EMI/signal | Noise, EMI | ⚠️ Sebaiknya |
| P1-3 | Annotation `R_SHUNT?` | Produksi | BOM/CPL gagal | ⚠️ Sebaiknya |
| P1-4 | Dokumentasi drift Rev-A | Kebenaran | Salah BOM | ⚠️ Sebaiknya |
| P1-5 | Firmware/manufacturing kosong | Kelengkapan | Tidak bisa uji/produksi | ⚠️ Sebaiknya |
| P1-6 | Tanpa test point/fiducial | Bring-up/assembly | Sulit debug | ❌ Tidak |
| P2-1 | `J4` vs DNP | Konsistensi | Bingung saat assembly | ❌ Tidak |
| P2-2 | Tanpa ESD | Ketahanan | Risiko rusak | ❌ Tidak |
| P2-3 | Output cap 1.1 µF | Ripple/stabilitas | Ripple tinggi | ❌ Tidak |
| P2-4 | Disipasi CH224K 68% | Termal | Margin tipis | ❌ Tidak |
| P2-5 | Tanpa fuse input | Safety | Short tak terlindungi | ❌ Tidak |
| P2-6 | Title block tanpa rev | Traceability | Sulit lacak | ❌ Tidak |
| P2-7 | Tanpa LICENSE | Legal | Status tidak jelas | ❌ Tidak |
| P2-8 | Single-side assembly | Catatan | Kepadatan atas | ❌ Tidak |
| P2-9 | DRC warning library | Higiene | Menyamarkan warning | ❌ Tidak |
| P2-10 | Tanpa prosedur bring-up | Proses | Uji tak sistematis | ❌ Tidak |

---

## 9. Urutan Perbaikan yang Disarankan

### Langkah 1 — Perbaiki P0 (wajib, sebelum apa pun)

1. Ubah jaringan `EN`: tambahkan divider + kapasitor, sesuaikan dengan titik nyala yang diinginkan.
2. Ganti footprint `U1` ke varian EPAD dan sambungkan pad ke `GND`.
3. Tambahkan `R_CC1`/`R_CC2` 5.1 kΩ ke GND di dekat `J1`.
4. Rerun `kicad-cli sch erc` dan `kicad-cli pcb drc`; pastikan 0 violation/error.
5. Perbarui `docs/04` (bagian EN) agar sesuai.

### Langkah 2 — Perbaiki P1 (sebelum fabrikasi)

1. Lebarkan jalur daya ≥ 2.0 mm (atau putuskan rating arus baru dan catat).
2. Tambah zone GND `B.Cu` + via stitching.
3. Re-annotate `R_SHUNT` → `R24`, perbarui dokumen, ekspor BOM bersih.
4. Sinkronkan seluruh dokumentasi ke Rev-B (atau arsipkan Rev-A secara eksplisit).
5. Tambah test point + fiducial.
6. Isi `firmware/` dan `manufacturing/`.

### Langkah 3 — P2 (bertahap)

1. Keputusan `J4` (pasang atau DNP).
2. ESD protection di data/CC/output.
3. Evaluasi output cap dan disipasi CH224K terhadap datasheet.
4. Tambah fuse/PTC input.
5. Title block revision + `LICENSE`.
6. Bereskan warning library DRC.
7. Tulis prosedur bring-up dan kriteria lulus.

---

## 10. Lampiran — Data Netlist Kunci

| Net | Anggota | Catatan |
|---|---|---|
| `BUCK_EN` | `R23` pin 2, `U2` pin 3 | Tidak ada jalur ke GND → tidak ada divider (**P0-1**) |
| `VBUS_PD` | `R_SHUNT` pin 1, `U2` pin 2, `U3` pin 10, `J1` A4/A9/B4/B9, `R23` pin 1 | Rail utama setelah konektor |
| `VBUS_SHUNT` | `Q1` pin 2, `R_SHUNT` pin 2, `U3` pin 8/9 | Sisi shunt ke FET |
| `GND` | termasuk `U1` pin 11 | Pin 11 = EPAD, **tidak ada pad** (**P0-2**) |
| `USB_CC1` | `J1` A5, `U1` pin 7 | Tidak ada Rd (**P0-3**) |
| `USB_CC2` | `J1` B5, `U1` pin 6 | Tidak ada Rd (**P0-3**) |
| `USB_DP` | `U4` pin 14 | ESP32-C3 GPIO19 native USB |
| `USB_DN` | `U4` pin 13 | ESP32-C3 GPIO18 native USB |
| `BTN_VOLT` | `U4` pin 11 | GPIO20 |
| `BTN_OCP` | `U4` pin 12 | GPIO21 |

### Pin mapping ESP32-C3 terverifikasi

| Pin | Net |
|---|---|
| 11 | `BTN_VOLT` (GPIO20) |
| 12 | `BTN_OCP` (GPIO21) |
| 13 | `USB_DN` |
| 14 | `USB_DP` |
| 15 | `PD_CFG3` |
| 16 | `STRAP_IO2` |
| 17 | `PD_CFG2` |
| 18 | `PD_CFG1` |
| 19 | `GND` |

### Rating kunci yang dipakai sebagai acuan

| Komponen | Parameter | Nilai |
|---|---|---|
| TPS54260 | `EN` absolute max | **5 V** |
| TPS54260 | `EN` threshold | 1.25 V (typ.) |
| TPS54260 | `EN` source current max | 100 µA |
| CH224K | `GND` | Hanya pin 0 / EPAD |
| CH224K | `VDD` | 3.0–3.6 V |
| CH224K | Absolute max disipasi | 400 mW |
| USB-C sink | Rd pada CC | **5.1 kΩ** |

---

## 11. Catatan Penutup

Angka "ERC 0 violation / DRC 0 error" adalah hasil yang bagus dan menunjukkan disiplin desain. Tetapi audit ini menunjukkan batasnya: **tool memeriksa konektivitas dan geometri, bukan rating komponen, kecukupan komponen wajib standar, atau konsistensi dokumen.** Tiga temuan P0 semuanya lolos ERC/DRC.

Rekomendasi proses ke depan:

1. Tambahkan **checklist review manual** yang mencakup rating absolut setiap pin (terutama pin EN, VIN, dan pin yang terhubung langsung ke rail tinggi).
2. Bandingkan footprint dengan datasheet pin-out — khususnya EPAD/thermal pad — sebelum routing.
3. Untuk apa pun yang menyentuh USB-C, salin checklist compliance (Rd/Rp, CC, VBUS, ESD) ke dalam review.
4. Jalankan `kicad-cli sch export bom` sebagai gate: warning annotation = build gagal.
5. Jaga satu sumber kebenaran (Rev-B), arsipkan Rev-A secara eksplisit agar tidak tercampur.

---

*Dokumen ini dibuat dari audit read-only. Tidak ada berkas desain yang diubah. Untuk status terbaru setiap temuan, periksa commit setelah `b546302`.*
