# 07 — Audit Ulang Pasca-Perbaikan (Rev-B)

**Audit verifikasi ulang** setelah temuan di [`06-audit-teknis-datasheet-dan-pcb.md`](06-audit-teknis-datasheet-dan-pcb.md) ditindaklanjuti. Dokumen ini **tidak mengulang analisis** — isinya hanya *apakah temuan itu benar-benar tertutup*, dibuktikan dengan pengukuran pada berkas yang sekarang ada.

| Item | Nilai |
|---|---|
| Tanggal audit ulang | 2026-12-03 |
| Baseline | commit `6be3ead` — *fix(hardware): resolve P0/P1 audit findings and align sch/pcb* (working tree bersih) |
| Tool | `kicad-cli 9.0.9` (ERC, DRC, BOM, netlist) + `pcbnew` Python API untuk pengukuran geometri aktual |
| Sifat pekerjaan | **Read-only** — tidak ada berkas desain yang diubah |
| Cakupan | Gerbang otomatis (§1), status tiap P0/P1/P2 (§3–§5), temuan residual (§6), pengukuran PCB (§7), verdict (§8) |

---

## 1. Ringkasan Satu Layar

| Gerbang | Sebelum (docs/06) | Sesudah (sekarang) | Status |
|---|---|---|---|
| ERC (`kicad-cli sch erc --severity-all`) | 0 violation | **0 error / 0 warning** | ✅ |
| DRC (`kicad-cli pcb drc --severity-all`) | 6 warning, 0 error | **0 error / 0 unconnected / 6 warning** | ✅ |
| BOM | `Warning: schematic has annotation errors`, ada `R_SHUNT?` | 64 baris, 64 qty, **tanpa warning anotasi** | ✅ |
| Netlist skematik vs PCB | 40 net PCB vs 47 net skematik, tidak pernah dibandingkan | 47 vs 39 net — **0 net dengan isi berbeda** | ✅ |
| Footprint PCB | 66 (62 komponen + 4 MH) | **68** (64 komponen + 4 MH) | ✅ |

> **Catatan penting soal DRC**: 6 warning yang tersisa **bukan** temuan elektrikal — semuanya kosmetik/library: `MountingHole_3.2mm` tidak ada di library ×4, `ESP32-C3-WROOM-02` beda dari library (footprint board sudah dimodifikasi), dan silkscreen `J3` terpotong tepi board. Lihat §6.

---

## 2. Status Temuan P0

| ID | Temuan awal | Bukti pada board sekarang | Status |
|---|---|---|---|
| **P0-A** | CH224K tidak punya pad GND fisik (EPAD) | `U1 = Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm`, **pad 11 = `GND`**, DRC *0 unconnected* → pad benar-benar tersolder ke pour | ✅ **Tertutup** |
| **P0-B** | Tidak ada Rd 5.1 kΩ di CC1/CC2 | `USB_CC1 = J1.A5 + R25.1 + U1.7` · `USB_CC2 = J1.B5 + R26.1 + U1.6`, `R25 = R26 = 5.1 kΩ` (0603), ditempatkan di (7.8, 14.8) / (7.8, 17.2) — **dekat J1**, sesuai praktik USB-C | ✅ **Tertutup** |
| **P0-C** | Ampasitas `COMMON_S` 0.2–0.35 mm @ 3 A | Jalur 3 A sekarang **2.0 mm (20 mm) + 1.6 mm (2 mm) + 1.4 mm (7 mm)**. Sisa 0.2 mm (12 mm) **hanya tap zener `D3.1`** (arus ≈ 1 mA). Terbukti: pad `Q1.3` hanya tersentuh trace **1.4 mm**, `Q2.3` hanya **1.6 mm**, sedangkan `R10.1` 0.8 mm dan `D3.1` 0.2 mm | ✅ **Tertutup** |

**Kapasitas baru** (`COMMON_S`, IPC-2221 eksternal 1 oz): bagian tersempit jalur utama 1.4 mm = **3.05 A** @ΔT 10 °C; bagian 2.0 mm = **4.0 A**. Pada arus desain 3 A → ΔT **+9.6 °C** (1.4 mm) dan **+5.1 °C** (2.0 mm), dari sebelumnya 0.2–0.35 mm → **+95…+240 °C**.

