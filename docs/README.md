# Dokumentasi Review — USB-C PD Mini Smart Power Supply (Rev-B Pra-PCB)

Folder ini berisi dokumentasi desain lengkap **Rev-B** (hasil revisi dari review engineering sebelum masuk **Phase 3 — Schematic KiCad**).

## Urutan Review yang Disarankan

1. [**01 — Tujuan, Arsitektur Sistem & Safety (Rev-B)**](01-tujuan-dan-arsitektur.md)
   - Klarifikasi produk (*Programmable USB-C PD Supply + OCP Cutoff*, mode **PD-Only**), diagram blok Rev-B (`SMBJ22A` + `SCT2632` + `Back-to-Back DMP6023LE`), dan tabel **FMEA** dengan status verifikasi jujur.
2. [**02 — Pemilihan Komponen, Trade-off & Draft BOM (Rev-B)**](02-komponen-dan-bom.md)
   - Alasan pemilihan komponen Rev-B (`CH224K` PD-Only `DP=DM` Pin 8 NC, `SMBJ22A`, `SCT2632STER` + `R_FREQ = 200 kΩ`, `2× DMP6023LE-13`), dan **Draft BOM** (6 part unik Extended).
3. [**03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math (Rev-B)**](03-perhitungan-matematika.md)
   - Matriks koordinasi surge (termasuk margin `+0.5 V` `INA226`), `SCT2632STER`, dropper `CH224K`, kalibrasi `20 mΩ` + `INA226`, gate charge `Q_g` & termal `DMP6023LE-13`, dan estimasi awal fast-trip.
4. [**04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware (Rev-B)**](04-logika-dan-firmware.md)
   - *Truth table* `CH224K`, pemetaan GPIO (`BTN_VOLT/OCP` di `GPIO20/21`, Native USB `GPIO18/19`), urutan *clear-latch* aman (`LOAD_EN = LOW` dulu), tabel lengkap `Alert Limit` `INA226`, dan penanganan fault.
5. [**review-terbaru-usb-c-pd-mini-smart-power-supply.md**](review-terbaru-usb-c-pd-mini-smart-power-supply.md) & [**review-usb-c-pd-mini-smart-power-supply.md**](review-usb-c-pd-mini-smart-power-supply.md)
   - Catatan review engineering & daftar temuan P0/P1/P2 yang telah ditindaklanjuti.
6. [**05 — Audit Komprehensif Rev-B (Konsolidasi Temuan)**](05-audit-komprehensif-rev-b.md)
   - 3 P0, 6 P1, 10 P2, hasil ERC/DRC/BOM/netlist, matriks prioritas, dan urutan perbaikan.
7. [**06 — Audit Teknis: Datasheet, Math, Logic, Safety & PCB**](06-audit-teknis-datasheet-dan-pcb.md)
   - **Status temuan terkini**: verifikasi rating ke datasheet resmi (CH224, TPS54260, INA226, DMP6023LE, ESP32-C3-WROOM-02, SMBJ22A), koreksi 3 kesalahan matematika dokumen, 5 temuan logika baru (Vbus salah titik ukur, latency trip & gate drive, margin ALERT vs suhu, CFG2/3, UVLO), pengukuran PCB aktual (ampasitas `COMMON_S` 0.2 mm @3 A, tanpa GND plane `B.Cu`), serta **analisis mekanikal & orientasi OLED/case 3D** (peta keterisian board + 3 opsi mount + koreksi footprint `J2`).

---

## Dokumen Referensi Lainnya
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Ringkasan konsep & contoh penggunaan nyata.
- [design-spec.md](design-spec.md) — Spesifikasi awal Phase 1 & roadmap proyek.
- [phase2-engineering-bom.md](phase2-engineering-bom.md) — Dokumen konsolidasi Phase 2.
