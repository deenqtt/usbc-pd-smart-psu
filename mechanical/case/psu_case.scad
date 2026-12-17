// =====================================================================
//  USB-C PD Mini Smart Power Supply — Bambu Lab 3D-Print Case (Rev-B.1)
//  Board 85 x 54 mm, 2-layer 1.6 mm.
//  Semua koordinat fitur memakai koordinat PCB KiCad (x ke kanan,
//  y ke BAWAH, origin pojok kiri-atas board), lalu dipetakan ke sumbu
//  OpenSCAD (y ke ATAS) lewat modul at() dan kbox().
//
//  Optimasi Bambu Lab (A1 / P1S / X1C · nozzle 0.4 mm · layer 0.20 mm ·
//  PLA / PETG · TANPA SUPPORT):
//    - Lid diputar rigid-body 180° mengelilingi sumbu X (BUKAN mirror!)
//      sehingga seluruh lubang, terminal J3, debug J4, OLED, ventilasi,
//      dan teks grafir 100% sejajar dengan base & PCB.
//    - Counterbore M3 di dasar base memakai 2-stage sequential bridge
//      (0.20 mm + 0.20 mm) -> cetak rapi tanpa support & tanpa membran.
//    - Chamfer 45° (0.6 mm) di seluruh sisi bed-facing -> anti elephant's
//      foot & tepi rapi simetris atas-bawah.
//    - Bezel OLED 45° sejati (menutup penuh kaca 26.7 x 19.26 mm tanpa
//      overhang curam dan tanpa celah cahaya).
//    - Plunger tombol dengan anti-rattle 0.40 mm, clearance radial 0.30 mm,
//      chamfer atas 45° sejati, dan anti-elephant's-foot di flange.
//    - Teks grafir Bold kedalaman 0.40 mm (2 layer @ 0.20 mm), lebar
//      stroke >= 0.46 mm untuk nozzle 0.4 mm + opsi part "lid_inlay"
//      untuk cetak 2-warna Bambu AMS face-down.
//
//  Hardware:
//    4x  baut M3 x 16 (socket head cap DIN 912) dari bawah -> PCB ->
//        self-tap ke tiang tutup (pilot 2.75 mm, dalam 14 mm).
//    4x  baut M2 x 4 self-tap untuk modul OLED (atau M2 x 5 + ring 1 mm,
//        atau lem panas). Pilot 1.75 mm, dalam 3.0 mm (sisa atap 0.9 mm).
//    OLED 0.96" SSD1306 I2C 4-pin, 4 kabel ~7 cm ke J2 (GND, 3V3, SCL, SDA).
// =====================================================================

/* [Pilih part] */
// preview = assembly + mock PCB; assembly = case tertutup tanpa mock PCB (untuk Blender)
// base / lid / lid_upright / lid_inlay / button / button_x3 / exploded
part = "preview"; // [preview, assembly, base, lid, lid_upright, lid_inlay, button, button_x3, exploded]

/* [Hidden] */

// ---------------- Parameter umum (mm) ----------------
$fn          = 64;
eps          = 0.02;
layer_h      = 0.20;    // target tinggi layer Bambu Lab

pcb_w        = 85.0;    // x
pcb_h        = 54.0;    // y
pcb_t        = 1.6;
clr          = 0.6;     // celah PCB ke dinding dalam
wall         = 2.2;
floor_t      = 2.0;
stand_h      = 5.0;     // tinggi standoff di bawah PCB (pin THT max 3.5 mm)
in_h         = 16.0;    // jarak permukaan atas PCB -> sisi bawah tutup
lid_t        = 2.0;
r_out        = 3.0;     // radius sudut luar
r_in         = 1.2;     // radius sudut dalam base
lip_h        = 2.0;     // bibir pengunci tutup
lip_t        = 1.2;     // 3 x 0.40 mm wall loops
fit          = 0.25;    // toleransi pas tutup (slip-fit Bambu PLA/PETG)
chamfer_bed  = 0.6;     // chamfer 45° anti-elephant's-foot sisi bed (3 layer)
text_depth   = 0.40;    // kedalaman grafir teks (2 layer @ 0.20 mm)

z_pcb_bot    = floor_t + stand_h;       // 7.0
z_pcb_top    = z_pcb_bot + pcb_t;       // 8.6
z_lid_bot    = z_pcb_top + in_h;        // 24.6
z_lid_top    = z_lid_bot + lid_t;       // 26.6

