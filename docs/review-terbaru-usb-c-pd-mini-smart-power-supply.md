# Review Teknis Terbaru — USB-C PD Mini Smart Power Supply
**Basis review:** empat dokumen Rev-B Pra-PCB yang diunggah pada 30 November 2026, dibandingkan dengan `README.md` yang masih berlabel Rev-A.  
**Status review:** *engineering review dokumen* — bukan persetujuan desain, bukan verifikasi skematik/PCB, dan bukan bukti bahwa perangkat aman untuk diberi daya.

---

## 1. Ringkasan eksekutif

Rev-B sudah memperbaiki beberapa hal penting dibanding Rev-A: buck converter diganti ke kelas tegangan input 60 V, MOSFET output menjadi pasangan back-to-back, tombol VOLT/OCP dipindahkan dari GPIO strapping, serta fungsi OCP diperjelas sebagai **pemutusan output (cutoff)**, bukan regulasi arus konstan.

Namun, dokumen Rev-B **belum siap dianggap final untuk masuk ke PCB**. Ada sejumlah isu prioritas tinggi yang harus diselesaikan terlebih dahulu:

1. **Pin 8 VBUS pada CH224K:** dokumen menyatakan NC, tetapi datasheet menyebut pin ini sebagai input deteksi VBUS yang memerlukan resistor seri ke VBUS eksternal. Manual memang mengizinkan NC pada konfigurasi PD-only tertentu, tetapi syaratnya DP/DM untuk protokol A-port diputus dari konektor dan disatukan di sisi CH224K. Desain Rev-B justru menyatakan DP/DM tersedia untuk fallback QC. Jadi alasan NC yang sekarang ditulis belum cocok dengan konfigurasi yang didokumentasikan.
2. **Margin tegangan INA226:** clamping SMBJ22A sebesar 35,5 V hanya menyisakan 0,5 V terhadap batas operasi bus 36 V INA226. Nilai 40 V adalah *absolute maximum*, bukan target operasi. Nilai clamping 35,5 V juga berlaku pada kondisi arus uji tertentu, bukan jaminan semua lonjakan selalu berhenti di angka itu.
3. **Klaim waktu fast-trip 0,35–0,50 ms belum terbukti:** perhitungan gate memakai Ciss yang terlalu kecil dibanding angka datasheet DMP6023LE, dan Ciss sendiri bukan model yang cukup untuk memastikan waktu switching. Untuk fungsi SOL/OCP, INA226 membandingkan ambang setelah konversi shunt; waktu konversi bus tidak boleh otomatis dijumlahkan sebagai waktu deteksi OCP.
4. **Urutan reset latch berisiko:** ketika ALERT ter-latch, firmware mungkin masih menyimpan `LOAD_EN=HIGH`. Jika latch dibersihkan sebelum `LOAD_EN` dipastikan LOW, output berpotensi aktif kembali tanpa urutan yang aman.
5. **Kegagalan INA226 belum benar-benar fail-safe:** jika sensor kehilangan daya/rusak atau jalur ALERT tidak berfungsi, sinyal ALERT open-drain tidak otomatis menjamin Q3 mati. Firmware yang mendeteksi I2C macet juga bukan pengganti proteksi hardware independen.
6. **Klaim termal MOSFET terlalu pasti:** perhitungan memakai faktor kenaikan RDS(on) dan RθJA yang belum dibuktikan untuk layout PCB aktual. Pada mode 5 V, estimasi VGS sekitar −4,18 V bahkan sedikit di bawah kondisi pengujian RDS(on) −4,5 V pada datasheet.
7. **Energi C_OUT bukan seluruh energi fault:** angka 0,22 mJ hanya energi kapasitor 1,1 µF yang dihitung. Itu tidak mencakup energi dari charger/PD source, kapasitor input, kabel, maupun kapasitor beban eksternal.
8. **BOM belum terkunci:** banyak nilai dan nomor LCSC masih “Verify”; nilai `R_FREQ` belum dicantumkan secara numerik; hitungan Extended Parts menyebut 7 jenis, tetapi tabel yang terlihat hanya mengidentifikasi 6 jenis yang berstatus Extended.
9. **README masih Rev-A:** nama komponen, angka surge, dan ringkasan firmware tidak lagi cocok dengan Rev-B.
10. **Beberapa klaim FMEA terlalu kuat:** status “Terproteksi Hardware” belum layak dipakai sebelum jalur proteksi diuji, termasuk pada kondisi sensor rusak, power-up, brown-out, dan fault berulang.

**Kesimpulan:** pertahankan Rev-B sebagai *draft engineering*; jangan mengunci skematik/PCB berdasarkan angka fast-trip, termal, dan proteksi yang sekarang. Selesaikan isu P0 di bawah, lalu lakukan review skematik dan layout secara terpisah.

---

## 2. Ruang lingkup dan batas review

### Dokumen yang dibaca

| Dokumen | Versi yang dibaca | Fokus |
|---|---|---|
| `01-tujuan-dan-arsitektur(1).md` | Rev-B Pra-PCB | Spesifikasi, blok sistem, filosofi safety, FMEA |
| `02-komponen-dan-bom(1).md` | Rev-B | Komponen, alternatif, BOM, status JLCPCB |
| `03-perhitungan-matematika(1).md` | Rev-B | Surge, buck, shunt, MOSFET, fast-trip, trace |
| `04-logika-dan-firmware(1).md` | Rev-B | CH224K, GPIO, state machine, INA226, UI |
| `README.md` | Rev-A | Urutan dokumen dan ringkasan proyek |

Review ini tidak melihat file skematik KiCad, PCB layout, file library footprint, atau hasil pengukuran prototipe. Karena itu, temuan yang bergantung pada wiring aktual, orientasi simbol, jalur arus, dan area tembaga ditandai sebagai **wajib diverifikasi pada skematik/PCB**.

### Label prioritas

