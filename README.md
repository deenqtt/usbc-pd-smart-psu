# USB-C PD Mini Smart Power Supply + Current Monitor (Rev-A)

Bench power supply mini seukuran kartu nama (**~85 × 54 mm**) berbasis **USB-C Power Delivery (`CH224K`)** untuk kebutuhan *safe bring-up* dan testing board elektronik.

## Fitur Utama (Target Rev-A)
- **Input**: USB-C Power Delivery (mendukung request tegangan **5 V / 9 V / 12 V / 15 V / 20 V**, hingga **3 A**).
- **Monitoring Real-Time**: Sensor tegangan, arus, dan daya *high-side* (`INA219` / `INA226`) dengan tampilan **OLED I2C 0.96"**.
- **Proteksi & e-Fuse**: Load switch P-MOSFET + kontrol *overcurrent cut-off* (auto-matikan output jika arus melebihi batas yang disetel, misalnya `100 mA – 3.0 A` untuk *safe bring-up*).
- **Kontrol**: MCU (`RP2040` atau `ESP32-C3`) + tombol navigasi / *rotary encoder* + output terminal block / banana jack mini.
- **Strategi Biaya**: **JLCPCB Basic-Part-First** sejak Phase 2 agar biaya assembly/komponen tetap super hemat.

## Struktur Folder
- `hardware/` — File project KiCad 9 (`usbc_pd_smart_psu.kicad_pro`, schematic, PCB).
- `docs/` — Spesifikasi desain, pemilihan komponen & LCSC Basic Parts, laporan ERC/DRC.
- `firmware/` — Kode firmware MCU (tampilan OLED, kontrol `CH224K`, pembacaan `INA219/226`, proteksi e-fuse).
- `manufacturing/` — Output Gerber, Drill, BOM, dan CPL siap cetak.
