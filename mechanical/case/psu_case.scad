// =====================================================================
//  USB-C PD Mini Smart Power Supply — Case 3D-print (Rev-B.1)
//  Board 85 x 54 mm, 2-layer 1.6 mm. Semua koordinat fitur memakai
//  koordinat PCB KiCad (x ke kanan, y ke BAWAH, origin pojok kiri-atas board),
//  lalu dibalik ke sumbu OpenSCAD lewat modul at().
//
//  Cara pakai:
//    1. Buka di OpenSCAD (sudo apt install openscad).
//    2. Pilih part di bawah: "assembly" untuk preview, lalu "base", "lid",
//       "button" satu per satu -> F6 (Render) -> File > Export > STL.
//    3. Cetak: PLA/PETG, layer 0.2 mm, infill 20 %.
//       - base : posisi normal (lantai di bed)
//       - lid  : TERBALIK (permukaan atas menghadap bed) -> tanpa support
//       - button x3 : flange di bed
//
//  Hardware:
//    4x  baut M3 x 16 (kepala socket) dari bawah -> menembus PCB -> masuk
//        tiang tutup (self-tap ke plastik). Satu set baut mengunci semuanya.
//    4x  baut M2 x 5 self-tap untuk modul OLED (atau lem panas).
//    OLED 0.96" SSD1306 I2C 4-pin, disambung 4 kabel ~7 cm ke J2 di PCB
//    (GND, 3V3, SCL, SDA — urutan sama dengan silk J2).
// =====================================================================

/* [Pilih part] */
// assembly = preview saja (JANGAN dicetak). base / lid / button / button_x3 = 1 file STL masing-masing
part = "assembly"; // [assembly, base, lid, button, button_x3]

/* [Hidden] */

// ---------------- Parameter umum ----------------
$fn      = 48;
pcb_w    = 85;      // x
pcb_h    = 54;      // y
pcb_t    = 1.6;
clr      = 0.6;     // celah PCB ke dinding dalam
wall     = 2.2;
floor_t  = 2.0;
stand_h  = 5.0;     // tinggi standoff di bawah PCB (pin THT ±2 mm)
in_h     = 16.0;    // jarak permukaan atas PCB -> sisi bawah tutup
lid_t    = 2.0;
r_out    = 3.0;     // radius sudut luar
lip_h    = 2.0;     // bibir pengunci tutup
lip_t    = 1.2;
fit      = 0.25;    // toleransi pas tutup

z_pcb_bot = floor_t + stand_h;          // 7.0
z_pcb_top = z_pcb_bot + pcb_t;          // 8.6
z_lid_bot = z_pcb_top + in_h;           // 24.6
z_lid_top = z_lid_bot + lid_t;          // 26.6

out_x0 = -clr - wall;  out_x1 = pcb_w + clr + wall;   // -2.8 .. 87.8
out_y0 = -clr - wall;  out_y1 = pcb_h + clr + wall;

// ---------------- Posisi dari PCB (mm, koordinat KiCad) ----------------
mh      = [[4,4],[81,4],[4,50],[81,50]];        // MH1..MH4 (M3)
btn     = [[39,50],[50.5,50],[62,50]];          // SW1 VOLT, SW2 OCP, SW3 ON/OFF
btn_lbl = ["VOLT","OCP","ON/OFF"];
sw_h    = 4.3;      // tinggi aktuator PTS645Sx43

usb_y   = 27.0;     // pusat J1 (USB-C) di sisi kiri
usb_zc  = 1.4;      // pusat lubang di atas permukaan PCB
usb_w   = 13.0;     // muat overmold plug sampai 12.4 mm
usb_hh  = 7.5;

j3_x0 = 60.3;  j3_x1 = 72.6;  j3_y1 = 12.0;     // terminal VOUT (J3), tepi atas
j3_h  = 13.8;
j3_pin_plus = [69.0, 5.7];  j3_pin_gnd = [63.92, 5.7];

j4_box = [2.7, 34.7, 7.3, 46.4];                 // akses header debug J4 (x0,y0,x1,y1)

// ---------------- OLED 0.96" ----------------
// UKUR modul Anda dulu! Nilai umum di bawah ini.
oled_c      = [28, 32];     // pusat modul di atas board (area komponen rendah)
oled_pcb    = [27.3, 27.8]; // lebar (x) x tinggi (y)
oled_hole   = [23.4, 23.8]; // jarak antar lubang M2 (x, y)
oled_glass_h= 1.7;          // tebal kaca + tape di atas PCB modul
oled_win    = [24.0, 13.0]; // jendela (area aktif 21.74 x 10.86)
oled_win_dy = -1.2;         // offset pusat area aktif dari pusat modul (- = ke arah header)
// Header modul di ATAS (ke arah terminal), jadi teks tampil tegak tanpa
// rotasi firmware.