- **P0 — Harus diselesaikan sebelum desain dianggap aman untuk lanjut:** berpengaruh pada proteksi, batas tegangan, atau potensi output aktif tanpa kendali.
- **P1 — Harus diselesaikan sebelum schematic/PCB dikunci:** berpengaruh pada kebenaran desain, performa, atau BOM.
- **P2 — Penyempurnaan dokumentasi/produksi:** tidak selalu mengubah arsitektur, tetapi perlu untuk konsistensi dan manufaktur.

---

## 3. Temuan P0 — prioritas tertinggi

### P0-01 — Pin 8 VBUS CH224K: alasan NC belum sesuai dengan konfigurasi Rev-B

**Yang tertulis di dokumen**
- Pin 8 CH224K dibiarkan NC karena batas absolut pin tersebut 13,5 V.
- Pada diagram arsitektur, DP/DM tetap terhubung ke konektor USB-C untuk fallback QC.

**Hasil pemeriksaan datasheet**
- Pin 8 CH224K adalah input analog untuk deteksi tegangan VBUS dan deskripsinya menyebut perlu resistor seri ke VBUS eksternal.
- Manual CH224K menyebut pin VBUS dapat NC dalam kondisi khusus saat hanya menggunakan protokol PD: DP/DM diputus dari antarmuka Type-C dan DP/DM pada sisi CH224K disatukan.
- Karena Rev-B masih mencantumkan DP/DM untuk fallback QC, kondisi khusus PD-only tersebut tidak tampak terpenuhi.
- Batas 13,5 V pada pin VBUS tetap harus dihormati; pin tidak boleh langsung menerima VBUS 20 V.

**Dampak**
- Keterangan “NC sesuai datasheet” terlalu umum dan berpotensi salah untuk konfigurasi yang dipilih.
- Fitur fallback QC dan keputusan NC pada pin 8 belum konsisten satu sama lain.

**Tindak lanjut dokumentasi**
- Putuskan apakah desain benar-benar PD-only atau tetap mendukung protokol melalui DP/DM.
- Cocokkan pilihan itu dengan rangkaian referensi CH224K yang resmi.
- Jika memakai rangkaian deteksi VBUS, nilai resistor dan batas tegangan harus diambil dari datasheet/referensi resmi serta dihitung untuk seluruh rentang VBUS; jangan menebak nilainya.
- Perbarui BOM, diagram blok, tabel pin, dan FMEA setelah keputusan dibuat.

**Status:** belum selesai — P0.

### P0-02 — SMBJ22A dan INA226: margin operasi terlalu tipis

**Angka dalam dokumen**
- SMBJ22A: `VRWM = 22 V`, `VC(max) = 35,5 V` pada arus pulsa uji yang dicantumkan.
- INA226: rentang pengukuran bus 0–36 V; absolute maximum input 40 V.
- Tabel Rev-B menyebut margin 4,5 V dengan membandingkan 35,5 V terhadap 40 V.

**Koreksi interpretasi**
- Margin terhadap batas operasi 36 V adalah **0,5 V**, bukan 4,5 V.
- Selisih 4,5 V hanya terhadap absolute maximum 40 V.
- Absolute maximum adalah batas yang tidak boleh dijadikan sasaran operasi normal atau dasar desain proteksi tanpa margin.
- Nilai clamping TVS bergantung pada arus pulsa dan kondisi uji. Pada kondisi surge lain, tegangan aktual dapat berbeda.

**Dampak**
- Klaim “INA226 aman” belum terbukti hanya dari perbandingan `35,5 V < 40 V`.
- Jika node VBUS/IN+/IN− benar-benar menerima transien mendekati 35,5 V, margin operasi INA226 sangat tipis.

**Tindak lanjut**
- Buat koordinasi surge yang mencakup sumber surge, impedansi sumber, arus TVS aktual, toleransi TVS, temperatur, serta tegangan yang muncul di setiap pin INA226.
- Verifikasi rating setiap pin yang terhubung ke node tersebut, bukan hanya rating bus secara umum.
- Pertimbangkan apakah pemilihan TVS atau strategi proteksi perlu ditinjau ulang oleh reviewer hardware berpengalaman.
- Jangan menyatakan “sangat aman” hanya berdasarkan angka clamp tipikal/maksimum pada satu kondisi uji.

**Status:** belum selesai — P0.

### P0-03 — Waktu hardware fast-trip 0,35–0,50 ms belum dapat diklaim

**Yang tertulis di dokumen**
- INA226 memakai `VSHCT=140 µs`, `VBUSCT=140 µs`, `AVG=1`.
- Dokumen menjumlahkan latensi deteksi `140–280 µs`, transisi Q3 `<1 µs`, dan pengosongan gate sekitar `150–185 µs`.
- Total yang diklaim: `~0,35–0,50 ms`.

**Temuan**
1. Untuk fungsi `SOL` (Shunt Over-Limit), INA226 mengevaluasi ambang setelah konversi shunt. `VBUSCT` tidak otomatis perlu ditambahkan ke waktu deteksi OCP berbasis shunt.
2. Konversi bus tetap relevan untuk pembaruan pengukuran tegangan/daya, tetapi bukan otomatis bagian dari jalur deteksi SOL.
3. Dokumen memakai `Ciss = 1,4 nF` per MOSFET. Datasheet DMP6023LE mencantumkan `Ciss typ ≈ 2,569 nF` per MOSFET pada kondisi uji tertentu. Dua MOSFET berarti angka total tipikal sekitar 5,138 nF, bukan 2,8 nF.
4. `Ciss` bukan kapasitor tetap yang cukup untuk membuktikan waktu switching. Kapasitansi berubah terhadap tegangan; gate charge (`Qg`, `Qgs`, `Qgd`) dan bentuk gelombang gate lebih relevan.
5. Resistor pull-up gate 22 kΩ, tegangan VGS aktual, zener clamp, transistor Q3, dan kondisi temperatur memengaruhi waktu turn-off.

**Dampak**
- Angka `0,35–0,50 ms` belum merupakan hasil pengukuran atau worst-case yang terbukti.
- Menggunakan angka itu di FMEA sebagai batas pemutusan yang pasti berpotensi memberi rasa aman palsu.

