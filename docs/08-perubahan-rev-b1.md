# 08 — Perubahan Rev-B.1 (Tindak Lanjut Audit docs/07)

Dokumen ini mencatat perubahan yang menutup prioritas **1–4** dari [`07-audit-ulang-pasca-perbaikan.md` §8](07-audit-ulang-pasca-perbaikan.md). Prioritas 5 (paket manufaktur) dan 6 (firmware) **belum** dikerjakan.

| Item | Nilai |
|---|---|
| Tanggal | 2026-12-04 |
| Baseline | commit `6be3ead` + perubahan di bawah |
| Tool | KiCad MCP Server (`pcbnew` SWIG) + `kicad-cli 9.0.9` untuk ERC/DRC/netlist |
| Revisi title block | `Rev-B.1` (skematik **dan** PCB; sebelumnya PCB kosong) |

---

## 1. Ringkasan Gerbang Verifikasi

| Gerbang | docs/07 | Rev-B.1 |
|---|---|---|
| ERC (`--severity-all`) | 0 | **0 error / 0 warning** |
| DRC (`--severity-all`) | 0 error, 6 warning | **0 error / 0 unconnected / 1 warning** |
| DRC `--schematic-parity` | tidak dijalankan (baseline: 16 footprint error) | **0 footprint error** |
| Footprint PCB | 68 | **76** (64 komponen + 5 TP + 3 FID + 4 MH) |

Satu warning tersisa: `ESP32-C3-WROOM-02 does not match copy in library 'RF_Module'`. Ini disengaja karena footprint board sudah dimodifikasi (lihat docs/06).

---

## 2. Perubahan PCB

### 2.1 Leher VBUS `J1` (R-1) — **Tertutup**

| Segmen `VBUS_PD` | Sebelum | Sesudah |
|---|---|---|
| Pad `A4/B9` → x = 9.57 | 0.2 mm | **0.6 mm** |
| x = 9.57 → 10.10 (masuk backbone) | 0.5 mm | **0.8 mm** |
| Pad `A9/B4` → x = 10.0 | 0.2 mm | **0.6 mm** |
| Penghubung vertikal pasangan atas ↔ bawah | 0.2 mm @ x = 9.57 | **0.8 mm** @ x = 10.0 |

- Kini **kedua** kelompok pad VBUS (atas dan bawah) menyumbang arus secara paralel ke backbone 1.0 mm. Sebelumnya kelompok bawah hanya tersambung lewat 0.2 mm.
- **Batas fisik**: lebar maksimum di pad dibatasi oleh pad tetangga dengan clearance minimum 0.15 mm. Untuk pasangan atas, tetangganya pad `A1` GND (tepi y = 24.05) dan pad `B8` (y = 25.10). Untuk pasangan bawah, tetangganya pad `B5` CC2 dan pad `A12/B1` GND. Karena itu leher dibuat **0.6 mm**, bukan ≥ 1.0 mm.
- **Estimasi**: arus 3 A terbagi ke dua leher 0.6 mm (≈ 1.5 A per leher). Pada IPC-2221 eksternal 1 oz, kenaikan suhunya **< 10 °C**. Leher juga sangat pendek (≈ 1 mm) dan menempel ke pad serta pour, sehingga hasil nyatanya lebih baik lagi. Sebelumnya ΔT ≈ +95 °C.

### 2.2 TVS `D1` didekatkan ke `J1` (P1-H, bagian D1) — **Membaik**

| Metrik | Sebelum | Sesudah |
|---|---|---|
| Posisi `D1` | (14.0, 18.5) | **(12.3, 19.2)** |
| Jarak pad `D1.1` ↔ pad `J1.A4` | ≈ 6.7 mm | **4.9 mm** |
| Panjang jalur VBUS `J1` → `D1` | ≈ 7.0 mm | **≈ 5.5 mm** |
| Return GND `D1.2` | 1 trace 0.2 mm (ke shield `J1`) | **2 trace 0.5 mm + 2 via GND** ke plane `B.Cu` |

- Posisinya tidak bisa lebih dekat lagi karena courtyard `D1` (SMB) akan bertabrakan dengan `J1` di x ≈ 9.8 mm.
- Trace GND diagonal lama (0.2 mm) dari shield `J1` ke `D1` dihapus karena akan memotong pad VBUS `D1` yang baru. Shield `J1` tetap terhubung ke GND lewat pour `F.Cu`, trace `B.Cu`, dan stake shield yang lain.

### 2.3 `J3` dan tepi board (P1-H, bagian J3) — **Tertutup**

- Footprint `J3` sebenarnya **tidak** keluar dari tepi board (courtyard mulai di y = 0.055). Yang terpotong adalah silkscreen footprint dan teks referensi.
- `J3` digeser **+0.5 mm** ke dalam (y 5.2 → 5.7). Pad THT tetap menutupi ujung trace `VOUT` (`F.Cu` dan `B.Cu`) di y = 5.2, sehingga konektivitasnya tetap utuh (DRC 0 unconnected).
- Teks referensi `J3` dipindah ke (59.7, 5.7), diputar 90°.
- Warning `silk_edge_clearance` untuk `J3` **hilang**.

### 2.4 Test point & fiducial (P1-G) — **Tertutup**

