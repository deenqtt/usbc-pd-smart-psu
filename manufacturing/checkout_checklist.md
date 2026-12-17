# JLCPCB Pre-Payment & Post-Delivery Checklist (Rev-B.2)

Gunakan checklist ini sebelum menekan tombol **Pay** di JLCPCB dan saat board tiba untuk perakitan akhir.

---

## A. Pre-Upload Verification (Lokal)

- [x] **Gerber ZIP terbaru**: Gunakan **`manufacturing/usbc_pd_smart_psu_rev-b2_gerber.zip`** (bukan `rev-b1`!).
- [x] **Paritas 100% terverifikasi**:
  - `jlc_bom.csv`: **34 baris unik / 64 part SMD**, `0` kolom LCSC kosong.
  - `jlc_cpl.csv`: **64 part SMD** (Top side), rotasi & centroid `U4` (`Mid X = 69.5500mm`) sudah terkoreksi.
  - `hand_solder_tht.csv`: **3 part THT** (`J2`, `J3`, `J4`).
  - DNP: **`R25`, `R26`** (5.1 kΩ `CC1/CC2`) tidak ada di BOM & CPL (internal `Rd` aktif pada `CH224A`).
- [x] **Stok live & tier biaya terverifikasi**:
  - **18 Basic** (`$0`) + **5 Preferred Extended** (`$0`: `R5`, `D3`, `D4`, `D5`, `D6`) + **11 Extended** (`$33.00`).
  - Stok terendah di seluruh BOM > 2,500 pcs (`C49066909` = 2,575 pcs).

---

## B. JLCPCB Gerber Viewer Check (Saat Upload ZIP)

- [ ] Dimensi terbaca otomatis: **`85.0 × 54.0 mm`**, **2 Layer**, tebal **`1.6 mm`**.
- [ ] **4 lubang mounting M3** (`Ø3.2 mm` NPTH) terlihat di keempat sudut `(4,4)`, `(81,4)`, `(4,50)`, `(81,50)`.
- [ ] **4 slot shield USB-C** (`J1`) di tepi kiri terbaca sebagai *plated slots* (bukan lubang bulat sempit).
- [ ] **Area antena `ESP32-C3` (`U4`)** di sisi kanan (`X = 73.2..85 mm`) **100% bebas tembaga** pada Top (`F.Cu`) dan Bottom (`B.Cu`).
- [ ] **Silkscreen** judul `USB-C PD Smart PSU Rev-B.2`, label `VOLT / OCP / ON/OFF`, polaritas terminal `J3` (`- / +`), dan `J4` (`NC / D- / D+ / G`) terbaca jelas & tidak terpotong mask.
- [ ] **Surface Finish**: pilih **ENIG** *(disarankan untuk pitch 0.5 mm `U2/U3`)* atau **LeadFree HASL**.

---

## C. JLCPCB BOM Matching Check

- [ ] Upload `manufacturing/jlc_bom.csv` & `manufacturing/jlc_cpl.csv` dengan opsi **Economic PCBA — Top Side Only**.
- [ ] Pastikan **34/34 baris** berstatus *Matched* hijau tanpa peringatan *Shortfall* atau *Out of Stock*.
- [ ] Pastikan **Extended Parts Fee** = **`$33.00`** (`11` Extended parts; jika tiba-tiba naik, cek apakah salah satu Preferred Extended part `C4197 / C19077408 / C7502694 / C7420367 / C19077397` berubah status).
- [ ] Jika salah satu Extended part mendadak habis saat order, gunakan alternatif drop-in yang sudah diverifikasi di [`README.md`](README.md):
  - `Q1/Q2` (`C49066909`) → `C7472428` (`UMW NTF2955T1G`, SOT-223)
  - `F1` (`C1972666`) → `C57525` (`Littelfuse 0466005.NRHF`, 32 V 5 A) atau `C2980745` (`12H1500C`, 63 V 5 A)
  - `D1` (`C151920`) → `C10214` (`RUILON SMBJ22A`, SMB)
  - `L1` (`C177248`) → `C181721` (`SXN SMMS0530-100M`, 5.5×5.2×3.0 mm)
  - `R24` (`C105360`) → `C154677` (`RALEC LR2512-22R020F4`, 20 mΩ 1% 2 W ±25 ppm)

---

## D. JLCPCB 3D Component Placement Preview (WAJIB CEK SATU PER SATU!)

Lihat board dari **tampak atas** (port USB-C `J1` di tepi kiri, terminal `J3` di kanan-atas):

