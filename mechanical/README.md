# Mekanikal — Case 3D-Print & Tampilan OLED

| Berkas | Isi |
|---|---|
| [`case/psu_case.scad`](case/psu_case.scad) | Case parametris OpenSCAD: `base`, `lid`, `button` (×3), dan `assembly` untuk preview |
| [`case/img/pcb_top.png`](case/img/pcb_top.png), [`pcb_iso.png`](case/img/pcb_iso.png) | Render 3D board Rev-B.1 dari KiCad |
| [`case/img/lid_overlay.png`](case/img/lid_overlay.png) | Posisi semua bukaan tutup di atas board (cek tabrakan) |
| [`oled-ui/oled_mockups.png`](oled-ui/oled_mockups.png) | Mockup 5 layar OLED (piksel 128×64 asli) |
| [`oled-ui/make_mockups.py`](oled-ui/make_mockups.py) | Generator mockup (`python3 make_mockups.py`) |

## 1. Wujud akhir

```text
          ┌─────────── terminal VOUT (+ / −), obeng dari atas ──┐
   ┌──────┴──────────────────────────────────────────────────────┴──┐
   │ USB-C PD SMART PSU        ║║║║║║║║║║║ (ventilasi Q1/Q2)  [+ −]  │
   │                                                                │
 ▷ │  ┌────────────────┐                                            │
USB│  │  11.97 V       │  ║║║║ (ventilasi buck)                      │
 -C│  │  0.853 A 10.2W │                             (area antena:  │
   │  └────────────────┘                              tanpa logam)  │
   │ [DBG]                                                          │
   │                       VOLT      OCP      ON/OFF                │
   │                       ( o )     ( o )    ( o )                 │
   └────────────────────────────────────────────────────────────────┘
          90.6 × 59.6 × 26.6 mm · PLA/PETG · 4 baut M3×16
```

| Bagian | Detail |
|---|---|
| Ukuran luar | **90.6 × 59.6 × 26.6 mm** (sedikit lebih besar dari kartu nama, setebal korek api) |
| Susunan | Lantai 2 mm → standoff 5 mm → PCB → ruang 16 mm → tutup 2 mm |
| Pengikat | 4× **M3×16** dari bawah, menembus standoff dan PCB, lalu self-tap ke tiang tutup. Satu set baut mengunci base, PCB, dan tutup sekaligus |
| USB-C | Lubang 13 × 7.5 mm di dinding kiri, muat overmold plug sampai 12.4 mm |
| Terminal `J3` | Bukaan berbentuk U (dinding atas + tutup): kabel masuk dari samping, obeng dari atas |
| Tombol | 3 plunger cetak (Ø5, panjang ±15 mm) di tabung pemandu, langsung menekan aktuator PTS645 (4.3 mm) |
| Debug `J4` | Bukaan kecil di tutup, kabel dupont bisa dicolok tanpa membuka case. **Pin 1 sekarang NC** (lihat docs/09 S-1) |
| Ventilasi | Slot di tutup dan lantai di atas/bawah `Q1`/`Q2`/`R24` dan buck `L1`/`D5` |
| Antena | Tidak ada logam di area kanan. **Jangan pakai case logam atau cat metalik** |

## 2. Layar (OLED, bukan LCD)

Modul yang dipakai: **OLED 0.96" SSD1306, 128×64, I2C, 4 pin**. Varian dua warna (16 baris atas kuning, sisanya biru) paling umum dan murah. Varian putih atau biru penuh juga cocok.

- **Dipasang di tutup**, bukan di PCB (Opsi 1 di docs/06 §7.4). PCB tidak perlu diubah, dan jendela otomatis segaris dengan layar.
- Pegangan: 4 tiang dengan lubang pilot M2. Bisa pakai baut **M2×5 self-tap** atau lem panas.
- Sambungan: **4 kabel ±7 cm** dari pin modul ke `J2` di PCB (`G`, `3V`, `CL`, `DA`).
  - Solder kabel **langsung** ke pin modul, atau potong header-nya pendek. Housing dupont female ±14 mm tidak muat di bawah tutup.
  - Di sisi PCB, colok kabel ke `J2` (socket female) memakai pin header male.
- ⚠️ **Cek urutan pin modul sebelum dicolok.** `J2` memakai urutan `GND, VCC, SCL, SDA`. Sebagian modul memakai `VCC, GND, …`; kalau terbalik, modul rusak.
- Header modul menghadap ke **atas** (ke arah terminal), jadi teks tampil tegak tanpa rotasi di firmware.

### Ukur modul sebelum cetak

Ukuran modul 0.96" berbeda tiap penjual. Ukur modul Anda, lalu sesuaikan parameter berikut di `psu_case.scad`:

| Parameter | Default | Arti |
|---|---|---|
| `oled_pcb` | `[27.3, 27.8]` | Ukuran PCB modul |
| `oled_hole` | `[23.4, 23.8]` | Jarak antar pusat lubang M2 |
| `oled_glass_h` | `1.7` | Tebal kaca di atas PCB modul |
| `oled_win_dy` | `-1.2` | Offset pusat area aktif dari pusat modul (− = ke arah header) |

### Mockup layar

![OLED mockups](oled-ui/oled_mockups.png)

1. **Boot**: kemampuan PDO charger. Level yang tidak tersedia dicoret.
2. **Standby**: setpoint, tegangan terukur, output OFF.
3. **ON**: V besar, A dan W, plus bar arus terhadap batas OCP.
4. **TRIP**: arus puncak yang memicu trip, output diputus, tombol ON/OFF menjadi RESET.
5. **Pilih tegangan**: tombol `VOLT` berpindah antar level (hanya saat OFF).

Mockup ini 1-bit 128×64 apa adanya, jadi tiap piksel bisa ditiru 1:1 di firmware. Untuk mendesain ulang atau langsung menghasilkan kode `U8g2`/`Adafruit_GFX`, pakai **lopaka.app**. Untuk simulasi ESP32-C3 + SSD1306 tanpa hardware, pakai **wokwi.com**.

## 3. Render & ekspor STL

```bash
sudo apt install openscad
openscad mechanical/case/psu_case.scad                                     # preview (assembly)
openscad -D 'part="base"'   -o base.stl   mechanical/case/psu_case.scad
openscad -D 'part="lid"'    -o lid.stl    mechanical/case/psu_case.scad    # sudah terbalik, siap cetak
openscad -D 'part="button"' -o button.stl mechanical/case/psu_case.scad    # cetak 3 buah
openscad -D 'part="button_x3"' -o buttons_x3.stl mechanical/case/psu_case.scad  # atau 3 tombol dalam 1 file
```

Setelan cetak: PLA/PETG, layer 0.2 mm, infill 20 %, **tanpa support**.

> **Status verifikasi**: posisi semua bukaan sudah dicek terhadap koordinat footprint KiCad (lihat `case/img/lid_overlay.png`). Tinggi komponen diambil dari model STEP KiCad: `J3` 13.8 mm, `J4` 8.65 mm, `J2` 8.5 mm, tombol 4.3 mm. **Model `.scad` belum dirender di mesin pembuatnya** (OpenSCAD tidak terpasang), jadi render sekali dan cek dulu sebelum mencetak.
