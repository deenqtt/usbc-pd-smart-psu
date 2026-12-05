# USB-C PD Mini Smart Power Supply + Current Monitor (Rev-B.1)

Programmable USB-C Power Delivery power supply mini seukuran kartu nama (**~85 × 54 mm**) berbasis **`CH224K` (PD-Only)** untuk kebutuhan *safe bring-up* dan testing board elektronik.

> **Klarifikasi Fungsi**: Alat ini adalah **programmable USB-C PD supply dengan profil tegangan tetap** (`5 / 9 / 12 / 15 / 20 V`) dan **overcurrent cutoff (`OCP LIMIT`)**, bukan *constant-current (CC) regulator* maupun *buck/boost* tegangan kontinu.

## Fitur Utama (Target Rev-B)
- **Input (PD-Only)**: USB-C Power Delivery (`5 V / 9 V / 12 V / 15 V / 20 V`, hingga **`3.0 A`** kontinu). Daya aktual bergantung pada kontrak charger PD dan rating kabel (misalnya charger 45 W mungkin hanya menyediakan `20 V / 2.25 A`).
- **Proteksi Surge & Buck**: Input TVS **`SMBJ22A`** (`V_RWM = 22 V`, `V_C = 35.5 V`) + buck converter `3.3 V` **`TPS54260DGQ`** (`3.5–60 V`, `2.5 A`).
- **Monitoring Real-Time**: Sensor tegangan, arus, dan daya *high-side* (**`INA226`**, `36 V` bus range, shunt `20 mΩ 2512`) dengan tampilan **OLED I2C 0.96" (`SSD1306`)**.
- **e-Fuse (`OCP LIMIT`) & Back-Feed**: Pasangan **Back-to-Back P-MOSFET (`2× DMP6023LE-13`, `-60 V`, Common-Source)** + *hardware trip* via `INA226` `ALERT` → `BAT54` → `MMBT3904` (`100 mA – 3.0 A` *overcurrent cutoff*, memblokir arus balik saat Output **OFF**).
- **Kontrol**: MCU **`ESP32-C3-WROOM-02-N4`** + 3× tombol (`VOLT`, `OCP`, `ON/OFF`) + terminal output `5.08 mm`.
- **Strategi Biaya**: **JLCPCB Basic-Part-First** (komponen SMD di Top `F.Cu`, konektor/header THT di-*hand-solder*).

## Struktur Folder & Dokumentasi
- `docs/` — Dokumentasi review desain lengkap (**mulai dari [docs/README.md](docs/README.md)**).
- `hardware/` — File project KiCad 9 (`usbc_pd_smart_psu.kicad_pro`, schematic, PCB).
- `firmware/` — Kode firmware MCU (`ESP32-C3`).
- `manufacturing/` — Output Gerber, Drill, BOM, dan CPL siap cetak.

## Lisensi
Hardware dan dokumentasi dirilis di bawah **CERN Open Hardware Licence v2 — Strongly Reciprocal (`CERN-OHL-S-2.0`)**. Lihat [LICENSE](LICENSE).
