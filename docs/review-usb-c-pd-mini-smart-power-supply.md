# Engineering Review — USB-C PD Mini Smart Power Supply
## Review dokumen Rev-A dan usulan revisi sebelum schematic KiCad

**Status dokumen:** Review awal engineering  
**Basis review:** `README.md`, `01-tujuan-dan-arsitektur.md`, `02-komponen-dan-bom.md`, `03-perhitungan-matematika.md`, dan `04-logika-dan-firmware.md`  
**Tujuan:** Menilai kesiapan desain Rev-A, mengidentifikasi isu yang harus diselesaikan, dan menetapkan keputusan desain sebelum masuk Phase 3 (Schematic KiCad).

> **Catatan penting:** Dokumen ini merupakan review desain awal, bukan sertifikasi keselamatan atau persetujuan produksi. Nilai komponen, asumsi, rangkaian proteksi, dan layout harus diverifikasi terhadap datasheet resmi serta diuji secara terkendali sebelum digunakan.

---

# 1. Ringkasan eksekutif

Proyek ini memiliki dasar arsitektur yang cukup baik: USB-C PD sebagai sumber daya, CH224K untuk pemilihan profil tegangan, INA226 untuk pemantauan high-side, ESP32-C3 untuk kontrol dan antarmuka, serta pemutusan output melalui MOSFET dengan jalur hardware trip.

Namun, saya **belum merekomendasikan langsung membuat schematic final atau memesan PCB**. Ada beberapa hal yang harus dibereskan lebih dahulu, terutama:

1. Koordinasi proteksi surge antara SMBJ24A, SY8303AIC, AO4407A, dan komponen lain pada jalur input.
2. Proteksi arus balik (*reverse-current/back-feed*) dari sumber eksternal yang terhubung ke VOUT.
3. Validasi waktu respons dan perilaku rangkaian hardware fast-trip INA226.
4. Verifikasi bahwa MOSFET bekerja dengan margin tegangan, gate drive, arus, dan temperatur yang cukup.
5. Penegasan fungsi preset arus: desain saat ini merupakan **overcurrent cutoff/e-Fuse**, bukan constant-current regulator.
6. Pemeriksaan ulang pin mapping, khususnya penggunaan GPIO strapping ESP32-C3.
7. Verifikasi datasheet, footprint, nomor LCSC, stok, dan status Basic/Extended seluruh BOM.

**Arah rekomendasi:** lanjutkan sebagai revisi engineering sebelum PCB pertama (Rev-B atau revisi pra-PCB). Pertahankan konsep utama dan komponen yang masih sesuai, tetapi jangan mengunci komponen power-path sebelum analisis proteksi selesai.

---

# 2. Ringkasan spesifikasi Rev-A

| Parameter | Spesifikasi dalam dokumen |
|---|---|
| Sumber input | USB-C Power Delivery |
| Profil tegangan | 5 V, 9 V, 12 V, 15 V, 20 V |
| Arus maksimum | 3,0 A kontinu |
| Daya maksimum teoritis | 60 W pada 20 V × 3 A |
| Monitoring | Tegangan, arus, dan daya melalui INA226 |
| Proteksi output | Preset 100 mA–3 A dan hardware fast-trip |
| MCU | ESP32-C3-MINI-1-N4 |
| PD sink | CH224K |
| Display | OLED SSD1306 0,96 inci, I2C |
| Kontrol | 3 tombol: VOLT, LIMIT, ON/OFF |
| PCB | 85 × 54 mm, 2-layer FR-4, tebal 1,6 mm |
| Buck logic | SY8303AIC, rail 3,3 V |
| Shunt | 20 mΩ, 1%, 1 W, paket 2512 |
| MOSFET output Rev-A | AO4407A P-channel tunggal |

## 2.1 Klarifikasi fungsi produk

Desain ini lebih tepat disebut **programmable USB-C PD power supply dengan pilihan profil tegangan tetap**, bukan bench supply laboratorium dengan pengaturan tegangan kontinu.

Tegangan keluaran mengikuti profil PD yang dipilih: 5/9/12/15/20 V. Desain tidak menunjukkan rangkaian buck/boost yang mengatur VOUT secara kontinu.