out_x0 = -clr - wall;  out_x1 = pcb_w + clr + wall;   // -2.8 .. 87.8 (90.6 mm)
out_y0 = -clr - wall;  out_y1 = pcb_h + clr + wall;   // -2.8 .. 56.8 (59.6 mm)

// ---------------- Posisi dari PCB (mm, koordinat KiCad) ----------------
mh          = [[4,4],[81,4],[4,50],[81,50]];    // MH1..MH4 (M3)
btn         = [[39,50],[50.5,50],[62,50]];      // SW1 VOLT, SW2 OCP, SW3 ON/OFF
btn_lbl     = ["VOLT","OCP","ON/OFF"];
sw_h        = 4.3;      // tinggi aktuator PTS645Sx43 (dari STEP KiCad)

usb_y       = 27.0;     // pusat J1 (USB-C) di sisi kiri
usb_zc      = 1.6;      // pusat lubang di atas PCB (TYPE-C-31-M-12 centerline)
usb_w       = 13.0;     // muat overmold plug sampai 12.4 mm
usb_hh      = 7.5;      // muat overmold plug sampai 7.0 mm

j3_x0       = 60.3;     // terminal VOUT (J3), bbox KiCad [60.84..72.06]
j3_x1       = 72.6;
j3_y1       = 12.0;     // bbox KiCad y=[0.31..11.44]
j3_h        = 13.8;     // tinggi STEP KiCad
j3_pin_plus = [69.0, 5.7];
j3_pin_gnd  = [63.92, 5.7];

j4_box      = [2.7, 34.7, 7.3, 46.4];           // header debug J4 (bbox [3.21..6.79, 35.20..46.41])

// ---------------- OLED 0.96" SSD1306 ----------------
// Ukur modul Anda sebelum cetak jika memakai modul non-standar.
oled_c       = [28.0, 32.0];    // pusat modul di atas board (area komponen rendah)
oled_pcb     = [27.3, 27.8];    // lebar (x) x tinggi (y)
oled_hole    = [23.4, 23.8];    // jarak antar lubang M2 (x, y)
oled_glass_h = 1.7;             // tebal kaca + tape di atas PCB modul
oled_win     = [23.6, 12.6];    // bukaan dalam jendela (area aktif 21.74 x 10.86)
oled_bevel   = 0.8;             // chamfer 45° luar -> bukaan luar 25.2 x 14.2 (di dalam kaca 26.7 x 19.26)
oled_win_dy  = -1.2;            // offset pusat area aktif dari pusat modul (- = ke arah header)

// ---------------- Plunger tombol ----------------
z_btn_rest   = z_pcb_top + sw_h + 0.1;          // 13.0 mm (menyentuh aktuator tanpa preload)
btn_flange_h = 1.6;                             // z = 13.0 .. 14.6 mm
btn_tube_z0  = z_pcb_top + 6.4;                 // 15.0 mm -> max float 0.40 mm (anti-rattle!)
btn_protrude = 1.5;                             // menonjol 1.5 mm di atas tutup
btn_len      = (z_lid_top + btn_protrude) - z_btn_rest;  // 15.1 mm

// ---------------- Helper ----------------
module at(p, z=0) { translate([p[0], pcb_h - p[1], z]) children(); }

module rbox(x0, y0, x1, y1, h, r) {
    hull()
        for (x=[x0+r, x1-r], y=[y0+r, y1-r])
            translate([x, y, 0]) cylinder(r=r, h=h);
}

// rbox dengan chamfer 45° di bawah (ch_b) dan/atau di atas (ch_t)
module rbox_chamfer(x0, y0, x1, y1, h, r, ch_b=0, ch_t=0) {
    hull() {
        if (ch_b > 0) {
            rbox(x0+ch_b, y0+ch_b, x1-ch_b, y1-ch_b, eps, max(0.2, r-ch_b));
            translate([0,0,ch_b])
                rbox(x0, y0, x1, y1, eps, r);
        } else {
            rbox(x0, y0, x1, y1, eps, r);
        }
        if (ch_t > 0) {
            translate([0,0,h-ch_t-eps])
                rbox(x0, y0, x1, y1, eps, r);
            translate([0,0,h-eps])
                rbox(x0+ch_t, y0+ch_t, x1-ch_t, y1-ch_t, eps, max(0.2, r-ch_t));
        } else {
            translate([0,0,h-eps])
                rbox(x0, y0, x1, y1, eps, r);
        }
    }
}