// ---------------- Helper ----------------
module at(p, z=0) { translate([p[0], pcb_h - p[1], z]) children(); }

module rbox(x0, y0, x1, y1, h, r) {
    translate([0,0,0]) hull()
        for (x=[x0+r, x1-r], y=[y0+r, y1-r]) translate([x,y,0]) cylinder(r=r, h=h);
}
// kotak dari koordinat KiCad (y ke bawah)
module kbox(x0, y0, x1, y1, z0, z1) {
    translate([x0, pcb_h - y1, z0]) cube([x1-x0, y1-y0, z1-z0]);
}

// =====================================================================
//  BASE
// =====================================================================
module base() {
    difference() {
        union() {
            difference() {
                rbox(out_x0, out_y0, out_x1, out_y1, z_lid_bot, r_out);
                translate([0,0,floor_t])
                    rbox(-clr, -clr, pcb_w+clr, pcb_h+clr, z_lid_bot, 1.0);
            }
            // standoff M3
            for (p = mh) at(p) cylinder(d=8.0, h=z_pcb_bot);   // d8: dinding counterbore cukup tebal
        }
        // lubang baut M3 + counterbore kepala dari bawah
        for (p = mh) at(p) {
            translate([0,0,-1]) cylinder(d=3.4, h=z_pcb_bot+2);
            translate([0,0,-1]) cylinder(d=6.2, h=3.2+1);
        }
        // USB-C, dinding kiri
        translate([out_x0-1, pcb_h - usb_y, z_pcb_top + usb_zc])
            rotate([0,90,0]) hull()
                for (dy=[-(usb_w/2-usb_hh/2), usb_w/2-usb_hh/2])
                    translate([0,dy,0]) cylinder(d=usb_hh, h=wall+clr+2);
        // Notch terminal J3 (dinding atas), terbuka ke atas
        kbox(j3_x0, out_y0-1, j3_x1, 0.5, z_pcb_top + 0.8, z_lid_bot + 1);
        // Ventilasi lantai di bawah Q1/Q2/R24 dan buck
        for (x = [26:3:56]) kbox(x, 8.5, x+1.6, 14.5, -1, floor_t+1);
        for (x = [44:3:53]) kbox(x, 31, x+1.6, 42, -1, floor_t+1);
    }
}

// =====================================================================
//  LID (dimodelkan pada posisi terpasang)
// =====================================================================
module oled_holes_xy() {
    for (sx=[-1,1], sy=[-1,1])
        at([oled_c[0] + sx*oled_hole[0]/2, oled_c[1] + sy*oled_hole[1]/2]) children();
}