Pada 20 V dan 3 A, daya teoritis maksimum adalah:

\[
P = V \times I = 20 \times 3 = 60\text{ W}
\]

Akan tetapi, kemampuan aktual tetap dibatasi oleh charger PD, kabel, konektor, temperatur, dan batas arus desain. Profil 5 V tidak dapat menghasilkan 60 W pada batas 3 A; dayanya maksimum 15 W secara teoritis.

---

# 3. Hal yang sudah baik dan sebaiknya dipertahankan

## 3.1 Arsitektur sistem cukup jelas

Blok utama telah dipisahkan menjadi:
- Negosiasi USB-C PD melalui CH224K.
- Pengukuran high-side melalui shunt dan INA226.
- Pengendalian output melalui MOSFET.
- Rail 3,3 V untuk ESP32-C3, OLED, dan rangkaian logika.
- Hardware trip yang tidak bergantung sepenuhnya pada firmware.

Pemisahan fungsi ini merupakan fondasi yang baik untuk schematic.

## 3.2 Safe state saat boot

Dokumen menetapkan:
- CFG1 CH224K diberi pull-up untuk menjaga profil awal 5 V.
- Basis MMBT3904 diberi pull-down agar sakelar output berada pada kondisi OFF saat MCU reset atau belum aktif.

Prinsip *output default OFF* perlu dipertahankan. Implementasi final tetap harus diperiksa pada kondisi power-up, brown-out, reset, firmware belum berjalan, dan GPIO high-impedance.

## 3.3 INA226 dan shunt 20 mΩ

Perhitungan dasar shunt dalam dokumen:

\[
V_{shunt}=3\text{ A}\times0.020\Omega=60\text{ mV}
\]

\[
P_{shunt}=3^2\times0.020=0.18\text{ W}
\]

Nilai shunt 20 mΩ memberikan sinyal pengukuran 60 mV pada 3 A. Dengan resistor 1 W, rating daya nominal memiliki margin, tetapi temperatur aktual, toleransi, footprint, copper area, dan kemampuan Kelvin connection tetap harus diverifikasi.

Pertahankan:
- Kelvin sensing langsung dari pad shunt.
- Jalur sense terpisah dari jalur arus besar.
- Penempatan INA226 dekat dengan shunt.
- Kalibrasi setelah perakitan.

## 3.4 Interlock firmware

Aturan berikut sudah tepat sebagai prinsip desain:
- Tegangan PD tidak boleh diubah saat output ON.
- Tegangan aktual perlu diverifikasi setelah negosiasi PD.
- Setelah trip, output tidak boleh menyala otomatis.
- Pengguna harus melakukan reset/clear latch secara sadar.

Aturan ini harus tetap ada di firmware dan didukung oleh keadaan hardware yang aman.

## 3.5 Kapasitor output kecil

Dokumen memilih 100 nF + 1 µF di VOUT untuk membatasi energi yang tersimpan. Ini konsisten dengan tujuan mengurangi energi yang dilepas ke DUT ketika terjadi fault. Nilai akhir tetap perlu ditinjau bersama kebutuhan stabilitas beban, kabel, dan beban induktif.

---

# 4. Temuan prioritas tinggi — harus diselesaikan sebelum schematic final

## 4.1 Koordinasi proteksi surge input

**Status: P0 — wajib dianalisis ulang**

Rev-A menggunakan:
- TVS SMBJ24A.
- Buck SY8303AIC dengan rating input maksimum yang dicantumkan 40 V.
- P-MOSFET AO4407A dengan rating VDS maksimum -30 V.

Dokumen mencantumkan tegangan clamping maksimum SMBJ24A sebesar 38,9 V pada kondisi uji arus pulsa tertentu. Angka itu sangat dekat dengan rating maksimum 40 V buck dan lebih tinggi daripada rating VDS 30 V AO4407A.

Margin buck berdasarkan angka tersebut:

\[
40.0-38.9=1.1\text{ V}
\]

Margin 1,1 V terlalu tipis untuk dijadikan dasar klaim proteksi tanpa analisis transien lebih lanjut. Selain itu, tegangan clamping TVS bukan satu angka yang selalu muncul pada setiap kondisi; nilainya bergantung pada arus pulsa, bentuk gelombang, impedansi sumber, layout, dan kondisi aktual.