// kotak dari koordinat KiCad (y ke bawah)
module kbox(x0, y0, x1, y1, z0, z1) {
    translate([x0, pcb_h - y1, z0]) cube([x1-x0, y1-y0, z1-z0]);
}

// slot ventilasi stadium/pill di koordinat KiCad (lebih rapi & kuat di kecepatan Bambu)
module kslot(xc, y0, y1, w, z0, z1) {
    r = w / 2;
    hull() {
        translate([xc, pcb_h - (y0 + r), z0]) cylinder(r=r, h=z1-z0);
        translate([xc, pcb_h - (y1 - r), z0]) cylinder(r=r, h=z1-z0);
    }
}

// =====================================================================
//  BASE (posisi cetak normal: lantai di z = 0)
// =====================================================================
module m3_counterbore_bridge_cut() {
    cb_d   = 6.2;   // M3 SHCS head 5.5 mm + 0.35 mm/side clearance
    cb_h   = 3.2;   // kepala baut 3.0 mm tenggelam 0.2 mm
    hole_d = 3.4;   // clearance baut M3

    // Chamfer anti-elephant's-foot di bibir lubang bawah
    translate([0, 0, -eps])
        cylinder(d1=cb_d + 0.8, d2=cb_d, h=0.4 + eps);
    // Rongga kepala baut
    translate([0, 0, -eps])
        cylinder(d=cb_d, h=cb_h + eps);
    // Stage 1 sequential bridge (1 layer = 0.20 mm): slot melintang dalam lingkaran cb_d
    intersection() {
        translate([0, 0, cb_h - eps])
            cylinder(d=cb_d, h=layer_h + 2*eps);
        translate([-cb_d/2 - 1, -hole_d/2, cb_h - eps])
            cube([cb_d + 2, hole_d, layer_h + 2*eps]);
    }
    // Stage 2 sequential bridge (1 layer = 0.20 mm): persegi 3.4 x 3.4 mm
    translate([-hole_d/2, -hole_d/2, cb_h + layer_h - eps])
        cube([hole_d, hole_d, layer_h + 2*eps]);
    // Lubang tembus M3 bulat sempurna (didukung penuh di ke-4 sisi)
    translate([0, 0, cb_h + 2*layer_h - eps])
        cylinder(d=hole_d, h=z_pcb_bot - (cb_h + 2*layer_h) + 1.0);
}

module base() {
    difference() {
        union() {
            difference() {
                // Bodi luar dengan chamfer 45° anti-elephant's-foot di dasar
                rbox_chamfer(out_x0, out_y0, out_x1, out_y1, z_lid_bot, r_out, ch_b=chamfer_bed, ch_t=0);
                // Rongga dalam
                translate([0, 0, floor_t])
                    rbox(-clr, -clr, pcb_w + clr, pcb_h + clr, z_lid_bot - floor_t + 1, r_in);
                // Lead-in chamfer 0.3 mm di bibir atas rongga base agar tutup mudah masuk
                translate([0, 0, z_lid_bot - 0.3])
                    hull() {
                        rbox(-clr, -clr, pcb_w + clr, pcb_h + clr, eps, r_in);
                        translate([0, 0, 0.3 + eps])
                            rbox(-clr - 0.3, -clr - 0.3, pcb_w + clr + 0.3, pcb_h + clr + 0.3, eps, r_in + 0.3);
                    }
            }
            // Standoff M3 (d=8.0 mm: dinding counterbore 0.9 mm + solid ke atas)
            for (p = mh) at(p) cylinder(d=8.0, h=z_pcb_bot);
        }
        // Lubang baut M3 + counterbore sequential-bridge tanpa support
        for (p = mh) at(p) m3_counterbore_bridge_cut();

        // Lubang USB-C (J1) di dinding kiri + chamfer luar 0.5 mm
        translate([out_x0 - 1, pcb_h - usb_y, z_pcb_top + usb_zc])
            rotate([0, 90, 0]) hull()
                for (dy = [-(usb_w/2 - usb_hh/2), usb_w/2 - usb_hh/2])
                    translate([0, dy, 0]) cylinder(d=usb_hh, h=wall + clr + 2);
        translate([out_x0 - eps, pcb_h - usb_y, z_pcb_top + usb_zc])
            rotate([0, 90, 0]) hull()
                for (dy = [-(usb_w/2 - usb_hh/2), usb_w/2 - usb_hh/2])
                    translate([0, dy, 0]) cylinder(d1=usb_hh + 1.0, d2=usb_hh, h=0.5 + eps);

        // Notch terminal J3 di dinding atas (terbuka ke atas untuk kabel)
        kbox(j3_x0, out_y0 - 1, j3_x1, 0.5, z_pcb_top + 0.8, z_lid_bot + 1);

        // Ventilasi lantai (slot stadium) di bawah R24/Q1/Q2 dan buck L1/D5
        for (x = [26 : 3 : 56]) kslot(x + 0.8, 8.5, 14.5, 1.6, -1, floor_t + 1);
        for (x = [44 : 3 : 53]) kslot(x + 0.8, 31.0, 42.0, 1.6, -1, floor_t + 1);
    }
}