**Tindak lanjut**
- Ubah label angka menjadi **estimasi awal, belum tervalidasi**.
- Pisahkan waktu deteksi INA226, respons ALERT, respons Q3, dan waktu gate MOSFET turun ke kondisi OFF.
- Validasi bentuk gelombang pada prototipe dengan alat ukur yang sesuai dan reviewer berpengalaman; dokumentasikan kondisi tegangan, arus, temperatur, serta variasi komponen.
- Sampai ada data, jangan menyebut total trip sebagai angka terjamin.

**Status:** belum selesai — P0.

### P0-04 — Urutan clear latch dapat menyebabkan output aktif kembali

**Yang tertulis di dokumen**
- Saat `TRIPPED_LATCHED`, user menekan ON/OFF untuk clear latch INA226.
- `LOAD_EN` dikendalikan GPIO5 dan mungkin masih berada pada HIGH ketika fault terjadi.

**Risiko logika**
- ALERT hardware dapat memaksa basis Q3 turun saat fault.
- Jika firmware menghapus latch INA226 ketika `LOAD_EN` masih HIGH, jalur hardware yang sebelumnya memutus Q3 dapat kembali mengizinkan Q3 aktif.
- Karena itu, clear latch tidak boleh diperlakukan sebagai operasi terpisah dari pengamanan `LOAD_EN`.

**Tindak lanjut state machine**
- Definisikan kondisi fault sebagai output OFF yang dipertahankan.
- Pastikan firmware mencatat perintah output OFF sebelum melakukan proses clear latch.
- Setelah clear, lakukan pemeriksaan ulang sensor, tegangan, status PD, dan kondisi fault sebelum mengizinkan perintah ON baru.
- Reset latch tidak boleh otomatis berarti output ON.
- Tambahkan pengujian untuk tombol ditekan berulang, tombol ditekan saat boot, dan fault yang belum hilang.

**Status:** belum selesai — P0.

### P0-05 — Kegagalan INA226 tidak otomatis membuat jalur output OFF

**Yang tertulis di dokumen**
- Jika INA226 gagal saat boot atau I2C NACK/macat saat OUTPUT_ON, firmware wajib mengatur `LOAD_EN=LOW`.
- FMEA menyebut hardware ALERT dapat memutus Q3 tanpa CPU.

**Masalah**
- Jalur ALERT hanya dapat bekerja jika INA226 dan koneksi ALERT berfungsi sebagaimana mestinya.
- Jika sensor kehilangan suplai, rusak, jalur ALERT putus, atau output open-drain tidak lagi menarik sinyal ke keadaan fault, firmware menjadi satu-satunya mekanisme yang disebutkan.
- Deteksi I2C macet oleh firmware dapat terlambat atau gagal jika MCU juga hang.
- Karena itu, “hardware fast-trip” dari INA226 tidak sama dengan proteksi independen terhadap kegagalan sensor itu sendiri.

**Tindak lanjut**
- Nyatakan batas proteksi INA226 secara eksplisit di FMEA.
- Minta review apakah diperlukan proteksi arus analog/hardware independen yang tidak bergantung pada sensor I2C.
- Tentukan perilaku saat INA226 tidak terdeteksi, ALERT stuck-high, ALERT stuck-low, kabel/jalur ALERT terbuka, dan sensor kehilangan daya.
- Jangan menyatakan kondisi tersebut “Terproteksi Hardware” sebelum jalur kegagalan diuji dan dianalisis.

**Status:** belum selesai — P0.

### P0-06 — Energi fault tidak hanya berasal dari C_OUT 1,1 µF

**Yang tertulis di dokumen**
- `C_OUT = 1,1 µF` pada 20 V menghasilkan energi `0,22 mJ`.
- Angka ini digunakan sebagai bagian argumen bahwa energi saat short kecil.

**Koreksi**
- Perhitungan `E = ½CV² = 0,22 mJ` benar untuk kapasitor 1,1 µF pada 20 V.
- Namun angka tersebut hanya mencakup kapasitor yang dihitung.
- Energi yang tersedia saat fault juga dapat berasal dari sumber USB-C PD, kapasitor input, kabel, kapasitor pada beban eksternal, dan elemen lain pada jalur daya.
- Energi yang dihantarkan sumber selama waktu trip tidak dapat diabaikan hanya karena C_OUT kecil.

**Tindak lanjut**
- Ubah kalimat menjadi “energi pada kapasitor lokal yang dihitung”, bukan “energi fault total”.
- FMEA perlu menyebut sumber energi lain dan batas analisis.
- Klaim bahwa short telah aman tidak boleh disimpulkan dari angka C_OUT saja.

**Status:** belum selesai — P0.

### P0-07 — Batas penggunaan sumber eksternal pada VOUT harus tegas

**Yang tertulis di dokumen**
- Back-to-back P-MOSFET memblokir arus balik ketika output OFF atau USB-C dicabut.
- Saat OUTPUT_ON, MOSFET yang aktif menghantarkan dua arah.
- Rev-B melarang sumber eksternal lebih tinggi terhubung ketika OUTPUT_ON dan mengandalkan label peringatan.

**Penilaian**
- Secara konsep, pasangan MOSFET back-to-back dapat memblokir jalur body-diode ketika OFF jika orientasi dan wiring benar.
- Ketika kedua kanal MOSFET ON, jalur daya tidak otomatis menjadi pemblokir arus balik.
- Label peringatan adalah kontrol administratif, bukan proteksi listrik.

**Tindak lanjut**
- Pilihan arsitektur harus ditulis jelas: apakah sumber eksternal pada VOUT dilarang dalam semua keadaan, atau desain harus mampu menanganinya.
- Jika tetap dilarang, peringatan harus muncul pada dokumen, label perangkat, dan instruksi penggunaan.
- Jika perangkat harus tahan terhadap salah sambung, arsitektur proteksi perlu ditinjau ulang; jangan menganggap back-to-back MOSFET yang ON tetap memblokir arus balik.