### Rekomendasi review

1. Petakan node mana saja yang benar-benar menerima tegangan surge.
2. Verifikasi kurva TVS, bukan hanya nilai clamping maksimum pada satu kondisi uji.
3. Periksa rating absolut dan kondisi operasi buck, MOSFET, CH224K, INA226, kapasitor, serta komponen lain yang terhubung ke jalur tersebut.
4. Evaluasi buck dengan rating input lebih tinggi jika hasil koordinasi tetap memiliki margin yang tidak memadai.
5. Evaluasi MOSFET dengan rating tegangan yang sesuai terhadap tegangan maksimum dan transien yang mungkin muncul.
6. Pastikan proteksi tidak hanya aman secara tegangan, tetapi juga memiliki kemampuan energi dan termal yang memadai.

**Keputusan sementara:** jangan mengunci SMBJ24A + SY8303AIC + AO4407A sebagai kombinasi final sebelum analisis surge selesai. Jangan memilih TVS atau buck pengganti hanya berdasarkan rating tegangan nominal; lakukan koordinasi seluruh jalur.

## 4.2 Reverse-current / battery back-feed protection

**Status: P0 — wajib diputuskan berdasarkan jenis beban yang akan digunakan**

FMEA Rev-A telah mengidentifikasi bahwa satu P-MOSFET tidak memblokir arus balik pada semua kondisi OFF karena adanya body diode. Jika baterai atau sumber eksternal aktif tersambung ke VOUT saat USB-C dilepas, terdapat risiko arus mengalir kembali menuju sisi VBUS PD.

### Usulan: back-to-back MOSFET

Dua MOSFET yang dipasang back-to-back dengan orientasi body diode berlawanan dapat memblokir jalur arus melalui body diode ketika sakelar OFF.

Namun, perlu dibedakan dua kebutuhan:

| Kebutuhan | Catatan desain |
|---|---|
| Memblokir back-feed saat output OFF | Back-to-back MOSFET dapat menjadi pendekatan yang sesuai, setelah topologi dan gate drive diverifikasi |
| Memblokir arus balik saat output ON | Dua MOSFET yang ON dapat menghantarkan arus dua arah; perlu reverse-current blocking/ideal-diode controller atau arsitektur lain yang memang mengatur arah arus |

### Hal yang harus dihitung dan diperiksa

- Apakah MOSFET dipasang common-source atau common-drain dan alasan pemilihannya.
- Tegangan VGS maksimum pada seluruh kondisi.
- Gate drive untuk kedua MOSFET.
- RDS(on) total pada temperatur kerja.
- Rugi daya dan kenaikan temperatur pada arus 3 A.
- Kondisi ketika input USB-C hilang sementara VOUT masih diberi tegangan eksternal.
- Kondisi ketika output ON dan sumber eksternal terhubung.
- Perilaku saat reset, trip, dan transisi ON/OFF.

**Rekomendasi:** masukkan reverse-current protection sebagai keputusan arsitektur sebelum PCB pertama jika perangkat akan dipakai dengan baterai atau sumber eksternal pada terminal output. Jangan menganggap back-to-back MOSFET otomatis memblokir arus balik saat kanal MOSFET sedang ON.

## 4.3 Validasi hardware fast-trip INA226

**Status: P0 — wajib divalidasi**

Konsep Rev-A:
1. INA226 mendeteksi kondisi shunt over-limit.
2. Pin ALERT berubah menjadi LOW.
3. Jalur BAT54 memengaruhi node basis MMBT3904.
4. MMBT3904 berhenti mengendalikan gate MOSFET.
5. MOSFET memutus output.

Ini merupakan pendekatan yang baik karena proteksi tidak sepenuhnya bergantung pada loop firmware. Namun, klaim waktu trip total belum boleh disamakan dengan waktu konversi shunt INA226 saja.

Dokumen mencantumkan:
- Shunt conversion time 140 µs.
- Bus conversion time 1,1 ms.
- Averaging 1.
- Continuous mode.
- Konstanta waktu gate sekitar 48,4 µs dari pendekatan R × C.

