# Phase 1 — Design Specification: USB-C PD Mini Smart Power Supply (Rev-A)

## 1. Tujuan Project
Membangun **Smart Bench Power Supply Mini** bertenaga charger USB-C PD standar (charger HP/laptop 45–65 W) dengan fitur:
1. Pilihan tegangan output: **5 V, 9 V, 12 V, 15 V, 20 V**.
2. Pengukuran real-time **Tegangan (V), Arus (mA/A), dan Daya (W)** pada layar **OLED 0.96" I2C**.
3. **Electronic Fuse (e-Fuse / Current Limit Cut-Off)** yang dapat diatur oleh user (mis. limit `150 mA` saat *safe bring-up* PCB baru) dan tombol **Output ON/OFF**.
4. **Biaya Murah & PCBA-Friendly**: memaksimalkan **JLCPCB Basic Parts** untuk menekan *Extended Feeder Fee*.

---

## 2. Diagram Blok Sistem

```text
[USB-C PD Input] (5–20V, max 3A)
       │
       ├──► [CH224K PD Sink IC] ◄─── CFG1/CFG2/CFG3 (dikontrol MCU)
       │
       ├──► [TVS 24V + Buck 3.3V] ──► 3V3_LOGIC ──► [MCU + OLED + INA]
       │
       └──► [High-Side Shunt (R_shunt)] ──► [INA219 / INA226 (I2C)]
                     │
                     ▼
             [P-MOSFET Load Switch] ◄── Gate Control (MCU + Hardware Fast Trip)
                     │
                     ▼
             [Output Terminal 5.08mm / Header] + [Flyback / ESD Diode]
```

---

## 3. Arsitektur Daya (Power Tree)
1. **Rail Input (`VBUS_PD`)**: `5 V – 20 V` langsung dari port USB-C (maks 3 A untuk konektor USB-C standar tanpa e-marker atau hingga 5 A bila mendukung; target Rev-A dibatasi **3 A kontinu**).
2. **Proteksi Input**: Shunt TVS unidirectional **24 V** (mis. `SMBJ24A`) agar aman saat transisi 20 V dan melindungi buck logic.
3. **Rail Logika (`3V3_LOGIC`)**: Buck converter input lebar (min **28–36 V** rating, mis. `LM2596` / `MP1584` / `XL1509` / `LMR51430` atau **Basic Part** JLCPCB yang tersedia) menurunkan `5–20 V` → **`3.3 V`** (~300–500 mA) untuk MCU, OLED, `CH224K`, dan `INA219/226`.
   - *Catatan*: Jangan pakai LDO langsung dari 20 V → 3.3 V karena panasnya terlalu besar (`(20 - 3.3) * 0.1A = 1.67 W`!).

---

## 4. Kandidat Komponen Utama (Akan Dikunci & Dicek Stoknya di Phase 2)

| Blok | Kandidat Komponen | Alasan Pemilihan |
| :--- | :--- | :--- |
| **USB-C PD Sink** | **WCH `CH224K`** (ESSOP-10) | Murah (~$0.20), butuh sedikit komponen luar, mendukung request 5/9/12/15/20 V via pin `CFG1/2/3` dari MCU. |
| **Current/Power Monitor** | **TI `INA219`** atau **`INA226`** (I2C) | High-side sensing hingga 26 V (`INA219`) atau 36 V (`INA226`); mudah dibaca lewat I2C + punya pin `ALERT` (`INA226`) untuk fast overcurrent trip! |
| **Load Switch (e-Fuse)** | **P-Channel MOSFET 30–40 V** (SO-8 / SOT-23-3 / TO-252) + NPN driver (`MMBT3904` Basic) | Memutus output secara penuh (`VBUS_PD` → `VOUT`) lewat kontrol `3.3 V` dari MCU. |
| **MCU** | **`ESP32-C3-WROOM-02`** atau **`RP2040`** | `ESP32-C3` sangat simpel (sedikit komponen eksternal, punya USB native); `RP2040` bagus untuk latihan desain *bare-chip* MCU. |
| **Display** | **Modul OLED 0.96" I2C (SSD1306)** 4-pin header | Murah (~Rp 25 rb lokal), tinggal colok ke header 2.54 mm. |
| **Kontrol User** | **3× Tactile Button** (`VOLT`, `LIMIT`, `ON/OFF`) atau **1× Rotary Encoder** | Sederhana, tangguh, dan hemat ruang. |

---

## 5. Target Mekanikal & Layout PCB
- **Ukuran Board**: **`85.0 × 54.0 mm`** (seukuran kartu nama / kartu ATM), **2-Layer FR-4 1.6 mm**.
- **Aturan Desain**:
  - Jalur daya `VBUS_PD` & `VOUT` (3 A): lebar trace **≥ 1.5–2.0 mm** (1 oz copper).
  - Sense line (`IN+`, `IN-`) dari shunt resistor ke `INA219/226`: wajib **Kelvin connection** (jalur diferensial langsung dari pad shunt).
  - Semua komponen SMD di **Top Side (`F.Cu`)** agar mudah di-reflow atau di-order via JLCPCB Economic PCBA.
  - Wajib menyertakan **2–3 Fiducial Marks** dan teks revisi board sejak awal.

---

## 6. Roadmap Pengerjaan
- [x] **Phase 1**: Inisialisasi repo, folder, project KiCad, dan spesifikasi desain (`docs/design-spec.md`).
- [x] **Phase 2**: Pemilihan komponen final, kalkulasi elektrikal/termal, logika proteksi, & revisi **Rev-B Pra-PCB** ([docs/README.md](README.md)).
- [x] **Phase 3**: Pembuatan Schematic lengkap & verifikasi ERC 0 error (`hardware/usbc_pd_smart_psu.kicad_sch`).
- [x] **Phase 4**: Layout PCB (`85 × 54 mm`), routing daya 3 A & Kelvin sense, verifikasi DRC 0 error (`hardware/usbc_pd_smart_psu.kicad_pcb`).
- [ ] **Phase 5**: Ekspor Gerber, BOM, CPL, dan review harga sebelum cetak.
