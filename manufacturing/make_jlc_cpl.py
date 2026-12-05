#!/usr/bin/env python3
"""Convert a KiCad position CSV into a JLCPCB CPL with rotation/centroid fixes.

Usage:
  kicad-cli pcb export pos -o pos.csv --format csv --units mm --side front \
      hardware/usbc_pd_smart_psu.kicad_pcb
  python3 manufacturing/make_jlc_cpl.py pos.csv

Rotation corrections come from JLCKicadTools' cpl_rotations_db.csv
(github.com/matthewlai/JLCKicadTools), extended for the MSOP and ESP32-C3
footprints used here. Always confirm in JLC's placement preview.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (regex on KiCad package name, rotation added in degrees)
ROTATIONS = [
    (r"^SOT-223", 180),
    (r"^SOT-23", -90),
    (r"^SSOP-", 270),
    (r"^MSOP-", 270),          # same convention as VSSOP-10/TSSOP in the DB
    (r"^VSSOP-10_", 270),
    (r"^USB_C_Receptacle_HRO_TYPE-C-31-M-12", 180),
    (r"^ESP32-C3-WROOM-02", 270),  # same convention as ^ESP32-W in the DB
]

# KiCad anchor != body centre: (dx, dy) in footprint-local mm, before rotation.
# ESP32-C3-WROOM-02: anchor is the pad-field centre; module body centre is
# 3.1 mm towards the antenna.
CENTROID = {
    "ESP32-C3-WROOM-02": (0.0, -3.1),
}


def main(pos_csv: str) -> None:
    import math

    bom = csv.DictReader(open(HERE / "jlc_bom.csv"))
    refs = {r for row in bom for r in row["Designator"].split(",")}
    out = [["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]]
    for p in csv.DictReader(open(pos_csv)):
        if p["Ref"] not in refs:
            continue
        x, y, rot = float(p["PosX"]), float(p["PosY"]), float(p["Rot"])
        pkg = p["Package"]
        if pkg in CENTROID:
            # pos.csv uses Y-up coordinates; rotate local offset by footprint rotation
            dx, dy = CENTROID[pkg]
            a = math.radians(rot)
            x += dx * math.cos(a) - (-dy) * math.sin(a)
            y += dx * math.sin(a) + (-dy) * math.cos(a)
        for pat, add in ROTATIONS:
            if re.match(pat, pkg):
                rot += add
                break
        out.append([p["Ref"], f"{x:.4f}mm", f"{y:.4f}mm", "Top", f"{rot % 360:g}"])
    with open(HERE / "jlc_cpl.csv", "w", newline="") as f:
        csv.writer(f).writerows(out)
    print(f"jlc_cpl.csv: {len(out) - 1} parts")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pos.csv")