Konstanta waktu RC bukan jaminan bahwa MOSFET sudah OFF sepenuhnya pada waktu tersebut. Waktu total dipengaruhi konfigurasi INA226, kondisi alert, rangkaian transistor/dioda, karakteristik gate MOSFET, dan beban.

### Rekomendasi review

- Verifikasi konfigurasi register INA226 dan jenis alert yang dipilih.
- Pastikan Alert Limit dihitung dalam satuan register yang benar.
- Pastikan polaritas dan koneksi ALERT–BAT54–MMBT3904 benar pada schematic.
- Periksa kondisi output ketika ALERT aktif, ketika MCU hang, dan ketika MCU reset.
- Hitung atau ukur waktu dari fault sampai arus output benar-benar turun.
- Pastikan trip tetap terkunci dan tidak auto-restart.
- Uji rangkaian trip secara terpisah dari firmware sebelum mengandalkan proteksi tersebut.

**Catatan:** INA226 adalah monitor/pengukur dengan fungsi alert, bukan pengganti otomatis untuk dedicated fast eFuse controller. Jika target proteksi membutuhkan respons sangat cepat dan terjamin, pertimbangkan dedicated current-limit/eFuse controller setelah kebutuhan waktu trip ditetapkan.

## 4.4 MOSFET output dan gate-drive

**Status: P0/P1 — komponen power-path belum boleh dikunci**

AO4407A pada Rev-A memiliki rating VDS -30 V. Selain koordinasi surge, perlu dipastikan bahwa tegangan gate-source, temperatur, SOA, dan RDS(on) sesuai kondisi nyata.

Dokumen menyebut nilai RDS(on) 17 mΩ pada VGS -4,5 V. Perhitungan rugi konduksi ideal pada 3 A:

\[
P=I^2R=3^2\times0.017=0.153\text{ W}
\]

Angka ini hanya berlaku jika RDS(on) tersebut memang dijamin pada kondisi gate dan temperatur yang relevan. Nilai aktual dapat meningkat ketika temperatur junction naik.

### Rekomendasi

- Verifikasi parameter dari datasheet pabrikan dan kondisi pengujiannya.
- Pastikan tegangan gate drive minimum yang benar-benar tersedia.
- Periksa VGS maksimum dan rangkaian clamp.
- Periksa SOA dan karakteristik switching, bukan hanya rating arus nominal.
- Hitung rugi daya dan temperatur pada kondisi PCB aktual.
- Jika memakai dua MOSFET back-to-back, hitung resistansi total dan rugi daya keduanya.

**Keputusan sementara:** evaluasi MOSFET pengganti dengan rating tegangan yang sesuai hasil analisis surge dan RDS(on) yang dijamin pada tegangan gate aktual. Jangan menetapkan part number baru sebelum topologi final ditentukan.

## 4.5 Definisi fungsi current limit

**Status: P0 — spesifikasi produk harus diperjelas**

Preset Rev-A:
`100 mA, 150 mA, 250 mA, 500 mA, 1 A, 1,5 A, 2 A, 3 A`.

Dengan arsitektur INA226 ALERT yang mematikan MOSFET, fungsi ini adalah **overcurrent cutoff / trip threshold**, bukan constant-current regulation.

Contoh:
- Jika batas disetel 500 mA dan beban menarik 300 mA, output tetap ON.
- Jika arus melampaui ambang trip, rangkaian memutus output dan masuk status TRIPPED_LATCHED.
- Rangkaian tidak mempertahankan arus tepat 500 mA dengan menurunkan tegangan output.

### Rekomendasi

Untuk Rev-A/Rev-B awal, pertahankan overcurrent cutoff agar desain tidak terlalu kompleks. Ubah label UI/dokumentasi menjadi:
- `CURRENT TRIP`
- `OCP LIMIT`
- `TRIP THRESHOLD`

Jangan menyebutnya constant-current mode kecuali kelak ditambahkan rangkaian regulasi arus yang memang dirancang untuk fungsi tersebut.

---

# 5. Review logika firmware dan pin mapping

## 5.1 GPIO strapping ESP32-C3

Dokumen menggunakan GPIO2, GPIO8, dan GPIO9 untuk tombol active-low dengan pull-up 10 kΩ. Ketiganya merupakan strapping pins pada ESP32-C3, sehingga keadaan pin saat reset/boot harus diperiksa dengan cermat.

