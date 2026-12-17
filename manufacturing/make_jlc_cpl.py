#!/usr/bin/env python3
"""Convert a KiCad position CSV into a JLCPCB CPL with rotation/centroid fixes
and strict 1-to-1 BOM/THT parity checking.

Usage:
  kicad-cli pcb export pos -o hardware/exports/pos.csv --format csv --units mm --side front \
      hardware/usbc_pd_smart_psu.kicad_pcb
  python3 manufacturing/make_jlc_cpl.py hardware/exports/pos.csv

Rotation conventions verified against JLCKicadTools' cpl_rotations_db.csv
(github.com/matthewlai/JLCKicadTools) and KiCad 9 F.Fab footprint geometry.
Always verify polarized parts (U1-U4, Q1-Q3, D1-D6, J1, SW1-3) in JLCPCB's
3D Component Placement Preview before checkout.
"""
import csv
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (regex on KiCad package name, rotation added in degrees)
# Order matters: first match wins.
ROTATIONS = [
    # Transistors / MOSFETs
    (r"^SOT-223", 180),
    (r"^SOT-23", -90),
    (r"^SOIC-8", 270),
    (r"^Diodes_PowerDI3333-8", 270),
    (r"^TO-252", 270),
    # ICs
    (r"^SSOP-", 270),
    (r"^MSOP-", 270),          # same convention as VSSOP-10/TSSOP in JLCKicadTools
    (r"^VSSOP-10_", 270),
    # Connectors & RF modules
    (r"^USB_C_Receptacle_HRO_TYPE-C-31-M-12", 180),
    (r"^ESP32-C3-WROOM-02", 270),  # matches ^ESP32-W in JLCKicadTools
    # Polarized Diodes: KiCad Pad 1 (Cathode) is LEFT at 0 deg, matching standard
    # JLCPCB tape-and-reel 0 deg orientation (Cathode Left). Verify cathode bands
    # against PCB silkscreen bars in JLCPCB 3D preview before ordering.
    (r"^D_SMB", 0),
    (r"^D_SMA", 0),
    (r"^D_SOD-123", 0),
    (r"^D_SOD-323", 0),
]

# KiCad anchor != body centre: (dx, dy) in KiCad footprint-local mm (Y-down),
# before rotation.
# ESP32-C3-WROOM-02: F.Fab body spans Y=[-13.10, +7.01] mm -> centre at Y=-3.045 mm
# (towards the PCB antenna).
CENTROID = {
    "ESP32-C3-WROOM-02": (0.0, -3.05),
}

# Non-assembled mechanical / fiducial prefixes ignored during parity check
IGNORED_REF_PREFIXES = ("FID", "H", "MH", "TP", "LOGO", "G")


def load_refs(csv_path: Path) -> set[str]:
    if not csv_path.exists():
        return set()
    refs: set[str] = set()
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                r = r.strip()
                if r:
                    refs.add(r)
    return refs


def main(pos_csv: str) -> None:
    bom_refs = load_refs(HERE / "jlc_bom.csv")
    tht_refs = load_refs(HERE / "hand_solder_tht.csv")

    overlap = bom_refs & tht_refs
    if overlap:
        sys.exit(f"ERROR: Refs present in BOTH jlc_bom.csv and hand_solder_tht.csv: {sorted(overlap)}")

    pos_rows = list(csv.DictReader(open(pos_csv, newline="", encoding="utf-8-sig")))
    pos_by_ref = {p["Ref"].strip(): p for p in pos_rows}

    missing_in_pos = bom_refs - set(pos_by_ref.keys())
    if missing_in_pos:
        sys.exit(f"ERROR: BOM refs missing from {pos_csv}: {sorted(missing_in_pos)}")

    unexpected_in_pos = [
        ref for ref in sorted(pos_by_ref.keys())
        if ref not in bom_refs
        and ref not in tht_refs
        and not ref.startswith(IGNORED_REF_PREFIXES)
    ]
    if unexpected_in_pos:
        sys.exit(
            f"ERROR: Refs in {pos_csv} missing from both jlc_bom.csv and hand_solder_tht.csv: "
            f"{unexpected_in_pos}"
        )

    out = [["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]]
    adjusted = []
    for p in pos_rows:
        ref = p["Ref"].strip()
        if ref not in bom_refs:
            continue
        x, y, rot = float(p["PosX"]), float(p["PosY"]), float(p["Rot"])
        pkg = p["Package"].strip()
        side = p.get("Side", "top").strip().lower()
        layer = "Top" if side in ("top", "front", "f.cu") else "Bottom"

        ox, oy = x, y
        if pkg in CENTROID:
            # pos.csv uses Y-up coordinates; convert KiCad local (Y-down) offset via -dy
            dx, dy = CENTROID[pkg]
            a = math.radians(rot)
            x += dx * math.cos(a) - (-dy) * math.sin(a)
            y += dx * math.sin(a) + (-dy) * math.cos(a)

        rot_add = 0
        for pat, add in ROTATIONS:
            if re.match(pat, pkg):
                rot_add = add
                break
        final_rot = (rot + rot_add) % 360

        if rot_add != 0 or pkg in CENTROID:
            adjusted.append(
                f"  {ref:5s} ({pkg}): ({ox:.2f},{oy:.2f})->({x:.2f},{y:.2f}), "
                f"rot {rot:g} + {rot_add:+d} -> {final_rot:g}"
            )
        out.append([ref, f"{x:.4f}mm", f"{y:.4f}mm", layer, f"{final_rot:g}"])

    with open(HERE / "jlc_cpl.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(out)

    print(f"jlc_cpl.csv: {len(out) - 1} SMD parts written (100% parity with jlc_bom.csv)")
    print(f"Excluded THT refs ({len(tht_refs)}): {sorted(tht_refs)}")
    print(f"Applied rotation/centroid adjustments ({len(adjusted)}):")
    for line in adjusted:
        print(line)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "hardware/exports/pos.csv")