**Status:** batasan desain harus dikonfirmasi — P0.

---

## 4. Temuan P1 — wajib dibereskan sebelum schematic/PCB dikunci

### P1-01 — Perhitungan gate MOSFET perlu diperbarui

- Datasheet DMP6023LE mencantumkan `Ciss typ ≈ 2,569 pF` dan gate charge tipikal `Qg ≈ 26,5 nC` pada VGS 4,5 V; pada VGS 10 V, `Qg ≈ 53,1 nC`.
- Estimasi lama memakai 1,4 nF per MOSFET, sehingga konstanta waktu RC gate kemungkinan terlalu optimistis.
- Perhitungan `R × Ciss` hanya pendekatan awal, bukan model switching lengkap.
- Gunakan karakteristik gate charge dan validasi waktu gate pada rangkaian aktual.
- Pastikan tegangan VGS tetap berada dalam batas absolut ±20 V pada seluruh kondisi, termasuk transien.

**Status:** revisi perhitungan dan validasi.

### P1-02 — Kondisi MOSFET pada mode 5 V belum memenuhi kondisi RDS(on) datasheet

Dokumen memperkirakan `|VGS| ≈ 4,18 V` pada input 4,75 V. Namun angka RDS(on) maksimum 35 mΩ yang dipakai berasal dari kondisi uji `VGS = −4,5 V`. Nilai −4,18 V berada di bawah tegangan uji tersebut.

Dampaknya:
- RDS(on) pada kondisi aktual tidak boleh langsung diasumsikan sama dengan nilai maksimum pada −4,5 V.
- Drop tegangan dan disipasi pada 3 A mungkin lebih tinggi daripada estimasi.
- Evaluasi harus memakai kurva/karakteristik datasheet yang sesuai atau komponen dengan margin gate-drive lebih baik.

**Status:** belum tervalidasi.

### P1-03 — Estimasi termal MOSFET belum mewakili PCB aktual

- Perhitungan menggunakan faktor kenaikan RDS(on) sekitar 1,35× pada 85 °C.
- Datasheet memberikan kondisi termal tertentu untuk RθJA, termasuk konfigurasi papan uji dan area tembaga tertentu.
- PCB proyek 85 × 54 mm dua layer belum memiliki layout tembaga aktual; karena itu angka kenaikan temperatur junction tidak bisa dianggap pasti.
- Dua MOSFET masing-masing diperkirakan membuang sekitar 0,34–0,42 W pada kondisi yang dihitung. Totalnya sekitar 0,68–0,85 W untuk pasangan, sebelum memperhitungkan kondisi aktual.

**Tindak lanjut**
- Tampilkan perhitungan sebagai estimasi dengan asumsi tertulis.
- Evaluasi copper area, jarak antar komponen, suhu sekitar, airflow, dan jalur arus.
- Jangan menyatakan ΔT junction tertentu sebagai hasil final sebelum ada layout dan validasi termal.

### P1-04 — Buck SCT2632STER: nilai R_FREQ belum ditulis

Dokumen menyebut switching frequency 500 kHz, tetapi BOM hanya menulis “sesuai datasheet”. Referensi komponen yang ditemukan menyatakan 500 kHz menggunakan `RRT = 200 kΩ (1%)`.

**Tindak lanjut**
- Cocokkan nilai resistor dengan datasheet resmi untuk varian komponen yang benar.
- Cantumkan nilai numerik, toleransi, footprint, dan nomor LCSC di BOM.
- Pastikan pin RT/CLK, SS, EN, BOOT, SW, FB, dan thermal pad sesuai pinout package ESOP-8 yang dipakai.

**Status:** BOM belum lengkap.

### P1-05 — Power budget buck harus memakai kapasitor efektif dan kondisi input terburuk

Dokumen menghitung output 3,273 V dari divider 68 kΩ/22 kΩ dengan VFB 0,8 V. Secara aritmetika hasilnya benar.

Hal yang belum dibuktikan:
- Kapasitor MLCC 10 µF/50 V dan 22 µF/16 V dapat mengalami penurunan kapasitansi akibat DC bias.
- Kapasitansi efektif pada tegangan kerja harus diperiksa dari kurva pabrikan, bukan hanya nilai nominal.
- Input minimum 4,75 V hanya 0,25 V di atas batas operasi minimum buck 4,5 V; perlu margin terhadap sag, drop jalur, dan toleransi.
- Nilai induktor 10 µH harus cocok dengan arus saturasi, RMS, DCR, temperatur, serta frekuensi aktual.
- Perhitungan ripple yang ditulis perlu menyatakan asumsi beban rail 3V3 dan kondisi input yang menghasilkan ripple maksimum.

**Status:** perlu verifikasi datasheet komponen pasif dan worst-case.

### P1-06 — Power budget ESP32-C3 perlu memasukkan puncak dan kondisi radio

Dokumen memperkirakan sekitar 70 mA rata-rata dan 380 mA peak untuk rail 3V3. Angka tersebut harus diperlakukan sebagai asumsi, bukan jaminan.

Periksa:
- puncak arus modul saat radio aktif;
- beban OLED dan pull-up;
- kapasitas output buck pada temperatur dan input minimum;
- decoupling dekat pin suplai modul;
- respons saat Wi-Fi/BLE aktif bersamaan dengan switching buck.

### P1-07 — INA226: register dan ambang OCP

**Bagian yang tampak konsisten**
- `R_SHUNT = 20 mΩ`.
- `Current_LSB = 0,125 mA/bit`.
- `CAL = 0x0800` konsisten dengan rumus kalibrasi INA226.
- `Power_LSB = 3,125 mW/bit`.
- Untuk 150 mA, tegangan shunt 3 mV dan Alert Limit `3 mV / 2,5 µV = 1200 (0x04B0)`.
- `Mask/Enable = 0x8001` sesuai maksud mengaktifkan Shunt Over-Limit dan latch enable.
- `0x4007` mempertahankan bit reserved D14 bernilai 1, AVG=1, VBUSCT=140 µs, VSHCT=140 µs, dan mode continuous. Jangan mengubah bit reserved secara sembarang.