Dokumen juga memberi catatan bahwa GPIO9 yang ditahan saat reset dapat mengarahkan perangkat ke bootloader.

### Rekomendasi

- Periksa tabel strapping pada datasheet ESP32-C3 dan modul yang digunakan.
- Pastikan tombol yang ditekan ketika power-up tidak menyebabkan mode boot yang tidak diinginkan.
- Pertimbangkan memindahkan tombol ke GPIO non-strapping bila pin budget memungkinkan.
- Jika tetap menggunakan pin tersebut, dokumentasikan perilaku tombol saat reset dan proses flashing.
- Uji boot normal, reset, brown-out, dan flashing dengan kondisi tombol tidak ditekan maupun ditekan.

## 5.2 Konsistensi designator

Ada ketidakkonsistenan penamaan transistor pada dokumen: MMBT3904 disebut dengan designator yang berbeda pada beberapa bagian. BOM mencantumkan AO4407A sebagai Q1 dan MMBT3904 sebagai Q2, sedangkan bagian pin mapping menyebut MMBT3904 sebagai Q1 pada satu keterangan.

### Rekomendasi

Tetapkan designator tunggal:
- Q1: P-MOSFET (atau designator baru setelah topologi final).
- Q2: NPN gate driver MMBT3904.
- Q3/Q4: MOSFET tambahan jika topologi back-to-back dipilih.

Perbarui diagram blok, BOM, perhitungan, dan firmware/hardware interface agar seluruhnya konsisten.

## 5.3 Interlock dan state machine

Pertahankan state:
- `BOOT_5V_OFF`
- `STANDBY_OFF`
- `PD_NEGOTIATING`
- `OUTPUT_ON`
- `TRIPPED_LATCHED`

Verifikasi juga perilaku:
- INA226 gagal diinisialisasi.
- I2C macet atau terputus.
- PD negotiation timeout.
- VBUS aktual tidak cocok dengan target.
- MCU reset ketika output sebelumnya ON.
- ALERT aktif ketika firmware tidak berjalan.
- Pengguna menekan tombol ketika proses negosiasi sedang berjalan.

Output harus tetap OFF ketika status atau pengukuran penting tidak dapat dipercaya.

---

# 6. Review komponen dan BOM

| Komponen/blok | Keputusan review | Alasan/tindak lanjut |
|---|---|---|
| CH224K | Pertahankan sementara | Sesuai fungsi pemilihan profil PD; verifikasi rangkaian VDD, CFG, PG, dan kompatibilitas charger |
| INA226 | Pertahankan sementara | Berguna untuk monitoring dan alert; validasi timing serta konfigurasi alert |
| ESP32-C3-MINI-1-N4 | Pertahankan sementara | Memadai untuk UI, kontrol, dan komunikasi |
| SY8303AIC | Evaluasi ulang | Margin terhadap clamping surge perlu dianalisis |
| AO4407A | Evaluasi/ganti jika diperlukan | Rating VDS 30 V harus dikoordinasikan dengan surge dan topologi baru |
| Back-to-back MOSFET | Tambahkan jika diperlukan oleh penggunaan | Menangani jalur body diode saat OFF; tidak otomatis memblokir arus balik saat ON |
| MMBT3904 | Pertahankan sementara | Periksa ulang bias, designator, dan perilaku saat ALERT |
| BAT54 | Validasi ulang | Periksa arah diode, level node, dan arus pada rangkaian trip |
| SMBJ24A | Evaluasi ulang | Koordinasi surge dan energi harus dibuktikan |
| SS34 | Validasi sesuai penggunaan | Pastikan rating, arah, arus, dan kebutuhan clamp beban induktif |
| Shunt 20 mΩ | Pertahankan sementara | Nilai dasar masuk akal; periksa toleransi, temperatur, dan Kelvin routing |
| Induktor 10 µH | Verifikasi datasheet | Periksa Isat, Irms, DCR, temperatur, dan kecocokan dengan buck |
| Resistor CH224K 2 × 510 Ω | Pertahankan sementara | Periksa derating temperatur dan rating paket |
| Kapasitor input buck | Verifikasi ulang | Periksa tegangan efektif, DC-bias, ripple current, dan rating temperatur |
| USB-C receptacle | Verifikasi footprint | Periksa pin CC, D+/D-, shield, mekanik, dan kemampuan arus |
| Output terminal | Verifikasi rating | Pastikan rating arus/temperatur dan kekuatan mekanis memadai |