// =====================================================================
//  LID (dimodelkan pada posisi terpasang; diputar 180° X saat cetak)
// =====================================================================
module oled_holes_xy() {
    for (sx = [-1, 1], sy = [-1, 1])
        at([oled_c[0] + sx*oled_hole[0]/2, oled_c[1] + sy*oled_hole[1]/2]) children();
}

// Geometri 2D seluruh teks grafir tutup (semua Bold, stroke >= 0.46 mm untuk nozzle 0.4 mm)
module lid_labels_2d() {
    for (i = [0:2])
        translate([btn[i][0], pcb_h - btn[i][1] + 6.4])
            text(btn_lbl[i], size=2.6, halign="center", valign="center",
                 font="Liberation Sans Narrow:style=Bold");
    translate([j3_pin_plus[0], pcb_h - 14.3])
        text("+", size=4.2, halign="center", valign="center",
             font="Liberation Sans:style=Bold");
    translate([j3_pin_gnd[0], pcb_h - 14.3])
        text("-", size=4.2, halign="center", valign="center",
             font="Liberation Sans:style=Bold");
    translate([j4_box[0] + 2.3, pcb_h - j4_box[1] + 2.4])
        text("DBG", size=2.5, halign="center", valign="center",
             font="Liberation Sans:style=Bold");
    translate([9.0, pcb_h - 3.6])
        text("USB-C PD SMART PSU", size=3.2, valign="center",
             font="Liberation Sans:style=Bold");
    translate([5.0, pcb_h - 26.8])
        text("USB-C", size=2.5, halign="center", valign="center",
             font="Liberation Sans:style=Bold");
}