---

## 3. Status Temuan P1

| ID | Temuan | Verifikasi sekarang | Status |
|---|---|---|---|
| P1-A | `INA226 Vbus` membaca sisi input | `VOUT = Q2.2 + C13.1 + C14.1 + D2.1 + J3.1 + **U3.8**` · `VBUS_SHUNT = Q1.2 + R24.2 + U3.9` — pin `Vbus` sudah pindah ke sisi output | ✅ **Tertutup** |
| P1-B | Turn-off lambat / inrush (saran `MODE 101`) | Nilai `R10 = 22 kΩ` / `R11 = 2.2 kΩ` tetap benar (sesuai ERRATUM docs/06). Percepatan `MODE 101` = **perubahan firmware** — belum bisa diverifikasi karena `firmware/` kosong | ⚠️ **Terbuka (firmware)** |
| P1-C | Tidak ada GND plane `B.Cu`, hanya 4 via GND | Zone `B.Cu` net `GND` ada & **filled**; via GND naik **4 → 21**; total via **55 → 80** | ✅ **Tertutup** |
| P1-D | Hot loop buck ≈ 20 mm | `C4.VIN → U2.VIN = 5.4 mm`, `C4.GND → U2.GND = 7.7 mm` → loop ≈ **13 mm** (sebelumnya 20 mm). C2/C3 (bulk 10 µF) masih 10–15 mm | ⚠️ **Sebagian** |
| P1-E | `R_SHUNT?` belum dianotasi | `R24 = 20mR 1% 1W`, BOM bersih tanpa warning anotasi | ✅ **Tertutup** |
| P1-F | Margin dominasi `ALERT` hilang di T<sub>j</sub> ≥ 85 °C | `R13 = R14 = 10 kΩ` → V<sub>Base</sub> = 0.375 V, I<sub>B</sub> = 113 µA, forced β = 40 | ✅ **Tertutup** |
| P1-G | Tidak ada test point & fiducial | Enumerasi 68 footprint: **tidak ada `TP*` maupun `FID*`** | ❌ **Terbuka** |
| P1-H | `D1` jauh dari J1; `J3` keluar tepi board | `D1 ↔ J1` = **12.75 mm** (sebelumnya 10 mm, makin jauh). Warning `silk_edge_clearance` `J3` **masih muncul** di DRC | ❌ **Terbuka** |
| P1-I | `firmware/` dan `manufacturing/` kosong | Kedua folder masih **kosong** | ❌ **Terbuka** |
| P1-J | `J2` male header vs modul OLED male | `J2 = PinSocket_1x04_P2.54mm_Vertical` (female) | ✅ **Tertutup** |
| P1-K | Modul OLED menutupi `SW1` | `J2 (16.5, 49.5)` ↔ `SW1 (39.0, 50.0)` = **22.5 mm** → modul 27.5 mm masih menyisakan ruang | ✅ **Tertutup** |

**Skor P1 dari 11 temuan: 6 tertutup, 1 sebagian, 4 terbuka.**

Tertutup: A, C, E, F, J, K · Sebagian: D · Terbuka: B (firmware), G (test point), H (geometri D1/J3), I (dokumen manufaktur).

---

## 4. Status Temuan P2

| ID | Temuan | Status sekarang |
|---|---|---|
| P2-A | Drift dokumen (`docs/02` sebut SCT2632STER, 61 komponen, dll.) | ❌ Belum diperbaiki |
| P2-B | Tidak ada ESD protection di VBUS/CC/D±/VOUT | ❌ Belum ada |
| P2-C | Tidak ada fuse/PTC di input | ❌ Belum ada (tidak ada ref `F*`) |
| P2-D | `C_OUT` lokal tipis | ❌ Sama |
| P2-E | Keepout antena kurang 1.5 mm | ⚠️ Keepout masih `x 76.5–85`, `y 20–44` (sudah mulai di tepi modul 76.5 — membaik dari deskripsi awal) |
| P2-F | 5 warning library DRC | ⚠️ Masih 6 warning (4 MountingHole + ESP32 mismatch + silk J3) |
| P2-G | Title block `Rev-B (Pra-PCB)` | ⚠️ Sekarang `title = usbc_pd_smart_psu`, **`rev` kosong** — lebih buruk dari sebelumnya, tidak ada revisi tercatat |
| P2-H | Tidak ada `LICENSE` | ❌ Belum ada |
| P2-I | Tidak ada prosedur bring-up | ❌ Belum ada |
| P2-J | Tidak ada UVLO buck | ❌ Belum ada |
| P2-K | Klaim "CFG2/CFG3 internal pull-down" | ❌ Belum dikoreksi di dokumen |
| P2-L | `J4` terpasang padahal disebut DNP | ⚠️ `J4` masih ada, **tidak** ditandai DNP (0 footprint berflag DNP di board) |