## 6.1 BOM belum benar-benar terkunci

Dokumen menyebut sejumlah nomor LCSC masih perlu diverifikasi dan database stok JLCPCB belum tersedia pada saat penyusunan.

Sebelum BOM dikunci, verifikasi:
1. Manufacturer part number.
2. Datasheet resmi.
3. Footprint KiCad.
4. Nomor LCSC.
5. Status Basic/Extended.
6. Stok aktual.
7. Kesesuaian package dan pinout.
8. Kemungkinan substitusi yang tetap memenuhi spesifikasi listrik.

Jangan memilih komponen hanya karena tersedia sebagai Basic Part jika rating listrik atau karakteristiknya tidak cocok.

---

# 7. Rekomendasi arsitektur revisi

Arsitektur konseptual yang direkomendasikan untuk dibahas pada revisi berikutnya:

```mermaid
flowchart TD
    A[USB-C PD Input] --> B[Input Protection and Surge Coordination]
    B --> C[Current Shunt]
    C --> D[Reverse-Current / Output Switch Stage]
    D --> E[Output Terminal]

    B --> F[CH224K PD Sink]
    B --> G[3.3 V Buck Supply]
    G --> H[ESP32-C3]
    G --> I[INA226]
    G --> J[OLED]

    C -. Kelvin Sense .-> I
    I --> K[Hardware OCP / Trip Path]
    K --> D

    H --> F
    F --> H
    H --> D
    H --> J
```

Diagram ini masih konseptual. Posisi shunt, MOSFET, sensing, dan proteksi final harus ditentukan setelah diputuskan apakah arus balik hanya perlu diblokir saat OFF atau juga saat output ON.

## Prinsip desain yang wajib dipertahankan

1. Output default OFF saat power-up, reset, dan kondisi fault.
2. Hardware overcurrent protection tidak bergantung pada firmware.
3. Perubahan profil PD hanya dilakukan saat output OFF.
4. Tegangan VBUS aktual diverifikasi sebelum output diizinkan ON.
5. Setelah trip, tidak ada auto-restart.
6. Komponen power-path memiliki margin tegangan, arus, daya, dan temperatur yang dapat dibuktikan.

---

# 8. Fitur tambahan yang dipertimbangkan

| Fitur | Prioritas | Catatan |
|---|---|---|
| Reverse-current protection | Tinggi | Penting jika output dapat tersambung ke baterai/sumber eksternal |
| Input fuse/protection | Tinggi | Evaluasi sesuai karakteristik sumber dan fault yang mungkin terjadi |
| Reverse-voltage protection | Tinggi | Tinjau kebutuhan dan skenario salah sambung |
| Output voltage verification | Tinggi | Sebagian sudah ada melalui PG dan INA226; validasi batas toleransi |
| Output discharge | Menengah | Membantu memastikan VOUT turun setelah output OFF |
| Temperature monitoring | Menengah | Berguna untuk memantau MOSFET, shunt, dan area power |
| Penyimpanan konfigurasi | Rendah | Bukan prioritas keselamatan Rev-B |
| Constant-current regulation | Opsional/kompleks | Tidak termasuk fungsi Rev-A; memerlukan arsitektur regulasi tersendiri |

Jangan menambahkan semua fitur sekaligus. Prioritaskan proteksi dan validasi power-path terlebih dahulu agar kompleksitas, area PCB, dan biaya tetap terkendali.

---

# 9. Rencana kerja sebelum Phase 3