module lid() {
    difference() {
        union() {
            // Pelat tutup dengan chamfer 45° di sisi atas (z_lid_top = bed saat cetak terbalik!)
            translate([0, 0, z_lid_bot])
                rbox_chamfer(out_x0, out_y0, out_x1, out_y1, lid_t, r_out, ch_b=0, ch_t=chamfer_bed);

            // Bibir pengunci dengan chamfer lead-in 0.4 mm di ujung bawah (tanpa overhang saat cetak face-down)
            translate([0, 0, z_lid_bot - lip_h]) difference() {
                rbox_chamfer(-clr + fit, -clr + fit, pcb_w + clr - fit, pcb_h + clr - fit,
                             lip_h + eps, max(0.6, r_in - fit), ch_b=0.4, ch_t=0);
                translate([0, 0, -1])
                    rbox(-clr + fit + lip_t, -clr + fit + lip_t,
                         pcb_w + clr - fit - lip_t, pcb_h + clr - fit - lip_t, lip_h + 2, 0.5);
            }

            // Tiang M3 turun sampai permukaan PCB (overlap kecil ke pelat untuk manifold bersih)
            for (p = mh) at(p, z_pcb_top) cylinder(d=6.5, h=in_h + eps);

            // Tabung pemandu tombol (mulai dari btn_tube_z0 = 15.0 mm -> max float 0.40 mm)
            for (p = btn) at(p, btn_tube_z0) cylinder(d=8.4, h=z_lid_bot - btn_tube_z0 + eps);

            // 4 tiang OLED (d=3.6 mm: dinding kuat & aman terhadap kaca 26.7 x 19.26 mm)
            oled_holes_xy() translate([0, 0, z_lid_bot - oled_glass_h - 0.2])
                cylinder(d=3.6, h=oled_glass_h + 0.2 + eps);
        }

        // Lubang pilot M3 self-tap (d=2.75 mm untuk PLA/PETG Bambu) + chamfer masuk 0.5 mm
        for (p = mh) at(p, z_pcb_top - eps) {
            cylinder(d=2.75, h=in_h - 2.0 + eps);
            cylinder(d1=3.75, d2=2.75, h=0.5 + eps);
        }

        // Lubang tombol (d=5.6 mm -> clearance radial 0.30 mm) + bevel atas 0.4 mm
        for (p = btn) at(p, z_pcb_top) {
            cylinder(d=5.6, h=in_h + lid_t + 1);
            translate([0, 0, in_h + lid_t - 0.4])
                cylinder(d1=5.6, d2=6.4, h=0.4 + eps);
        }

        // Jendela OLED: tenggorokan vertikal 1.2 mm + bezel 45° sejati 0.8 mm
        // (100% bebas overhang saat cetak face-down & tertutup penuh oleh kaca 26.7 x 19.26 mm)
        at([oled_c[0], oled_c[1] + oled_win_dy], z_lid_bot - eps) {
            // Tenggorokan dalam
            translate([-oled_win[0]/2, -oled_win[1]/2, 0])
                cube([oled_win[0], oled_win[1], lid_t - oled_bevel + 2*eps]);
            // Bevel 45° menuju z_lid_top
            hull() {
                translate([-oled_win[0]/2, -oled_win[1]/2, lid_t - oled_bevel])
                    cube([oled_win[0], oled_win[1], eps]);
                translate([-(oled_win[0]/2 + oled_bevel), -(oled_win[1]/2 + oled_bevel), lid_t + eps])
                    cube([oled_win[0] + 2*oled_bevel, oled_win[1] + 2*oled_bevel, eps]);
            }
        }

        // Pilot M2 tiang OLED (d=1.75 mm, dalam 3.0 mm -> sisa atap 0.9 mm, aman untuk M2x4!)
        oled_holes_xy() translate([0, 0, z_lid_bot - oled_glass_h - 0.2 - eps])
            cylinder(d=1.75, h=3.0 + eps);

        // Bukaan terminal J3 (tembus dinding atas) + bevel 45° 0.4 mm di tepi luar
        kbox(j3_x0, out_y0 - 1, j3_x1, j3_y1, z_pcb_top, z_lid_top + 1);
        hull() {
            kbox(j3_x0, out_y0 - 1, j3_x1, j3_y1, z_lid_top - 0.4, z_lid_top - 0.4 + eps);
            kbox(j3_x0 - 0.4, out_y0 - 1, j3_x1 + 0.4, j3_y1 + 0.4, z_lid_top + eps, z_lid_top + 2*eps);
        }

        // Bukaan header debug J4 + bevel 45° 0.4 mm di tepi atas
        kbox(j4_box[0], j4_box[1], j4_box[2], j4_box[3], z_lid_bot - lip_h - 1, z_lid_top + 1);
        hull() {
            kbox(j4_box[0], j4_box[1], j4_box[2], j4_box[3], z_lid_top - 0.4, z_lid_top - 0.4 + eps);
            kbox(j4_box[0] - 0.4, j4_box[1] - 0.4, j4_box[2] + 0.4, j4_box[3] + 0.4, z_lid_top + eps, z_lid_top + 2*eps);
        }

        // Ventilasi (slot stadium) di atas Q1/Q2/R24 dan buck L1/D5
        for (x = [24 : 3 : 57]) kslot(x + 0.8, 7.0, 15.0, 1.6, z_lid_bot - 1, z_lid_top + 1);
        for (x = [44 : 3 : 53]) kslot(x + 0.8, 30.0, 40.5, 1.6, z_lid_bot - 1, z_lid_top + 1);

        // Label grafir kedalaman 0.40 mm (2 layer @ 0.20 mm)
        translate([0, 0, z_lid_top - text_depth])
            linear_extrude(text_depth + 0.5)
                lid_labels_2d();
    }
}

// Opsional Bambu Lab AMS: inlay teks 2-warna (setebal 0.40 mm, posisi siap cetak face-down)
module lid_inlay_upright() {
    translate([0, 0, z_lid_top - text_depth])
        linear_extrude(text_depth)
            lid_labels_2d();
}

// =====================================================================
//  BUTTON plunger (cetak 3 buah, flange di bed z = 0)
// =====================================================================
module button() {
    top_ch = 0.6;
    bot_ch = 0.4;
    union() {
        // Flange penahan (tertahan ujung tabung pemandu) dengan chamfer anti-elephant's-foot
        cylinder(d1=7.4 - 2*bot_ch, d2=7.4, h=bot_ch);
        translate([0, 0, bot_ch - eps])
            cylinder(d=7.4, h=btn_flange_h - bot_ch + eps);
        // Batang plunger (d=5.0 mm -> 0.30 mm radial clearance terhadap lubang 5.6 mm)
        translate([0, 0, btn_flange_h - eps])
            cylinder(d=5.0, h=btn_len - btn_flange_h - top_ch + 2*eps);
        // Chamfer atas 45° sejati (d=5.0 -> 3.8 mm)
        translate([0, 0, btn_len - top_ch])
            cylinder(d1=5.0, d2=5.0 - 2*top_ch, h=top_ch);
    }
}

