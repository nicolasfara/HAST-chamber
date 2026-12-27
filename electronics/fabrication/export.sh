#!/usr/bin/env bash
# Checks the design and exports the fabrication files.
# Usage: electronics/fabrication/export.sh [output directory]
# Needs KiCad 10 (kicad-cli) and Python 3. The project files are not changed.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "${1:-out}"
out=$(cd "${1:-out}" && pwd)
name=hast-chamber
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Work on a copy: DRC refills the copper zones and saves the board, so the
# Gerbers always contain an up-to-date copper fill.
tar -C "$here/.." --exclude=.history --exclude=production --exclude=out -cf - . | tar -C "$work" -xf -
sch=$work/$name.kicad_sch
pcb=$work/$name.kicad_pcb

# Reports list warnings too, but only errors stop the export.
kicad-cli sch erc --severity-all -o "$out/erc.rpt" "$sch"
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --save-board -o "$out/drc.rpt" "$pcb"
kicad-cli sch erc --severity-error --exit-code-violations -o "$work/erc.rpt" "$sch"
kicad-cli pcb drc --severity-error --schematic-parity --exit-code-violations -o "$work/drc.rpt" "$pcb"

kicad-cli sch export pdf -o "$out/schematic.pdf" "$sch"

layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts
mkdir "$work/gerbers"
kicad-cli pcb export gerbers -l "$layers" --subtract-soldermask --no-x2 --no-netlist -o "$work/gerbers/" "$pcb"
kicad-cli pcb export drill --excellon-separate-th --excellon-oval-format alternate -o "$work/gerbers/" "$pcb"
rm -f "$work"/gerbers/*.gbrjob
rm -f "$out/gerbers.zip"
(cd "$work/gerbers" && python3 -m zipfile -c "$out/gerbers.zip" ./*)

kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,${DNP}' \
  --labels 'Reference,Value,Footprint,LCSC,DNP' --group-by '' -o "$work/bom.csv" "$sch"
kicad-cli pcb export pos --format csv --units mm --side front --smd-only -o "$work/pos.csv" "$pcb"
python3 "$here/jlcpcb.py" "$work/bom.csv" "$work/pos.csv" "$here/jlcpcb_corrections.json" "$out"

# KiCad from nixpkgs names the stock 3D models .stpZ, the official builds .step.
if compgen -G "${KICAD10_3DMODEL_DIR:-/nonexistent}/Resistor_SMD.3dshapes/*.step" >/dev/null; then
  sed -i '/KICAD10_3DMODEL_DIR/s/\.stpZ"/.step"/' "$pcb"
fi
kicad-cli pcb render --side top --quality high -o "$out/pcb.png" "$pcb"
