# USB-C PD Mini Smart Power Supply + Current Monitor (Rev-B.1)

## 1. Ini Project Apa?
Project ini adalah **Bench Power Supply Mini Pintar** seukuran kartu nama (**~85 × 54 mm**) yang mengubah **charger HP/laptop USB-C Power Delivery (PD)** biasa menjadi sumber daya laboratorium elektronik yang aman, terukur, dan bisa diatur.

Alih-alih membeli *bench power supply* besar yang mahal dan berat, cukup colok charger USB-C PD (45 W / 65 W / 100 W) atau powerbank PD ke board ini, maka Anda langsung punya sumber tegangan **5 V / 9 V / 12 V / 15 V / 20 V** lengkap dengan **layar OLED pemantau arus & daya** serta **sekring elektronik otomatis (e-Fuse)**.

---

## 2. Tujuannya Buat Apa?
1. **Safe Bring-Up PCB Baru (Anti-Meledak!)**:
   - Saat pertama kali menyalakan board PCB yang baru disolder (seperti board *ESP32-S3 Industrial Edge Node*), kita tidak boleh langsung menyambungkannya ke adaptor 24 V berarus besar tanpa pembatas arus.
   - Dengan mengatur batas arus di alat ini (misal **150 mA** pada **12 V**), jika ada jalur *short* di PCB baru tersebut, alat ini langsung **memutus output otomatis dalam hitungan milidetik** sebelum komponen di PCB Anda terbakar.
2. **Alat Ukur Konsumsi Daya Real-Time**:
   - Memantau berapa mA arus yang ditarik rangkaian saat *idle*, saat Wi-Fi aktif, saat *deep sleep*, atau saat menyalakan relay/motor.
3. **Media Belajar Desain PCB Modern (Murah & Praktis)**:
   - Melatih skill baru di KiCad: protokol **USB-C Power Delivery (`CH224K`)**, **high-side current sensing (`INA226`)**, **MOSFET load switch**, dan desain **JLCPCB Basic-Part-First** agar biaya cetak + PCBA sangat terjangkau.

---

## 3. Fungsi Utama & Fitur Board

| Fitur | Penjelasan |
| :--- | :--- |
| **Pemilih Tegangan USB-C PD** | Meminta tegangan **5 V, 9 V, 12 V, 15 V, atau 20 V** dari charger USB-C PD menggunakan IC `CH224K` yang dikendalikan MCU. |
| **Monitor Tegangan, Arus, & Daya** | Membaca tegangan output (`V`), arus (`mA` / `A`), dan daya (`W`) secara real-time melalui sensor presisi `INA226` (shunt `20 mΩ`). |
| **e-Fuse (Auto Cut-Off Overcurrent)** | Pengguna bisa mengatur batas arus maksimal (mis. `100 mA`, `250 mA`, `500 mA`, `1 A`, `2 A`, `3 A`). Jika arus melewati batas, P-MOSFET langsung memutus output dan layar memberi peringatan **`TRIP / OVERCURRENT`**. |
| **Tombol Output ON / OFF** | Output selalu **OFF secara default** saat pertama kali dicolok — baru menyala setelah Anda memilih tegangan/limit dan menekan tombol **ON**. |
| **Layar OLED 0.96" I2C** | Menampilkan tegangan target, tegangan aktual, arus real-time, daya (Watt), status `ON / OFF / TRIP`, dan batas arus saat ini. |
| **Proteksi Tambahan** | TVS `SMBJ22A` (`V_RWM = 22 V`) di input untuk menahan lonjakan saat perpindahan tegangan PD, serta dioda flyback `SS34` di terminal output. Proteksi ESD khusus belum ada (lihat temuan P2-B di [docs/07](07-audit-ulang-pasca-perbaikan.md)). |

---

## 4. Contoh Penggunaan Nyata
1. **Testing Awal Board Baru**: Set tegangan `12 V` + limit arus `150 mA` → sambungkan kabel ke terminal output → tekan **ON** → pantau arus di layar OLED. Jika arus normal (~30–80 mA) dan tegangan stabil, baru naikkan limit.
2. **Menyalakan Perangkat 12 V / 24 V di Meja Kerja Tanpa Adaptor Besar**: Menguji relay 12 V, strip LED, kipas 12 V, motor DC kecil, atau router menggunakan powerbank USB-C PD saat bekerja di lapangan.
3. **Profiling Baterai / IoT Low-Power**: Mengukur konsumsi arus proyek ESP32/sensor untuk mengetahui apakah mode *sleep* firmware sudah hemat daya.

---

## 5. Cara Penggunaannya (Alur Pemakaian)
1. **Colok Sumber Daya**: Hubungkan kabel **USB-C to USB-C** dari charger PD (45–65 W) atau powerbank PD ke port input USB-C board.
2. **Pilih Tegangan & Batas Arus**:
   - Pada kondisi **Output OFF** (aman!), gunakan tombol **VOLT** untuk memilih target tegangan (`5V / 9V / 12V / 15V / 20V` — menyesuaikan kemampuan charger).
   - Gunakan tombol **LIMIT** untuk memilih batas aman arus (misal `150 mA` untuk tes PCB baru, atau `2.0 A` untuk beban normal).
3. **Sambungkan Beban**: Pasang kabel `+` dan `GND` beban ke terminal output (5.08 mm / header).
4. **Aktifkan Output**: Tekan tombol **ON/OFF** → layar menampilkan tegangan, arus, dan daya secara real-time.
5. **Jika Terjadi Short / Beban Berlebih**: Output otomatis mati (**`TRIP`**) → periksa rangkaian beban Anda → tekan tombol untuk *reset* sebelum menyalakan ulang.