Test point ditambahkan **di skematik** (`Connector:TestPoint`, global label) lalu disinkronkan ke PCB, sehingga parity skematik ↔ PCB tetap bersih.

| Ref | Net | Posisi (mm) | Kegunaan bring-up |
|---|---|---|---|
| `TP1` | `VBUS_PD` | (16.2, 21.4) | Tegangan kontrak PD, surge saat transisi |
| `TP2` | `VOUT` | (74.0, 6.0) | Tegangan output di dekat terminal `J3` |
| `TP3` | `3V3_LOGIC` | (17.0, 26.4) | Rail buck / ripple |
| `TP4` | `GND` | (16.2, 18.4) | Referensi probe (bersebelahan dengan TP1) |
| `TP5` | `INA_ALERT` | (30.5, 25.4) | Pengukuran latensi trip (ALERT → gate) |

- Footprint: `TestPoint_Pad_D1.5mm` (SMD, tanpa part). Tidak masuk BOM (`in_bom no`).
- **Fiducial**: `FID1` (16.0, 8.5), `FID2` (75.0, 51.0), `FID3` (12.0, 47.5). Footprint `Fiducial_1mm_Mask2mm`, *board-only*, tidak masuk BOM maupun CPL. Ketiganya tidak segaris, dan tidak ada copper net lain dalam radius ≥ 1.9 mm.

### 2.5 Perapian library & parity (P2-F) — **Tertutup sebagian**

| Item | Sebelum | Sesudah |
|---|---|---|
| `MountingHole_3.2mm` tidak ada di library (×4) | warning | Diganti `MountingHole:MountingHole_3.2mm_M3`, *board-only*, teks referensi disembunyikan |
| Lib-ID tanpa nickname (`R25`, `R26`, `J2`, `U1`) | parity mismatch | Diberi nickname library lengkap |
| Net `unconnected-(…)` di 8 pad | parity `net_conflict` ×8 | Disinkronkan dari netlist |
| `ESP32-C3-WROOM-02` beda dari library | warning | **Tetap** (disengaja) |

> Catatan: footprint MH lama adalah versi custom dengan bukaan mask 6 mm dan tanpa courtyard. Versi library punya courtyard r = 3.45 mm dan sudah dicek tidak bertabrakan dengan footprint lain.

---

## 3. Perubahan Dokumen & Repo (P2-A, P2-G, P2-H)

| Item | Perubahan |
|---|---|
| `docs/README.md`, `docs/01`, `docs/02` | Rujukan sisa `SCT2632STER` → `TPS54260DGQ`, `ESP32-C3-MINI-1-N4` → `ESP32-C3-WROOM-02-N4`, `R_FREQ 200 kΩ` → `R_T 240 kΩ`, pin `BST/SW` → `BOOT/PH`, paket `ESOP-8` → `MSOP-10 PowerPAD`. Kalimat trade-off di `docs/02` yang menjelaskan **mengapa** SCT2632 ditolak tetap dipertahankan. |
| `docs/PROJECT_OVERVIEW.md` | `Rev-A` → `Rev-B.1`; `INA219/INA226` → `INA226`; "TVS 24 V … proteksi ESD" → `SMBJ22A` + flyback `SS34`, plus catatan jujur bahwa ESD belum ada |
| Title block | Skematik: `Rev-B (Pra-PCB)` → `Rev-B.1`. PCB: judul, rev, company, dan komentar perubahan diisi |
| `LICENSE` | **CERN-OHL-S-2.0** (teks resmi dari SPDX) |

Dokumen review/audit historis (`review-*.md`, `05`, `06`, `07`) **tidak diubah**, karena isinya catatan kondisi pada saat audit tersebut dilakukan.

---

## 4. Status Temuan Setelah Rev-B.1

| ID | Status |
|---|---|
| R-1 Leher VBUS `J1` | ✅ Tertutup |
| P1-G Test point & fiducial | ✅ Tertutup |
| P1-H `D1` jauh / `J3` tepi | ✅ `J3` tertutup · ⚠️ `D1` membaik (4.9 mm, batas courtyard) |
| P2-A Drift dokumen | ✅ Tertutup untuk dokumen desain aktif |
| P2-F Warning library | ⚠️ 1 tersisa (ESP32, disengaja) |
| P2-G Title block `rev` | ✅ Tertutup |
| P2-H `LICENSE` | ✅ Tertutup |
| P1-B Firmware (`MODE 101`, dst.) | ❌ Terbuka — prioritas 6 |
| P1-I Paket manufaktur | ❌ Terbuka — prioritas 5 |
| P1-D Hot loop buck, P2-B ESD, P2-C fuse, P2-J UVLO | ❌ Tidak dalam cakupan Rev-B.1 |

---

## 5. Perintah Verifikasi

```bash
kicad-cli sch erc hardware/usbc_pd_smart_psu.kicad_sch --severity-all -o erc.rpt
kicad-cli pcb drc hardware/usbc_pd_smart_psu.kicad_pcb --severity-all --schematic-parity -o drc.rpt
```

**Hasil**: ERC `0` · DRC `0 error / 0 unconnected / 0 footprint error / 1 warning (ESP32 lib mismatch)`.
