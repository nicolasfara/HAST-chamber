# Electronics

KiCad project for the HAST chamber control board, targeting JLCPCB fabrication.

| File                     | Content                                      |
|--------------------------|----------------------------------------------|
| `hast-chamber.kicad_pro` | KiCad project                                |
| `hast-chamber.kicad_sch` | Schematic                                    |
| `hast-chamber.kicad_pcb` | PCB layout                                   |
| `hast-chamber.kicad_dru` | JLCPCB design rules ([source][design-rules]) |
| `fabrication/`           | Export script and JLCPCB corrections         |

## CI

Every push runs [`fabrication/export.sh`](fabrication/export.sh) with KiCad 10.
An ERC or DRC error stops the export. The artifacts are:

| File               | Content                                         |
|--------------------|-------------------------------------------------|
| `gerbers.zip`      | Gerber and drill files                          |
| `jlcpcb_bom.csv`   | Bill of materials for the assembly (top, SMD)   |
| `jlcpcb_cpl.csv`   | Positions and rotations for the assembly        |
| `schematic.pdf`    | Schematic                                       |
| `pcb.png`          | Board render                                    |
| `*.rpt`            | ERC and DRC reports, with the warnings          |

To make the same files locally, run `electronics/fabrication/export.sh <directory>`.

JLCPCB draws some parts with another rotation or origin than KiCad.
[`fabrication/jlcpcb_corrections.json`](fabrication/jlcpcb_corrections.json) has the
corrections, by LCSC code. When you replace a part, check if it needs a new entry.

## Ordering

- 4 layers, 135 x 100 mm, 1.6 mm, FR4. Layer order: F.Cu, In1 (GND), In2 (+3V3), B.Cu
- Outer copper **2 oz**, inner copper **1 oz** (not the JLCPCB defaults)
- Via covering: **epoxy filled & capped** (there are vias in the thermal pads)
- Assembly on the top side only. C12 and R43 are not fitted.
- In the assembly preview, check pin 1 of all ICs, J1 and J9. The rotations of U4, U5,
  D2, D3 and C5 are not confirmed.
- Solder by hand: SW1, SW3, SW4, SW5 (bottom); CB1, J2-J8, J11, JP3, K1, F2 (top)
- Buy J5 and J6 separately (not at JLCPCB): right-angle 4-pin PWM fan header, "KF2510 3+1
  90 degrees". The short lock must be on the PCB side, over pins 1-3. If the lock is on the
  top, the pin order is reversed: do not use the part. The header overhangs the edge by 7.6 mm.

[design-rules]: https://github.com/labtroll/KiCad-DesignRules