**Yang masih perlu diperjelas**
- Tulis nilai Alert Limit untuk seluruh pilihan OCP, bukan hanya contoh 150 mA.
- Pastikan ambang dibulatkan dengan cara yang konsisten dan memperhitungkan toleransi shunt, offset sensor, noise, dan variasi temperatur.
- 3 A pada shunt 20 mΩ menghasilkan 60 mV; ini masih di bawah full-scale shunt INA226 ±81,92 mV.
- Akurasi trip aktual tidak sama dengan resolusi register; jangan menafsirkan 0,125 mA/bit sebagai akurasi trip 0,125 mA.

**Nilai matematis awal Alert Limit (asumsi shunt tepat 20 mΩ):**

| OCP | Tegangan shunt | Alert Limit (hitungan) |
|---:|---:|---:|
| 100 mA | 2 mV | 800 |
| 150 mA | 3 mV | 1.200 |
| 250 mA | 5 mV | 2.000 |
| 500 mA | 10 mV | 4.000 |
| 1,0 A | 20 mV | 8.000 |
| 1,5 A | 30 mV | 12.000 |
| 2,0 A | 40 mV | 16.000 |
| 3,0 A | 60 mV | 24.000 |

Nilai tabel ini adalah hasil aritmetika ideal, bukan rekomendasi final ambang tanpa toleransi dan validasi.

### P1-08 — Validasi VBUS ±10% terlalu longgar untuk dijadikan satu-satunya kriteria

Firmware menunggu PG LOW lalu memeriksa V_BUS dalam toleransi ±10%. Untuk profil 20 V, rentang itu dapat berarti 18–22 V.

**Tindak lanjut**
- Tentukan rentang valid per profil berdasarkan spesifikasi sumber PD, akurasi pengukuran, dan toleransi sistem.
- Output tetap OFF bila hasil pengukuran tidak valid, sensor tidak stabil, atau PG tidak sesuai.
- Jangan menyebut fallback 5 V berhasil sebelum firmware benar-benar meminta/menetapkan profil 5 V dan memverifikasi tegangan aktual.

### P1-09 — GPIO20/GPIO21 bukan pin strapping, tetapi punya fungsi UART0

Pemindahan tombol VOLT/OCP dari GPIO2/GPIO8 memperbaiki isu strapping yang sebelumnya ada. Namun GPIO20/GPIO21 pada ESP32-C3 juga berkaitan dengan UART0 RX/TX pada konfigurasi umum.

**Tindak lanjut**
- Pastikan penggunaan UART0 untuk console/log tidak diperlukan bersamaan dengan tombol.
- Pastikan GPIO20/21 benar-benar tersedia pada varian modul dan footprint yang dipilih.
- Uji boot, reset, flashing, dan operasi tombol pada perangkat nyata.
- GPIO9 tetap merupakan pin strapping BOOT; tombol ON/OFF yang menahannya LOW ketika reset dapat memengaruhi mode boot/download. Risiko ini sudah disebut di dokumen, tetapi perlu dipertahankan dalam FMEA dan diuji.

### P1-10 — USB-C PD 45–100 W tidak menjamin 20 V/3 A

Target alat adalah maksimum 3 A, sehingga daya keluaran teoritis:
- 5 V × 3 A = 15 W
- 9 V × 3 A = 27 W
- 12 V × 3 A = 36 W
- 15 V × 3 A = 45 W
- 20 V × 3 A = 60 W

Charger 45 W dapat saja menawarkan profil 20 V dengan arus 2,25 A, bukan 3 A. Arus yang tersedia bergantung pada kontrak PD charger dan kemampuan kabel. Kabel USB-C 3 A dan kabel 5 A ber-e-marker juga tidak boleh dianggap setara.

**Tindak lanjut**
- Ubah klaim “charger 45–100 W” menjadi keterangan bahwa profil dan arus aktual bergantung pada charger dan kabel.
- Jelaskan bahwa 20 V/3 A memerlukan sumber yang benar-benar menyediakan kontrak tersebut.
- Jangan menyebut 60 W sebagai kemampuan yang selalu tersedia dari semua charger 45–100 W.

### P1-11 — Dioda SS34 belum cukup dijelaskan sebagai proteksi semua beban induktif

Dokumen menyebut SS34 dipasang reverse-biased melintang VOUT–GND untuk menangani beban induktif.

**Tindak lanjut**
- Cantumkan orientasi anoda/katoda secara eksplisit pada skematik.
- Pastikan rating tegangan, arus, surge, temperatur, dan energi transien cocok dengan skenario beban.
- Jangan mengklaim dioda tersebut melindungi semua jenis transien positif maupun negatif pada semua beban.
- Evaluasi kebutuhan proteksi tambahan berdasarkan jenis beban yang memang diizinkan.

### P1-12 — Shunt dan layout Kelvin

Perhitungan ideal:
- `Vshunt = 3 A × 20 mΩ = 60 mV`.
- `Pshunt = 3² × 20 mΩ = 0,18 W`.

Secara aritmetika benar. Namun:
- rating 1 W tidak menghilangkan kebutuhan derating temperatur;
- toleransi 1% dan temperature coefficient memengaruhi ambang arus;
- jalur sense harus benar-benar Kelvin dari pad shunt, bukan mengambil tegangan dari jalur arus yang panjang;
- lebar trace, via, konektor, dan copper pour perlu dinilai sebagai satu jalur arus.

### P1-13 — Lebar trace 2 mm bukan jaminan otomatis untuk 3 A

Dokumen menyebut minimal sekitar 1,3 mm menurut IPC-2152 dan target ≥2 mm. Angka lebar trace tidak bisa diputuskan hanya dari arus tanpa mempertimbangkan ketebalan tembaga, lapisan luar/dalam, kenaikan temperatur yang diizinkan, panjang jalur, via, neck-down, pad komponen, dan kondisi pendinginan.