## Phase 2.1 — Architecture Revision
- [x] Putuskan kebutuhan reverse-current protection. *(Diputuskan: A — Blokir back-feed saat Output OFF via Back-to-Back P-MOSFET Common-Source)*
- [x] Putuskan topologi MOSFET output. *(Diputuskan: `2× DMP6023LE-13`, `-60 V`, `SOT-223`, Common-Source)*
- [x] Tetapkan apakah proteksi reverse current diperlukan saat OFF saja atau juga saat ON. *(OFF saja; limitasi ON dua arah didokumentasikan)*
- [x] Tinjau ulang koordinasi TVS, buck, MOSFET, dan kapasitor. *(Diputuskan: `SMBJ22A` `V_C=35.5 V` + `SCT2632STER` `60 V` + `DMP6023LE` `60 V` + Caps `50 V` + `CH224K` Pin 8 NC)*
- [x] Tetapkan apakah fungsi arus adalah cutoff atau constant-current regulation. *(Diputuskan: A — Overcurrent Cutoff / `OCP LIMIT`)*
- [x] Perbarui diagram blok dan FMEA.

## Phase 2.2 — Component Selection
- [x] Pilih kandidat MOSFET sesuai topologi dan hasil analisis. *(`2× DMP6023LE-13` `C154901`)*
- [x] Evaluasi buck converter dan input voltage rating. *(`SCT2632STER` `C2916526`, `4.5–60 V`)*
- [x] Evaluasi TVS berdasarkan kondisi surge yang relevan. *(`SMBJ22A`, `V_RWM=22 V`, `V_C=35.5 V`)*
- [x] Verifikasi rangkaian BAT54/MMBT3904. *(Designator dikunci: `Q1/Q2 = DMP6023LE`, `Q3 = MMBT3904`)*
- [ ] Periksa pinout dan footprint semua komponen. *(Dilakukan di KiCad Phase 3)*
- [ ] Verifikasi nomor LCSC, Basic/Extended, dan stok. *(Database lokal JLCPCB masih kosong; verifikasi live sebelum checkout PCBA)*

## Phase 2.3 — Electrical Calculation
- [x] Hitung ulang rugi daya MOSFET. *(Termasuk derating `R_DS(on)` panas `1.35×` pada `85 °C`)*
- [x] Hitung gate drive dan VGS pada seluruh kondisi. *(`4.18 V` @ `4.75 V`, `10.0 V` clamped @ `20 V`)*
- [x] Hitung respons hardware trip secara menyeluruh. *(Total realistis `~0.35–0.50 ms` dengan `VBUSCT=140 µs` & `VSHCT=140 µs`)*
- [x] Tinjau shunt, Kelvin sensing, dan toleransi pengukuran.
- [x] Hitung termal buck, induktor, resistor, MOSFET, dan shunt.
- [x] Tinjau lebar trace, via, copper pour, dan konektor.
- [x] Tinjau kondisi fault dan energi output.

## Gate review sebelum Phase 3
Schematic KiCad baru boleh dianggap siap dibuat setelah:
- [ ] Arsitektur proteksi disetujui.
- [ ] Semua rating komponen power-path memiliki margin yang dibuktikan.
- [ ] Jalur back-feed sudah ditangani sesuai kebutuhan penggunaan.
- [ ] Logika trip dan reset sudah didefinisikan.
- [ ] BOM awal dan footprint sudah diverifikasi.
- [ ] Spesifikasi fungsi output sudah jelas.

---

# 10. Pertanyaan keputusan desain

Bagian ini harus diisi sebelum revisi arsitektur dan BOM ditetapkan. Jawaban pengguna menjadi dasar keputusan desain berikutnya.

## Pertanyaan 1 — Bagaimana kebutuhan proteksi baterai/back-feed?

Pilih satu:

- [x] **A. Hanya memblokir back-feed ketika output OFF.**  
  Prioritasnya adalah mencegah sumber eksternal pada VOUT mengalir balik ke sisi USB-C ketika sakelar output OFF.

- [ ] **B. Memblokir back-feed ketika output OFF dan ON.**  
  Memerlukan solusi reverse-current blocking yang memang tetap mengatur arah arus saat jalur output aktif. Back-to-back MOSFET biasa tidak otomatis memenuhi kebutuhan ini ketika kedua MOSFET ON.

- [ ] **C. Tidak perlu mendukung baterai atau sumber eksternal pada output.**  
  Perangkat hanya digunakan untuk menyuplai beban, dan penggunaan sumber eksternal pada VOUT dilarang serta diberi label/peringatan.