module lid() {
    difference() {
        union() {
            // pelat
            translate([0,0,z_lid_bot]) rbox(out_x0, out_y0, out_x1, out_y1, lid_t, r_out);
            // bibir pengunci (masuk ke dalam dinding)
            translate([0,0,z_lid_bot - lip_h]) difference() {
                rbox(-clr+fit, -clr+fit, pcb_w+clr-fit, pcb_h+clr-fit, lip_h, 1.0);
                translate([0,0,-1]) rbox(-clr+fit+lip_t, -clr+fit+lip_t,
                                        pcb_w+clr-fit-lip_t, pcb_h+clr-fit-lip_t, lip_h+2, 0.5);
            }
            // tiang M3 turun sampai permukaan PCB
            for (p = mh) at(p, z_pcb_top) cylinder(d=6.5, h=in_h);
            // tabung pemandu tombol
            for (p = btn) at(p, z_pcb_top + 6.5) cylinder(d=8.4, h=in_h - 6.5);
            // tiang OLED (menahan PCB modul sejauh tebal kaca)
            oled_holes_xy() translate([0,0,z_lid_bot - oled_glass_h - 0.2])
                cylinder(d=3.4, h=oled_glass_h + 0.2);
        }
        // lubang pilot M3 self-tap
        for (p = mh) at(p, z_pcb_top - 1) cylinder(d=2.6, h=in_h - 2);
        // lubang tombol
        for (p = btn) at(p, z_pcb_top) cylinder(d=5.6, h=in_h + lid_t + 2);
        // jendela OLED (chamfer 45° di sisi luar)
        at([oled_c[0], oled_c[1] + oled_win_dy], z_lid_bot - 0.01)
            hull() {
                translate([0,0,0.5]) cube([oled_win[0], oled_win[1], 1.0], center=true);
                translate([0,0,lid_t]) cube([oled_win[0]+2*lid_t, oled_win[1]+2*lid_t, 0.02], center=true);
            }
        // pilot M2 tiang OLED
        oled_holes_xy() translate([0,0,z_lid_bot - oled_glass_h - 1]) cylinder(d=1.7, h=oled_glass_h + 1.5);
        // bukaan terminal J3 (tembus dinding)
        kbox(j3_x0, out_y0-1, j3_x1, j3_y1, z_pcb_top, z_lid_top + 1);
        // bukaan header debug J4
        kbox(j4_box[0], j4_box[1], j4_box[2], j4_box[3], z_lid_bot - lip_h - 1, z_lid_top + 1);
        // ventilasi di atas Q1/Q2/R24
        for (x = [24:3:57]) kbox(x, 7, x+1.6, 15, z_lid_bot - 1, z_lid_top + 1);
        // ventilasi di atas L1/D5 (buck)
        for (x = [45:3:54]) kbox(x, 30, x+1.6, 42, z_lid_bot - 1, z_lid_top + 1);
        // label grafir 0.6 mm
        translate([0,0,z_lid_top - 0.6]) linear_extrude(1) {
            for (i=[0:2]) translate([btn[i][0], pcb_h - btn[i][1] + 6.2])
                text(btn_lbl[i], size=2.8, halign="center", valign="center", font="Liberation Sans:style=Bold");
            translate([j3_pin_plus[0], pcb_h - 14.2]) text("+", size=4, halign="center", valign="center");
            translate([j3_pin_gnd[0],  pcb_h - 14.2]) text("-", size=4, halign="center", valign="center");
            translate([j4_box[0]+2.3, pcb_h - j4_box[1] + 2.2]) text("DBG", size=2.2, halign="center", valign="center");
            translate([9, pcb_h - 3.6]) text("USB-C PD SMART PSU", size=3.2, valign="center", font="Liberation Sans:style=Bold");
            translate([-1, pcb_h - usb_y]) rotate(90) text("USB-C", size=2.2, halign="center", valign="center");
        }
    }
}

// =====================================================================
//  BUTTON plunger (cetak 3 buah)
// =====================================================================
btn_len = (z_lid_top + 1.5) - (z_pcb_top + sw_h + 0.2);   // ±15 mm
module button() {
    cylinder(d=7.4, h=1.5);                // flange (tertahan ujung tabung)
    cylinder(d=5.0, h=btn_len);            // batang
    translate([0,0,btn_len-0.6]) cylinder(d1=5.0, d2=4.2, h=0.6);
}

// =====================================================================
//  Representasi board untuk preview
// =====================================================================
module board_mock() {
    color("darkgreen") translate([0,0,z_pcb_bot]) rbox(0,0,pcb_w,pcb_h,pcb_t,2);
    color("silver")    kbox(0.3, 21.64, 9.81, 32.37, z_pcb_top, z_pcb_top+3.7);      // J1
    color("limegreen") kbox(j3_x0+0.5, 0.56, j3_x1-0.5, 11.46, z_pcb_top, z_pcb_top+j3_h); // J3
    color("dimgray")   kbox(59.6, 23, 79.6, 41, z_pcb_top, z_pcb_top+3.2);          // U4
    color("black")     kbox(3.7, 35.7, 6.3, 45.9, z_pcb_top, z_pcb_top+8.65);       // J4
    color("black")     kbox(15.2, 48.2, 25.4, 50.8, z_pcb_top, z_pcb_top+8.5);      // J2
    for (p=btn) color("gray") at(p, z_pcb_top) translate([-3,-3,0]) cube([6,6,3.5]);
    for (p=btn) color("black") at(p, z_pcb_top) cylinder(d=3.5, h=sw_h);
    // modul OLED di bawah tutup
    color("navy") at(oled_c, z_lid_bot - oled_glass_h - 1.6)
        translate([-oled_pcb[0]/2, -oled_pcb[1]/2, 0]) cube([oled_pcb[0], oled_pcb[1], 1.6]);
    color("black") at([oled_c[0], oled_c[1]+0.33], z_lid_bot - oled_glass_h)
        translate([-26.7/2, -19.26/2, 0]) cube([26.7, 19.26, oled_glass_h]);
}

if (part == "base")   base();
if (part == "lid")    translate([0,0,z_lid_top]) mirror([0,0,1]) lid();   // siap cetak (terbalik)
if (part == "button") button();
if (part == "button_x3") for (i=[0:2]) translate([i*10,0,0]) button();   // 3 tombol sekaligus
if (part == "assembly") {
    color("whitesmoke") base();
    board_mock();
    color("lightsteelblue", 0.55) lid();
    for (p = btn) at(p, z_pcb_top + sw_h + 0.2) color("orange") button();
}