**Tindak lanjut**
- Perlakukan 2 mm sebagai target awal, bukan hasil verifikasi.
- Evaluasi seluruh jalur arus dari konektor input hingga terminal output, termasuk pad dan via.
- Pastikan konektor, terminal, shunt, MOSFET, dan jalur tembaga memiliki rating yang sesuai.

### P1-14 — Orientasi dan koneksi MOSFET back-to-back harus diperiksa pada simbol dan footprint

Konsep common-source dapat memblokir arus melalui body diode saat OFF bila orientasi kedua MOSFET benar. Tetapi kesalahan pinout SOT-223, orientasi drain/source, atau footprint dapat membatalkan fungsi tersebut.

**Tindak lanjut**
- Cocokkan pinout resmi DMP6023LE-13 dengan simbol dan footprint KiCad.
- Verifikasi pad/tab, pin Drain, Source, Gate, dan jalur COMMON_S.
- Periksa netlist dan jalur aktual; jangan hanya mengandalkan gambar blok.
- Uji keadaan OFF dan ON secara terpisah dalam prosedur validasi yang diawasi ahli.

### P1-15 — GPIO dan interlock firmware belum mendefinisikan semua keadaan gagal

State machine saat ini cukup baik sebagai kerangka, tetapi perlu menambahkan keadaan dan transisi untuk:
- INA226 tidak terdeteksi saat boot;
- I2C NACK atau bus macet saat output OFF;
- I2C NACK atau bus macet saat output ON;
- PG tidak pernah LOW;
- VBUS tidak sesuai profil;
- ALERT aktif ketika user meminta ON;
- ALERT tetap aktif setelah kondisi fault hilang;
- reset/brown-out MCU saat output ON;
- tombol ditekan selama PD_NEGOTIATING;
- kegagalan komunikasi OLED (yang seharusnya tidak boleh menghambat proteksi).

Tentukan kondisi default output OFF untuk semua kegagalan. Clear fault tidak boleh otomatis menyalakan output.

### P1-16 — Pin ALERT dan jalur BAT54 perlu diperiksa secara listrik

Dokumen menyebut ALERT open-drain, pull-up 10 kΩ, dan BAT54 yang menghubungkan ALERT ke basis Q3. Secara konsep, ALERT aktif dapat mengalihkan arus basis dan mematikan Q3.

Namun skematik harus memastikan:
- polaritas ALERT sesuai konfigurasi INA226;
- orientasi anoda/katoda BAT54 benar;
- tegangan dan arus basis Q3 sesuai;
- pull-up ALERT terhubung ke rail yang benar;
- kondisi sensor tidak bertenaga atau jalur ALERT putus dianalisis;
- firmware tidak menghapus latch ketika LOAD_EN masih aktif.

### P1-17 — Tegangan CH224K VDD dan resistor dropper perlu dibuktikan untuk seluruh kondisi

Perhitungan 20 V, 1,02 kΩ menghasilkan arus sekitar 16,4 mA dan disipasi sekitar 0,137 W per resistor bila node VDD memang dijaga sekitar 3,3 V. Perhitungan aritmetika tersebut benar berdasarkan asumsi itu.

Yang belum dibuktikan:
- karakteristik internal VDD CH224K;
- kebutuhan arus aktual chip pada seluruh mode;
- toleransi resistor dan rating tegangan kerja masing-masing resistor;
- perilaku saat VBUS berubah dari 5 V ke 20 V;
- tegangan VDD saat startup dan saat PD renegotiation.

Jangan menganggap hitungan resistor saja sudah membuktikan suplai CH224K stabil.

---

## 5. Temuan P2 — BOM, manufaktur, dan dokumentasi

### P2-01 — README masih Rev-A dan harus diselaraskan

README saat ini masih menyebut:
- Rev-A;
- SMBJ24A;
- SY8303AIC;
- AO4407A;
- rincian perhitungan dan firmware lama.

Sementara empat dokumen utama yang baru diunggah sudah Rev-B dan menggunakan:
- SMBJ22A;
- SCT2632STER;
- 2× DMP6023LE-13;
- GPIO20/GPIO21 untuk VOLT/OCP;
- OCP sebagai cutoff;
- konfigurasi INA226 dan estimasi fast-trip Rev-B.

README perlu diperbarui agar tidak mengarahkan pembaca ke spesifikasi lama.

### P2-02 — Jumlah Extended Parts tidak konsisten

Di tabel BOM, item yang ditandai Extended adalah:
1. CH224K
2. SCT2632STER
3. INA226AIDGSR
4. ESP32-C3-MINI-1-N4
5. DMP6023LE-13
6. Shunt 20 mΩ 2512 (statusnya masih perlu diverifikasi)

Namun ringkasan menyebut **7 jenis Extended**. Dari daftar yang tertulis, baru ada enam jenis yang dapat diidentifikasi; shunt pun belum memiliki nomor LCSC dan tier yang terverifikasi.

**Tindak lanjut:** hitung ulang berdasarkan nomor part unik yang benar-benar akan dipesan, bukan jumlah designator. Q1 dan Q2 memakai satu jenis part yang sama, sehingga dihitung satu jenis part unik.

### P2-03 — BOM belum dapat disebut Locked BOM

Dokumen sendiri menyatakan database JLCPCB lokal kosong dan banyak item masih “Verify LCSC”, “Verify Basic”, atau “Verify Extended”.

Item yang belum final antara lain:
- shunt 20 mΩ 2512;
- TVS SMBJ22A;
- SS34 dan BZT52C10;
- BAT54;
- induktor 10 µH;
- R_FREQ;
- resistor feedback dan gate;
- kapasitor input/output;
- tombol;
- konektor USB-C dan terminal.

**Tindak lanjut:** gunakan istilah “Draft BOM / Preliminary BOM” sampai nomor part, datasheet, footprint, status stok, tier, dan kecocokan assembly benar-benar diverifikasi.