- [ ] **`J1` (USB-C `C165948`)**: Mulut konektor menghadap **tepi kiri**, 4 kaki shield tepat di slot, 16 pin SMD duduk rapi di pad.
- [ ] **`U4` (`ESP32-C3-WROOM-02-N4` `C2934560`)**: Badan modul tepat di kotak silkscreen, **antena PCB di sisi kanan** (di atas area bebas tembaga), bukan bergeser 3 mm ke kiri!
- [ ] **`U1` (`CH224A` `C42459160`)**: Titik Pin 1 di **kiri-atas**, cocok dengan titik silkscreen.
- [ ] **`U2` (`TPS54260DGQR` `C51800`)**: Titik Pin 1 di **kiri-atas**, PowerPAD di tengah.
- [ ] **`U3` (`INA226AIDGSR` `C49851`)**: Titik Pin 1 di **kiri-atas**.
- [ ] **`Q1` (`HT06P460S` `C49066909`)**: Tab besar (Drain) di **kanan**, 3 kaki kecil di **kiri**.
- [ ] **`Q2` (`HT06P460S` `C49066909`)**: Tab besar (Drain) di **kiri**, 3 kaki kecil di **kanan** (berlawanan 180° terhadap `Q1`).
- [ ] **`Q3` (`MMBT3904` `C20526`)**: 2 kaki di **kiri**, 1 kaki di **kanan**.
- [ ] **`D1` (`SMBJ22A`), `D2` (`SS34`), `D3` (`BZT52C10`)**: Garis/band **katoda di BAWAH**, sejajar dengan garis katoda silkscreen! *(Jika terbalik, klik Rotate 180° di viewer!)*
- [ ] **`D4` (`BAT54WS`)**: Garis/band **katoda di KIRI**, sejajar dengan garis katoda silkscreen!
- [ ] **`D5` (`SS36`), `D6` (`BZT52C3V6`)**: Garis/band **katoda di ATAS** (`D5` menghadap `U2`), sejajar dengan garis katoda silkscreen!
- [ ] **`SW1`, `SW2`, `SW3` (`KH-6X6X4.3H-STM` `C2837530`)**: 4 kaki gull-wing menghadap **kiri-kanan** tepat di atas 4 pad (tidak berputar 90°!).
- [ ] **`F1` (`0440005.WRA` `C1972666`)**: Duduk vertikal di `(12.3, -22.8)` tepat antara `J1` dan `D1`.
- [ ] **`L1` (`FXL0530-100-M` `C177248`)**: Kedua terminal duduk simetris di dalam pad `MAPI-5030` (`48.0, -38.0`).
- [ ] Centang **Confirm Parts Placement (Free)** sebelum checkout.

---

## E. Post-Delivery & First Power-Up Bring-Up Checklist

1. **Inspeksi Visual & Kontinuitas (Sebelum Colok USB-C)**:
   - [ ] Ukur resistansi `VBUS_PD` ke `GND`, `3V3_LOGIC` ke `GND`, dan `VOUT` ke `GND` dengan multimeter — pastikan tidak ada short (`> 1 kΩ`).
   - [ ] Pastikan `R25` dan `R26` kosong (DNP) dan ukur `CC1–GND` / `CC2–GND` ≈ `5.1 kΩ` (dari internal `Rd` `CH224A`).
2. **Solder Manual Part THT**:
   - [ ] Solder `J3` (terminal 2P 5.08 mm, arah lubang kabel menghadap tepi atas board).
   - [ ] Solder `J2` (header female 1×4 OLED) dan opsional `J4` (header male 1×4 USB debug; **Pin 1 = NC**).
3. **Verifikasi Modul OLED Sebelum Dipasang**:
   - [ ] ⚠️ Cocokkan label pin modul OLED 0.96" SSD1306 dengan `J2`: **`GND – 3V3 – SCL – SDA`**!
4. **First Power-Up (Tanpa Beban di `J3`)**:
   - [ ] Colok charger USB-C PD 5 V (atau power supply 5 V ber-current-limit 200 mA).
   - [ ] Verifikasi `VBUS_PD ≈ 5.0 V` (default aman dari `PD_CFG1` pull-up), `3V3_LOGIC ≈ 3.27 V`, dan `VOUT = 0 V` (output default OFF!).
   - [ ] Flash firmware lewat `J4` (`D−`, `D+`, `GND`, tekan tahan `ON/OFF` / `IO9` saat power-up untuk masuk USB download mode).
   - [ ] Uji pembacaan `VBUS_PD` via ADC `IO0` saat output OFF, lalu uji negosiasi PD (5/9/12/15/20 V) dan trip hardware e-Fuse `INA226` sebelum merakit ke case 3D-print (`4× M3×16` + `4× M2×4`).
