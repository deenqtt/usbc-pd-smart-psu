# Dokumentasi Review — USB-C PD Mini Smart Power Supply (Rev-B Pra-PCB)

Folder ini berisi dokumentasi desain lengkap **Rev-B** (hasil revisi dari review engineering sebelum masuk **Phase 3 — Schematic KiCad**).

## Urutan Review yang Disarankan

1. [**01 — Tujuan, Arsitektur Sistem & Safety (Rev-B)**](01-tujuan-dan-arsitektur.md)
   - Klarifikasi produk (*Programmable USB-C PD Supply + OCP Cutoff*), diagram blok Rev-B (`SMBJ22A` + `SCT2632` + `Back-to-Back DMP6023LE`), prinsip *defense-in-depth*, dan tabel **FMEA**.
2. [**02 — Pemilihan Komponen, Trade-off & BOM (Rev-B)**](02-komponen-dan-bom.md)
   - Alasan pemilihan komponen Rev-B (`SMBJ22A`, `SCT2632STER`, `2× DMP6023LE-13`, `INA226`, `ESP32-C3-MINI-1`), konsistensi designator (`Q1/Q2` MOSFET, `Q3` `MMBT3904`), dan tabel BOM.
3. [**03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math (Rev-B)**](03-perhitungan-matematika.md)
   - Matriks koordinasi surge, perhitungan `SCT2632STER`, dropper `CH224K`, kalibrasi `20 mΩ` + `INA226`, derating panas `2× DMP6023LE-13`, dan waktu hardware fast-trip realistis (`~0.35–0.50 ms`).
4. [**04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware (Rev-B)**](04-logika-dan-firmware.md)
   - *Truth table* `CH224K`, pemetaan GPIO bebas konflik *strapping* (`BTN_VOLT/OCP` di `GPIO20/21`), *state machine* + fail-safe I2C, register `INA226` (`0x4007`), dan UI OLED label `OCP`.
5. [**review-usb-c-pd-mini-smart-power-supply.md**](review-usb-c-pd-mini-smart-power-supply.md)
   - Catatan review engineering awal beserta keputusan desain (`1A + 2A + 3A`).

---

## Dokumen Referensi Lainnya
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Ringkasan konsep & contoh penggunaan nyata.
- [design-spec.md](design-spec.md) — Spesifikasi awal Phase 1 & roadmap proyek.
- [phase2-engineering-bom.md](phase2-engineering-bom.md) — Dokumen konsolidasi Phase 2.