### P2-04 — Verifikasi footprint dan package

Periksa kecocokan berikut pada library CAD:
- CH224K ESSOP-10 dan exposed pad;
- SCT2632STER ESOP-8 dengan thermal pad;
- INA226AIDGSR VSSOP-10;
- DMP6023LE-13 SOT-223;
- ESP32-C3-MINI-1-N4 termasuk area antena;
- USB-C receptacle 16-pin right-angle;
- shunt 2512;
- konektor terminal dan header OLED.

Nama package yang mirip tidak menjamin ukuran, pin numbering, atau posisi pad sama.

### P2-05 — Konektor USB-C dan debug perlu aturan layout

BOM menyebut konektor USB-C 16-pin dan header debug Native USB Serial/JTAG. Skematik/PCB perlu memeriksa:
- pinout konektor USB-C dan orientasi flip;
- jalur CC1/CC2;
- jalur DP/DM jika memang mendukung protokol terkait;
- jalur USB D+/D− untuk debug;
- ground/shield;
- kebutuhan proteksi ESD;
- keep-out antena ESP32-C3;
- jalur daya dan ground berarus tinggi.

### P2-06 — Klaim “semua komponen SMD di Top” perlu pengecualian yang jelas

Dokumen juga mencantumkan OLED header, output terminal, dan debug header THT/hand-solder. Perjelas apakah spesifikasi “semua komponen SMD di Top” hanya berlaku untuk komponen utama, sementara konektor/header tertentu THT.

### P2-07 — FMEA perlu membedakan mitigasi, deteksi, dan hasil verifikasi

Status seperti “Terproteksi Hardware” atau “Terproteksi Firmware” sebaiknya tidak diberikan hanya karena blok proteksi digambar. Gunakan status yang lebih akurat:
- **Direncanakan:** konsep mitigasi sudah ada;
- **Belum diverifikasi:** skematik/layout belum ditinjau atau belum diuji;
- **Terverifikasi analitis:** perhitungan dan datasheet sudah dicocokkan;
- **Terverifikasi pengujian:** hasil uji terdokumentasi pada kondisi yang dinyatakan.

---

## 6. Pemeriksaan aritmetika yang tampak benar — dengan batas asumsi

Bagian ini sengaja memisahkan hitungan yang secara matematis konsisten dari validasi desain secara keseluruhan.

| Topik | Hasil hitung dari dokumen | Catatan |
|---|---:|---|
| Divider buck 68 kΩ / 22 kΩ, VFB 0,8 V | 3,273 V | Aritmetika benar; toleransi resistor dan karakteristik IC tetap perlu diperiksa |
| Shunt 20 mΩ pada 3 A | 60 mV | Benar |
| Daya shunt 20 mΩ pada 3 A | 0,18 W | Benar secara ideal; tetap perlu derating |
| INA226 CAL dengan Current_LSB 0,125 mA/bit | 2048 / 0x0800 | Konsisten dengan rumus INA226 |
| Power_LSB | 3,125 mW/bit | Konsisten |
| Alert Limit 150 mA | 1200 / 0x04B0 | Benar secara ideal |
| Energi kapasitor 1,1 µF pada 20 V | 0,22 mJ | Benar hanya untuk kapasitor 1,1 µF tersebut |
| Daya pada setiap resistor 510 Ω pada asumsi 20 V, VDD 3,3 V | sekitar 0,137 W | Benar berdasarkan asumsi tegangan node tersebut |

Hitungan yang benar tidak otomatis membuktikan komponen, topologi, layout, atau sistem aman.

---

## 7. Rekomendasi urutan penyelesaian

Urutan ini adalah daftar pekerjaan dokumentasi dan review, bukan instruksi untuk melakukan pengujian daya sendiri.

### Tahap A — Selesaikan keputusan arsitektur
- [ ] Putuskan PD-only atau PD + fallback protokol DP/DM.
- [ ] Selesaikan keputusan pin 8 VBUS CH224K berdasarkan manual resmi.
- [ ] Tetapkan batas penggunaan VOUT terhadap sumber eksternal ketika output ON.
- [ ] Tetapkan apakah proteksi arus harus tetap bekerja saat INA226 gagal.

### Tahap B — Revisi analisis proteksi
- [ ] Revisi koordinasi surge SMBJ22A terhadap batas operasi INA226.
- [ ] Revisi perhitungan gate DMP6023LE dengan gate charge, bukan Ciss saja.
- [ ] Hapus klaim total fast-trip sebagai angka terjamin sampai tervalidasi.
- [ ] Revisi FMEA untuk kegagalan sensor, ALERT, MCU, dan urutan clear latch.
- [ ] Pisahkan energi C_OUT dari energi fault total.

### Tahap C — Lengkapi komponen dan perhitungan
- [ ] Isi nilai R_FREQ secara numerik dan cocokkan dengan datasheet.
- [ ] Verifikasi induktor, kapasitor efektif, resistor, TVS, dioda, dan shunt.
- [ ] Verifikasi pinout/footprint semua IC, MOSFET, konektor, dan modul.
- [ ] Hitung ulang status Basic/Extended berdasarkan part unik.
- [ ] Ganti label Locked BOM menjadi Draft BOM sampai verifikasi selesai.

### Tahap D — Selaraskan firmware dan README
- [ ] Tambahkan urutan clear latch yang tidak bisa menyalakan output secara tidak sengaja.
- [ ] Definisikan state sensor fault, PD fail, ALERT fault, dan reset/brown-out.
- [ ] Evaluasi GPIO20/21 sebagai UART0 dan GPIO9 sebagai strapping pin.
- [ ] Perbarui README ke Rev-B.
- [ ] Pastikan seluruh dokumen memakai angka dan nama komponen yang sama.

