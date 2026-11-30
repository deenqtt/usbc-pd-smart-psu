# Dokumentasi Review — USB-C PD Mini Smart Power Supply (Rev-A)

Folder ini berisi dokumentasi desain lengkap yang dibagi per topik agar mudah di-review sebelum masuk ke **Phase 3 (Pembuatan Schematic KiCad)**.

## Urutan Review yang Disarankan

1. [**01 — Tujuan, Arsitektur Sistem & Safety (FMEA)**](01-tujuan-dan-arsitektur.md)
   - Tujuan proyek, spesifikasi target (`5–20 V / 3 A`, `85 × 54 mm`), diagram blok sistem, prinsip *defense-in-depth*, dan tabel analisis kegagalan (**FMEA**).
2. [**02 — Pemilihan Komponen, Trade-off & Locked BOM**](02-komponen-dan-bom.md)
   - Alasan teknis pemilihan tiap IC/MOSFET beserta alternatif yang ditolak, daftar **Locked BOM** (nomor LCSC & tier JLCPCB Basic/Extended), dan estimasi biaya assembly.
3. [**03 — Kalkulasi Elektrikal, Termal, ADC & PCB Math**](03-perhitungan-matematika.md)
   - Perhitungan matematis langkah-demi-langkah: power budget `3.3 V`, dropper `CH224K`, koordinasi surge `SMBJ24A`, buck `SY8303AIC`, kalibrasi shunt `20 mΩ` + `INA226`, gate clamp `AO4407A`, hardware fast-trip `BAT54`, energi fault `E = ½CV²`, dan lebar trace IPC-2152.
4. [**04 — Logika Hardware, Pin Mapping, Register INA226 & Firmware**](04-logika-dan-firmware.md)
   - Truth table `CH224K`, pemetaan GPIO `ESP32-C3-MINI-1` bebas konflik *strapping*, *state machine* firmware & *interlock*, konfigurasi register `INA226`, dan mockup UI OLED 0.96".

---

## Dokumen Referensi Lainnya
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Ringkasan konsep & contoh penggunaan nyata.
- [design-spec.md](design-spec.md) — Spesifikasi awal Phase 1 & roadmap proyek.
- [phase2-engineering-bom.md](phase2-engineering-bom.md) — Dokumen konsolidasi Phase 2.
