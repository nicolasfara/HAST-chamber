#!/usr/bin/env python3
"""Make the JLCPCB assembly files (BOM and CPL) from the KiCad exports.

Usage: jlcpcb.py bom.csv pos.csv jlcpcb_corrections.json output_directory

A part is assembled if it is SMD, on the top side, has an LCSC code and is not
marked DNP. JLCPCB draws some parts with another rotation or origin than KiCad.
The corrections file has one entry for each such LCSC code:
  rotation  degrees to add to the KiCad rotation
  offset    [x, y] in mm, in the axes of the unrotated footprint (y up)
"""
import csv
import json
import math
import re
import sys
from pathlib import Path


def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(bom_path, pos_path, corrections_path, out_dir):
    parts = {r["Reference"]: r for r in read(bom_path)}
    corrections = json.loads(Path(corrections_path).read_text(encoding="utf-8"))

    placed, missing = [], []
    for row in sorted(read(pos_path), key=lambda r: natural(r["Ref"])):
        part = parts.get(row["Ref"])
        if part is None or part["DNP"]:
            continue
        if part["LCSC"]:
            placed.append((row, part))
        elif not row["Ref"].startswith(("TP", "JP")):
            missing.append(row["Ref"])
    if missing:
        sys.exit("SMD parts with no LCSC code: " + ", ".join(missing))
    if not placed:
        sys.exit("No parts to assemble")

    used = {part["LCSC"] for _, part in placed}
    for code in sorted(set(corrections) - used):
        print(f"warning: correction for {code} is not used", file=sys.stderr)

    out = Path(out_dir)
    with open(out / "jlcpcb_cpl.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row, part in placed:
            fix = corrections.get(part["LCSC"], {})
            dx, dy = fix.get("offset", (0, 0))
            angle = float(row["Rot"])
            a = math.radians(angle)
            x = float(row["PosX"]) + dx * math.cos(a) - dy * math.sin(a)
            y = float(row["PosY"]) + dx * math.sin(a) + dy * math.cos(a)
            rotation = (angle + fix.get("rotation", 0)) % 360
            w.writerow([row["Ref"], f"{x:.4f}mm", f"{y:.4f}mm", "Top", f"{rotation:g}"])

    groups = {}
    for row, part in placed:
        groups.setdefault(part["LCSC"], []).append((row["Ref"], part))
    with open(out / "jlcpcb_bom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for code, items in groups.items():
            part = items[0][1]
            w.writerow([part["Value"], ",".join(r for r, _ in items),
                        part["Footprint"].split(":")[-1], code])
    print(f"{len(placed)} parts to assemble, {len(groups)} LCSC codes")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