### Tahap E — Review independen sebelum PCB
- [ ] Review skematik lengkap oleh orang yang memahami desain power electronics dan USB-C PD.
- [ ] Review layout arus tinggi, thermal, ground, Kelvin sense, antenna keep-out, dan USB routing.
- [ ] Review seluruh kondisi fault dan prosedur validasi oleh pembimbing/teknisi yang kompeten.
- [ ] Jangan menganggap perangkat siap dipakai hanya karena simulasi atau hitungan awal cocok.

---

## 8. Daftar ketidakkonsistenan lintas dokumen

| Topik | Dokumen terkait | Ketidakkonsistenan / masalah |
|---|---|---|
| Revisi proyek | README vs 01–04 | README masih Rev-A sedangkan empat dokumen utama Rev-B |
| CH224K pin 8 | 01, 02, 03 | Disebut NC karena batas 13,5 V, tetapi DP/DM masih disiapkan untuk fallback; syarat PD-only untuk NC belum dipenuhi |
| Surge INA226 | 01, 02, 03 | Margin 4,5 V dihitung terhadap absolute max 40 V, padahal operating bus range 36 V |
| Fast-trip | 01, 03, 04 | Klaim 0,35–0,50 ms belum dibuktikan; estimasi gate memakai Ciss yang salah/terlalu kecil |
| Clear latch | 01, 04 | Belum dijelaskan bahwa LOAD_EN harus tetap OFF saat latch dibersihkan |
| Sensor fault | 01, 04 | I2C error disebut mematikan output, tetapi kegagalan sensor/ALERT sendiri belum dijamin fail-safe |
| Back-feed | 01, 03 | Proteksi hanya dinyatakan saat OFF; saat ON arus dapat mengalir dua arah |
| GPIO | 04 | GPIO20/21 disebut non-strapping tetapi perlu cek konflik UART0; GPIO9 tetap strapping |
| Buck | 02, 03 | R_FREQ disebut 500 kHz tetapi nilai resistor tidak dicantumkan |
| BOM | 02 | Ringkasan 7 Extended parts tidak cocok dengan enam jenis yang tampak pada tabel |
| C_OUT | 01, 03 | Energi 0,22 mJ hanya energi kapasitor lokal, bukan energi fault keseluruhan |
| OCP | 01, 04 | Sudah benar disebut cutoff, tetapi perlu ditegaskan bukan current regulation |
| Daya sumber | 01 | Charger 45–100 W tidak selalu menyediakan 20 V/3 A |
| FMEA | 01 | Beberapa status “Terproteksi Hardware” terlalu final sebelum validasi |

---

## 9. Kesimpulan akhir reviewer

**Hal yang sudah membaik di Rev-B**
- Pemilihan buck 60 V memberi margin tegangan lebih baik daripada opsi 28–40 V yang sebelumnya dipertimbangkan.
- Penggunaan dua MOSFET back-to-back merupakan arah topologi yang masuk akal untuk pemblokiran body-diode saat OFF, dengan syarat orientasi dan wiring benar.
- Tombol VOLT/OCP tidak lagi ditempatkan pada GPIO2/GPIO8.
- Definisi OCP sebagai cutoff, bukan constant-current, sudah lebih jujur terhadap fungsi rangkaian.
- Dokumen sudah lebih terstruktur dan memuat analisis kuantitatif yang dapat ditinjau.

**Hal yang belum boleh dianggap selesai**
- Konfigurasi CH224K pin 8 dan dukungan DP/DM;
- margin surge terhadap INA226;
- angka waktu fast-trip;
- urutan clear latch;
- kegagalan INA226/ALERT;
- estimasi termal MOSFET;
- energi fault keseluruhan;
- validasi footprint dan BOM;
- konsistensi README.

**Keputusan review:** `REV-B — NEEDS REVISION BEFORE SCHEMATIC/PCB FREEZE`.

Ini bukan berarti proyek harus dibatalkan atau seluruh arsitektur harus diganti. Artinya, beberapa klaim proteksi dan beberapa detail komponen perlu dibuktikan dahulu agar dokumen tidak menyatakan lebih dari yang benar-benar didukung oleh datasheet dan bukti pengujian.

---

## 10. Referensi datasheet dan sumber pemeriksaan

Sumber eksternal berikut dipakai untuk memeriksa karakteristik komponen. Dokumen pabrikan tetap menjadi rujukan utama; bila ada perbedaan antara salinan mirror/terjemahan dan dokumen resmi terbaru, gunakan dokumen resmi pabrikan.

1. **WCH CH224 Manual** — pin CH224K, fungsi pin 8 VBUS, syarat NC pada mode PD-only, dan skema referensi.  
   https://components101.com/sites/default/files/component_datasheet/WCH_CH224K_ENG.pdf
2. **Texas Instruments INA226 Datasheet** — operating bus range 0–36 V, absolute maximum, waktu konversi, mode continuous, ALERT, latch, dan register.  
   https://www.ti.com/lit/ds/symlink/ina226.pdf
3. **Diodes Incorporated DMP6023LE Datasheet** — VDS, VGS, RDS(on), Ciss, gate charge, serta kondisi pengukuran termal.  
   https://www.diodes.com/datasheet/download/DMP6023LE.pdf
4. **SCT2632STER parameter reference** — input range, VFB, RT/CLK, dan frekuensi. Verifikasi ulang dengan datasheet pabrikan SCT untuk revisi/varian yang benar sebelum finalisasi.  
   https://wiki.adom.inc/adom/sct2632ster/files/README.md

---

## Catatan keselamatan

Dokumen ini adalah review dokumentasi teknik untuk perangkat power electronics. Review ini tidak membuktikan bahwa rangkaian aman untuk dirakit, disentuh, atau diuji. Tegangan/arus dan energi yang terlibat dapat menyebabkan panas, kerusakan komponen, kebakaran, atau cedera. Pemeriksaan skematik, pembuatan prototipe, dan pengujian daya harus ditangani dengan pengawasan langsung orang dewasa/teknisi yang kompeten, menggunakan prosedur dan peralatan yang sesuai. Jangan melakukan pengujian langsung ke sumber listrik PLN atau melakukan uji short-circuit sendiri.