**Jawaban:** **A — Back-to-Back P-MOSFET Common-Source (`2× DMP6023LE-13`)**

## Pertanyaan 2 — Bagaimana perilaku current limit yang diinginkan?

Pilih satu:

- [x] **A. Overcurrent cutoff (trip dan output OFF).**  
  Ketika arus melewati ambang yang ditetapkan, output diputus dan masuk status TRIPPED_LATCHED. Ini sesuai dengan konsep Rev-A.

- [ ] **B. Constant-current regulation.**  
  Ketika beban meminta arus lebih besar daripada batas, rangkaian mempertahankan arus di sekitar nilai limit dengan menyesuaikan tegangan output. Ini memerlukan arsitektur regulasi arus yang berbeda dan lebih kompleks.

**Jawaban:** **A — Overcurrent Cutoff / e-Fuse (label UI diubah menjadi `OCP LIMIT` / `TRIP`)**

## Pertanyaan 3 — Bagaimana strategi revisi proyek?

Pilih satu:

- [x] **A. Rev-B: perbaiki desain sekarang sebelum membuat PCB pertama.**  
  Revisi arsitektur, proteksi, pemilihan komponen, dan perhitungan terlebih dahulu. Setelah disetujui, lanjut ke schematic.

- [ ] **B. Rev-A: pertahankan desain sederhana, tetapi perbaiki semua masalah keselamatan wajib.**  
  Batasi perubahan pada isu yang wajib diperbaiki, dan dokumentasikan batasan Rev-A secara eksplisit.

**Jawaban:** **A — Rev-B Pra-PCB (dokumen `01–04`, `README`, dan `design-spec` diperbarui ke Rev-B)**

---

# 11. Kesimpulan dan rekomendasi akhir

Secara konsep, proyek ini layak diteruskan. Pilihan CH224K, INA226, ESP32-C3, OLED, shunt 20 mΩ, serta prinsip output default OFF merupakan fondasi yang dapat dipertahankan sambil melakukan validasi.

Namun, saya merekomendasikan **jangan mengunci power-path Rev-A dan jangan membuat PCB final sebelum tiga keputusan utama dijawab**:
1. Kebutuhan reverse-current/back-feed.
2. Perilaku current limit.
3. Strategi revisi Rev-A atau Rev-B.

Prioritas teknis tertinggi adalah koordinasi surge, reverse-current protection, dan validasi hardware trip. Setelah itu, barulah MOSFET/buck/TVS dipilih final dan perhitungan diulang.

**Rekomendasi awal reviewer:** Rev-B sebelum PCB pertama, dengan overcurrent cutoff tetap dipertahankan, serta reverse-current protection ditentukan berdasarkan jawaban pertanyaan pertama.

Untuk keselamatan, pengujian daya harus dilakukan bertahap menggunakan sumber tegangan rendah dan pembatas arus yang sesuai, dengan pengawasan orang dewasa yang memahami keselamatan elektronika. Jangan menghubungkan baterai atau sumber eksternal ke VOUT sebelum kemampuan reverse-current protection dibuktikan. Jangan menghubungkan rangkaian ini langsung ke listrik PLN.

---

## Riwayat keputusan

| Item | Status |
|---|---|
| Review dokumen Rev-A | Selesai sebagai review awal |
| Arsitektur Rev-B | **Disetujui & Dikunci** (`1A + 2A + 3A`) |
| Pemilihan MOSFET final | **Dikunci**: `Q1, Q2 = 2× DMP6023LE-13` (`-60 V`, Back-to-Back) |
| Pemilihan buck dan TVS final | **Dikunci**: `SMBJ22A` (`V_C=35.5 V`) + `SCT2632STER` (`60 V`) |
| Validasi hardware fast-trip | Analisis timing selesai (`~0.35–0.50 ms`); uji bangku dilakukan pada prototipe |
| BOM Rev-B | Diperbarui di `02-komponen-dan-bom.md` (menunggu verifikasi stok live JLCPCB) |
| Schematic KiCad | Siap lanjut ke Phase 3 setelah verifikasi footprint & stok |

*Dokumen ini adalah catatan review dan daftar keputusan. Ini belum merupakan schematic, BOM final, atau bukti bahwa rangkaian telah lolos pengujian keselamatan.*
