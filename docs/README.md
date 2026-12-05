# Dokumentasi Review — USB-C PD Mini Smart Power Supply (Rev-B Pra-PCB)

Folder ini berisi dokumentasi desain lengkap **Rev-B** (hasil revisi dari review engineering sebelum masuk **Phase 3 — Schematic KiCad**).

## Urutan Review yang Disarankan

1. [**01 — Tujuan, Arsitektur Sistem & Safety (Rev-B)**](01-tujuan-dan-arsitektur.md)
   - Klarifikasi produk (*Programmable USB-C PD Supply + OCP Cutoff*, mode **PD-Only**), diagram blok Rev-B (`SMBJ22A` + `TPS54260DGQ` + `Back-to-Back DMP6023LE`), dan tabel **FMEA** dengan status verifikasi jujur.
2. [**02 — Pemilihan Komponen, Trade-off & Draft BOM (Rev-B)**](02-komponen-dan-bom.md)
   - Alasan pemilihan komponen Rev-B (`CH224K` PD-Only `DP=DM` Pin 8 NC, `SMBJ22A`, `TPS54260DGQ` + `R_T = 240 kΩ`, `2× DMP6023LE-13`), dan **Draft BOM** (6 part unik Extended).
3. [**03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math (Rev-B)**](03-perhitungan-matematika.md)
   - Matriks koordinasi surge (termasuk margin `+0.5 V` `INA226`), `TPS54260DGQ`, dropper `CH224K`, kalibrasi `20 mΩ` + `INA226`, gate charge `Q_g` & termal `DMP6023LE-13`, dan estimasi awal fast-trip.
4. [**04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware (Rev-B)**](04-logika-dan-firmware.md)
   - *Truth table* `CH224K`, pemetaan GPIO (`BTN_VOLT/OCP` di `GPIO20/21`, Native USB `GPIO18/19`), urutan *clear-latch* aman (`LOAD_EN = LOW` dulu), tabel lengkap `Alert Limit` `INA226`, dan penanganan fault.
5. [**review-terbaru-usb-c-pd-mini-smart-power-supply.md**](review-terbaru-usb-c-pd-mini-smart-power-supply.md) & [**review-usb-c-pd-mini-smart-power-supply.md**](review-usb-c-pd-mini-smart-power-supply.md)
   - Catatan review engineering & daftar temuan P0/P1/P2 yang telah ditindaklanjuti.
6. [**05 — Audit Komprehensif Rev-B (Konsolidasi Temuan)**](05-audit-komprehensif-rev-b.md)
   - 3 P0, 6 P1, 10 P2, hasil ERC/DRC/BOM/netlist, matriks prioritas, dan urutan perbaikan.
7. [**06 — Audit Teknis: Datasheet, Math, Logic, Safety & PCB**](06-audit-teknis-datasheet-dan-pcb.md)
   - **Baseline temuan** (dipakai sebagai acuan audit ulang no. 8): verifikasi rating ke datasheet resmi (CH224, TPS54260, INA226, DMP6023LE, ESP32-C3-WROOM-02, SMBJ22A), koreksi 3 kesalahan matematika dokumen, 5 temuan logika baru (Vbus salah titik ukur, latency trip & gate drive, margin ALERT vs suhu, CFG2/3, UVLO), pengukuran PCB aktual (ampasitas `COMMON_S` 0.2 mm @3 A, tanpa GND plane `B.Cu`), serta **analisis mekanikal & orientasi OLED/case 3D** (peta keterisian board + 3 opsi mount + koreksi footprint `J2`).
8. [**07 — Audit Ulang Pasca-Perbaikan**](07-audit-ulang-pasca-perbaikan.md)
   - **Status pada commit `6be3ead`**: ERC 0 violation, DRC 0 error / 0 unconnected, netlist↔PCB 0 net berbeda, status tiap temuan P0/P1/P2, temuan residual baru (leher 0.2 mm di pad VBUS `J1`), pengukuran lebar jalur daya terkini, dan urutan langkah berikutnya.
9. [**08 — Perubahan Rev-B.1**](08-perubahan-rev-b1.md)
   - **Status terkini**: leher VBUS `J1` 0.2 → 0.6/0.8 mm, TVS `D1` didekatkan ke `J1` (+2 via GND), `J3` digeser dari tepi, `TP1–TP5` + `FID1–FID3`, MountingHole library, title block `Rev-B.1`, `LICENSE` CERN-OHL-S-2.0. ERC 0 · DRC 0 error · parity 0.
10. [**09 — Audit Safety, Layout & Skematik Rev-B.1**](09-audit-safety-layout-skematik-rev-b1.md)
   - 2 temuan 🔴 layout (via tunggal di jalur 3 A `VBUS_PD`, keepout antena `U4` kurang ±3.5 mm), 1 🔴 safety (`J4.1` = 3V3), `R10` skematik 10 k ≠ dokumen 22 k. **4 temuan 🔴 sudah diperbaiki** (§5).
11. [**Mekanikal — Case & OLED**](../mechanical/README.md)
   - Case OpenSCAD 90.6 × 59.6 × 26.6 mm (base, tutup, 3 plunger tombol), OLED 0.96" di tutup, mockup 5 layar UI 128×64.

---

## Dokumen Referensi Lainnya
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Ringkasan konsep & contoh penggunaan nyata.
- [design-spec.md](design-spec.md) — Spesifikasi awal Phase 1 & roadmap proyek.
- [phase2-engineering-bom.md](phase2-engineering-bom.md) — Dokumen konsolidasi Phase 2.