---

## 5. Temuan Residual — Belum Ada di docs/06

| # | Temuan | Bukti terukur | Dampak |
|---|---|---|---|
| **R-1** | **Leher 0.2 mm di pad VBUS `J1`.** Keempat pad VBUS (`A4`, `A9`, `B4`, `B9`, ukuran 0.6 × 1.45 mm) **hanya tersentuh trace 0.2 mm**; backbone 1.0 mm berhenti di `x = 10.10`, pad di `x = 8.54` | 0.2 mm @3 A ≈ 0.74 A (ΔT 10 °C) → ΔT ≈ **+95 °C** di titik tersempit | Ini titik terlemah jalur input — lebih sempit daripada `COMMON_S` yang dulu dikritik |
| **R-2** | `VBUS_PD` masih **60 mm @ 0.2 mm** dari total 111 mm | `docs/06 §4.4` sudah mencatatnya, tapi jumlahnya tidak turun | Sebagian besar memang Kelvin sense / dropper (boleh tipis), **tetapi R-1 termasuk di dalamnya** |
| **R-3** | `VOUT` punya **38 mm @ 0.2 mm** dari 85 mm | Termasuk tap `U3.8` (sense INA226), FB divider, dan decoupling — semuanya sinyal | Boleh, perlu konfirmasi manual bahwa tidak ada segmen arus utama |
| **R-4** | `U1` (CH224K) pin 8 `VBUS` **NC** | Netlist: `unconnected-(U1-VBUS-Pad8)` | **Bukan bug** — datasheet CH224K §5.5 menyatakan pin VBUS *boleh NC* (sudah diverifikasi di docs/06 §2.1) |
| **R-5** | 8 net skematik 1-node tidak muncul di PCB | `unconnected-(J1-D+…)`, `unconnected-(U1-VBUS…)`, `unconnected-(U2-PWRGD…)` | Normal untuk pin yang sengaja tidak dipakai; tidak menimbulkan unconnected pad |
| **R-6** | Board naik 129 mm panjang track & 25 via | 519 → **559 segmen**, 1810 → **1939 mm**, 55 → **80 via** | Wajar: hasil perbaikan EPAD + plane + `COMMON_S`; belum ada tanda routing berputar |

---

## 6. Pengukuran PCB Terkini

| Metrik | Nilai |
|---|---|
| Dimensi / layer | **85.2 × 54.1 mm**, 2 layer copper |
| Footprint | 68 (64 komponen + 4 × `MountingHole_3.2mm`) |
| Track | 559 segmen, 1939 mm |
| Via | 80 total — `GND` **21**, `COMMON_S` 6, `VBUS_PD` 4, `USB_CC1` 3, sisanya 1–2 |
| Zone | `F.Cu` GND (filled) · **`B.Cu` GND (filled)** · rule area keepout antena `x 76.5–85`, `y 20–44` |

**Lebar jalur daya (panjang per lebar):**

| Net | Distribusi lebar | Kapasitas @ΔT 10 °C | Catatan |
|---|---|---|---|
| `COMMON_S` | 2.00 mm : 20 mm · 1.60 : 2 · 1.40 : 7 · 0.80 : 1 · 0.20 : 12 | **3.05 A** (batas 1.4 mm) | 0.20 mm hanya tap `D3` (≈1 mA) ✅ |
| `VBUS_PD` | 1.00 : 35 · 0.80 : 6 · 0.50 : 4 · 0.35 : 6 · 0.20 : 60 | 2.39 A (batas 1.0 mm) | Lihat **R-1**, leher `J1` masih 0.2 mm ⚠️ |
| `VBUS_SHUNT` | 1.20 : 8 · 0.20 : 15 | 2.73 A | 0.20 mm = Kelvin sense, benar ✅ |
| `VOUT` | 1.20 : 41 · 0.80 : 6 · 0.20 : 38 | 2.73 A (batas 1.2 mm) | 0.20 mm = sense/FB, benar ✅ |