// =====================================================================
//  Representasi board untuk preview & exploded view (BUKAN untuk dicetak)
// =====================================================================
module board_mock() {
    color("#1b5e20") translate([0, 0, z_pcb_bot]) rbox(0, 0, pcb_w, pcb_h, pcb_t, 2);
    color("silver")  kbox(0.33, 21.66, 9.79, 32.34, z_pcb_top, z_pcb_top + 3.73);       // J1
    color("#2e7d32") kbox(60.84, 0.31, 72.06, 11.44, z_pcb_top, z_pcb_top + j3_h);      // J3
    color("#555555") kbox(59.33, 23.0, 79.33, 41.0, z_pcb_top, z_pcb_top + 3.2);        // U4 shield
    color("#222222") kbox(79.33, 23.0, 84.88, 41.0, z_pcb_top, z_pcb_top + 1.0);        // U4 antenna
    color("#111111") kbox(3.21, 35.20, 6.79, 46.41, z_pcb_top, z_pcb_top + 8.65);       // J4
    color("#111111") kbox(14.68, 47.73, 25.93, 51.33, z_pcb_top, z_pcb_top + 8.50);     // J2
    color("#333333") kbox(44.92, 34.88, 51.08, 41.12, z_pcb_top, z_pcb_top + 3.10);     // L1
    color("#222222") kbox(36.58, 7.80, 45.42, 15.12, z_pcb_top, z_pcb_top + 1.80);      // Q1
    color("#222222") kbox(49.58, 7.88, 58.42, 15.20, z_pcb_top, z_pcb_top + 1.80);      // Q2
    color("#222222") kbox(23.14, 9.54, 30.86, 13.46, z_pcb_top, z_pcb_top + 0.90);      // R24
    for (p = btn) {
        color("#666666") at(p, z_pcb_top) translate([-3, -3, 0]) cube([6, 6, 3.5]);
        color("#111111") at(p, z_pcb_top) cylinder(d=3.5, h=sw_h);
    }
    // Modul OLED 0.96" terpasang di bawah tutup
    color("#0d47a1") at(oled_c, z_lid_bot - oled_glass_h - 1.6)
        translate([-oled_pcb[0]/2, -oled_pcb[1]/2, 0]) cube([oled_pcb[0], oled_pcb[1], 1.6]);
    color("#0a0a0a") at([oled_c[0], oled_c[1] + 0.33], z_lid_bot - oled_glass_h)
        translate([-26.7/2, -19.26/2, 0]) cube([26.7, 19.26, oled_glass_h]);
}

// =====================================================================
//  EKSPOR PART
// =====================================================================
if (part == "base")        base();
// FIX KRITIS: rotasi 180° mengelilingi sumbu X (det = +1, BUKAN mirror!)
if (part == "lid")         translate([0, pcb_h, z_lid_top]) rotate([180, 0, 0]) lid();
if (part == "lid_upright")       lid();
if (part == "lid_inlay")         translate([0, pcb_h, z_lid_top]) rotate([180, 0, 0]) lid_inlay_upright();
if (part == "lid_inlay_upright") lid_inlay_upright();
if (part == "button")      button();
if (part == "button_x3")   for (i = [0:2]) translate([i*11.5, 0, 0]) button();

if (part == "assembly") {
    color("#2b303a") base();
    color("#343a46") lid();
    for (i = [0:2])
        at(btn[i], z_btn_rest)
            color(i == 2 ? "#ea580c" : "#1f242d") button();
}

if (part == "preview") {
    color("#d8dde6") base();
    board_mock();
    color("#7b9acc", 0.55) lid();
    for (i = [0:2])
        at(btn[i], z_btn_rest)
            color(i == 2 ? "#ea580c" : "#374151") button();
}

if (part == "exploded") {
    color("#2b303a") base();
    translate([0, 0, 14]) board_mock();
    for (i = [0:2])
        at(btn[i], z_btn_rest + 26)
            color(i == 2 ? "#ea580c" : "#1f242d") button();
    translate([0, 0, 42]) color("#343a46") lid();
}