---

## 7. Verdict

| Tahap | Status | Alasan |
|---|---|---|
| Konsep & arsitektur | ✅ **Layak** | Tidak berubah |
| Verifikasi datasheet | ✅ **Lulus** | Tidak berubah (2 angka dokumen sudah dikoreksi di docs/06) |
| Logika skematik | ✅ **Lulus** | `Vbus` sudah di `VOUT`, CC Rd sudah ada, gate network tetap benar |
| Safety (elektrikal) | ✅ **Sebagian besar tertutup** | Ampacity `COMMON_S` beres; sisa: inrush/soft-start (P1-B, firmware) & UVLO (P2-J) |
| ERC / DRC | ✅ **0 error, 0 unconnected** | 6 warning kosmetik/library |
| PCB | ⚠️ **Hampir layak fab** | Tertinggal: leher 0.2 mm di pad VBUS `J1` (R-1), `J3` terpotong tepi, `D1` jauh dari port, belum ada test point |
| Manufaktur | ❌ **Belum siap** | `manufacturing/` kosong: tidak ada CPL/drill/Gerber terverifikasi, tidak ada fiducial |
| Firmware | ❌ **Kosong** | `firmware/` kosong → `MODE 101`, `CAL 2048`, urutan clear-latch, UVLO semuanya belum ada wujudnya |
| Mekanikal / case 3D | ⚠️ **Bisa dirancang sekarang** | `J2` ↔ `SW1` 22.5 mm, `J2` sudah female → penghalang utama sudah hilang |

**Kesimpulan:** semua **P0 sudah tertutup dan terverifikasi**. Dari 11 P1: **6 tertutup**, 1 sebagian, **4 terbuka**. Sisa pekerjaan **bukan lagi elektrikal inti**, melainkan (a) satu perbaikan geometri kecil di `J1`, (b) firmware, dan (c) paket manufaktur.

---

## 8. Urutan Langkah Berikutnya

| Prioritas | Pekerjaan | Alasan |
|---|---|---|
| 1 | Lebarkan leher VBUS `J1` (0.2 → ≥1.0 mm, atau perlebar pad/tambahkan copper pour `VBUS_PD` di sekitar `J1`) — **R-1** | Satu-satunya titik yang masih di bawah ampasitas desain |
| 2 | Geser `J3` ≥ 1 mm dari tepi + dekatkan `D1` ke `J1` (**P1-H**) | Menghilangkan warning silk & memulihkan efektivitas TVS |
| 3 | Tambah 3–5 test point + 3 fiducial (**P1-G**) | Wajib untuk bring-up dan pick-and-place |
| 4 | Isi `firmware/`: `MODE 101` (hemat 140 µs), `CAL 2048`, `I_LSB 0.125 mA`, clear-latch `LOAD_EN=LOW` dulu (**P1-B**) | Menutup satu-satunya P1 elektrikal yang belum berwujud |
| 5 | Isi `manufacturing/`: CPL, drill, Gerber + **prosedur bring-up & kriteria lulus** (**P1-I**) | Tanpa ini board tidak bisa dipesan/diuji |
| 6 | Set `rev` pada title block + `LICENSE` (**P2-G**, **P2-H**) | Jejak revisi hilang sejak title block dikosongkan |

---

## 9. Perintah Verifikasi yang Dijalankan

```bash
kicad-cli sch erc hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/erc.rpt --severity-all
kicad-cli pcb drc hardware/usbc_pd_smart_psu.kicad_pcb -o /tmp/drc.rpt --severity-all
kicad-cli sch export bom     hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/bom.csv
kicad-cli sch export netlist hardware/usbc_pd_smart_psu.kicad_sch -o /tmp/net.net
# + skrip Python pcbnew untuk: lebar trace per net, via per net, zona, jarak pad, diff netlist↔PCB
```

**Hasil mentah**: ERC `0 violations` · DRC `0 error / 0 unconnected / 6 warning` · BOM `64 baris / 64 qty` · Netlist diff `0 net berbeda`.
