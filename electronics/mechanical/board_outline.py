"""Generate the HAST-chamber main PCB outline as DXF files for KiCad import.

All coordinates are in mm, seen from the TOP (F.Cu, component) side, origin at
the bottom-left corner of the board, Y up (KiCad flips Y on import).

The 4DLCD-35480320-RTP display is glued on the BOTTOM (B, empty) side, in
landscape orientation. Seen from the display side, its FPC exits on the LEFT;
seen from the top side (this drawing) the display is mirrored, so the FPC slot
is near the RIGHT edge. The FPC bends 90 deg through the slot and lies flat on
the component side, where the 40p 0.5 mm FPC connector goes.

Display data: 4DLCD-35480320-IPS Series datasheet R1.3, page 8 (RTP drawing).

FPC / J1 (checked 2026-12-25):
- front view, FPC down: pin 1 on the left -> on the top side FPC pin 1 is at
  +Y (y ~ 61.5), pin 40 at -Y (y ~ 42.0); the 180 deg fold keeps the Y order.
- tail contacts are on the glass side (checked on the part), so after the fold
  they face UP: J1 must be a TOP-contact ZIF, Hirose FH12A-40S-0.5SH(55).
- J1 (FH12 land, rot 90, entry toward the slot) has pad 1 at -Y, so pad n
  carries display pin 41-n: symbol HAST:FH12A_40P_FPC_Reversed.
- J1 placed for the nominal 23.5 mm tail: ~4.9 mm used by slot + bends,
  ~18.6 mm on the top side, FPC end ~3.5 mm inside the connector.

Run:  nix shell --impure --expr 'with import <nixpkgs> {}; python3.withPackages (p: [p.ezdxf])' \
        -c python3 board_outline.py
"""

from pathlib import Path

import ezdxf

OUT = Path(__file__).parent

# --- Board -------------------------------------------------------------------
# Sized from the footprints in hast-chamber.kicad_pcb (2026-12-25): ~5300 mm2 of
# real courtyard (ESP32 antenna keep-out excluded), ~2600 mm2 of it THT.
# THT leads stick out of the bottom side, so no THT part may sit inside the LCM
# outline: THT goes in the bands around the display.
#   left band  (~43 mm): encoder, UI buttons, USB-C, UART; ESP32 in its top
#                        corner with the antenna on the TOP edge
#   top band   (~28 mm): ESP32 (left), relay K1, 12 V terminal blocks, fuse F2,
#                        heater stage
#   bottom band (~17 mm): PT100 / thermostat / fan / I2C / UART / USB connectors
#   right band  (~9 mm): FPC slot + J1
# Target: courtyard fill <= ~45 % of the top side.
BOARD_W = 135.0
BOARD_H = 100.0
CORNER_R = 3.0
BAND_RIGHT = 9.0  # board right edge to the LCM FPC edge
BAND_BOTTOM = 17.0  # board bottom edge to the LCM edge

# --- Mounting holes (M3, footprint placed by hand in KiCad) -------------------
HOLE_INSET = 4.0  # centroid distance from both edges
# The top-left hole is moved down, out of the ESP32 antenna keep-out strip.
HOLES = [
    (HOLE_INSET, HOLE_INSET),
    (BOARD_W - HOLE_INSET, HOLE_INSET),
    (HOLE_INSET, 86.0),
    (BOARD_W - HOLE_INSET, BOARD_H - HOLE_INSET),
]
MARKER_ARM = 1.5  # half length of the centroid cross

# --- Display (datasheet values, portrait: W = short side, H = long side) -----
LCM_W = 54.66
LCM_H = 82.94
AA_W = 48.96
AA_H = 73.44
AA_TOP = 2.45  # AA to LCM edge, side opposite to the FPC
AA_SIDE = 2.85  # AA to LCM edge, long sides
AA_FPC = LCM_H - AA_H - AA_TOP  # 7.05, FPC side
FPC_WIDE = (7.1, 49.6)  # wide FPC section, from LCM left edge (front view), measured
FPC_TAIL = (9.7, 9.7 + 20.5)  # 40p tail, from LCM left edge (front view)
FPC_LEN = 23.5  # +/-5, from glass edge to tail end

# Display placement (top view): FPC edge of the LCM is at x = DISP_FPC_X
DISP_FPC_X = BOARD_W - BAND_RIGHT
DISP_X0 = DISP_FPC_X - LCM_H  # opposite edge
DISP_Y0 = BAND_BOTTOM
DISP_Y1 = DISP_Y0 + LCM_W
DISP_CY = (DISP_Y0 + DISP_Y1) / 2

# --- FPC slot ------------------------------------------------------------------
SLOT_W = 3.5  # across the FPC (X)
SLOT_UNDER = 0.5  # how much the slot goes under the LCM edge
SLOT_LEN = 49.0  # along Y incl. rounded ends, centred on the display: covers
#                  the wide FPC section (7.1..49.6) with >= 2 mm on each side,
#                  whichever way the display is mirrored
SLOT_X0 = DISP_FPC_X - SLOT_UNDER
SLOT_X1 = SLOT_X0 + SLOT_W
SLOT_CY = DISP_CY
SLOT_Y0 = SLOT_CY - SLOT_LEN / 2
SLOT_Y1 = SLOT_CY + SLOT_LEN / 2

# --- Encoder keep-out on the display side (EC11-like, THT) --------------------
ENC_C = (15.0, DISP_CY)  # shaft; UI buttons in a column at x = 33, level with it
ENC_SIZE = 14.0

# --- ESP32-S3-WROOM-1 antenna (module edge flush with the top board edge) -----
# Espressif keep-out: no copper on any layer, no metal, beside the antenna
# (+/-24 mm from the module centre line, 6 mm deep) -- KiCad footprint courtyard.
ESP_CX = 22.0
ANT_DEPTH = 6.0
ANT_HALF = 24.0


def rounded_rect(msp, x0, y0, x1, y1, r, layer):
    """Closed rectangle with tangent corner arcs, as lines + arcs."""
    msp.add_line((x0 + r, y0), (x1 - r, y0), dxfattribs={"layer": layer})
    msp.add_line((x1, y0 + r), (x1, y1 - r), dxfattribs={"layer": layer})
    msp.add_line((x1 - r, y1), (x0 + r, y1), dxfattribs={"layer": layer})
    msp.add_line((x0, y1 - r), (x0, y0 + r), dxfattribs={"layer": layer})
    a = {"layer": layer}
    msp.add_arc((x1 - r, y0 + r), r, 270, 0, dxfattribs=a)
    msp.add_arc((x1 - r, y1 - r), r, 0, 90, dxfattribs=a)
    msp.add_arc((x0 + r, y1 - r), r, 90, 180, dxfattribs=a)
    msp.add_arc((x0 + r, y0 + r), r, 180, 270, dxfattribs=a)


def rect(msp, x0, y0, x1, y1, layer):
    msp.add_lwpolyline(
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        close=True,
        dxfattribs={"layer": layer},
    )


def draw_edge_cuts(msp):
    rounded_rect(msp, 0, 0, BOARD_W, BOARD_H, CORNER_R, "EDGE_CUTS")
    draw_slot(msp)


def draw_slot(msp):
    """Obround FPC slot, long axis along Y."""
    r = SLOT_W / 2
    cx = (SLOT_X0 + SLOT_X1) / 2
    a = {"layer": "EDGE_CUTS"}
    msp.add_line((SLOT_X0, SLOT_Y0 + r), (SLOT_X0, SLOT_Y1 - r), dxfattribs=a)
    msp.add_line((SLOT_X1, SLOT_Y0 + r), (SLOT_X1, SLOT_Y1 - r), dxfattribs=a)
    msp.add_arc((cx, SLOT_Y1 - r), r, 0, 180, dxfattribs=a)
    msp.add_arc((cx, SLOT_Y0 + r), r, 180, 360, dxfattribs=a)


def draw_markers(msp):
    a = {"layer": "MOUNT_MARKERS"}
    for x, y in HOLES:
        msp.add_line((x - MARKER_ARM, y), (x + MARKER_ARM, y), dxfattribs=a)
        msp.add_line((x, y - MARKER_ARM), (x, y + MARKER_ARM), dxfattribs=a)
        msp.add_point((x, y), dxfattribs=a)


def draw_display_ref(msp):
    L = "DISPLAY_REF"
    # LCM outline (bottom side, mirrored)
    rect(msp, DISP_X0, DISP_Y0, DISP_FPC_X, DISP_Y1, L)
    # active area: AA_FPC from the FPC edge, AA_TOP from the opposite edge
    rect(
        msp,
        DISP_X0 + AA_TOP,
        DISP_Y0 + AA_SIDE,
        DISP_FPC_X - AA_FPC,
        DISP_Y1 - AA_SIDE,
        L,
    )
    # FPC tail path on the component side (indicative). In landscape the front
    # view "from LCM left edge" maps to "down from the LCM top edge" here.
    t0 = DISP_Y1 - FPC_TAIL[1]
    t1 = DISP_Y1 - FPC_TAIL[0]
    # usable length after the bend: ~FPC_LEN - exit height - PCB - bend allowance
    tail_reach = FPC_LEN - 2.0 - 1.6 - 1.5
    rect(msp, SLOT_X0 - tail_reach, t0, SLOT_X0, t1, "FPC_TAIL_REF")
    # Encoder keep-out on the display side
    h = ENC_SIZE / 2
    rect(msp, ENC_C[0] - h, ENC_C[1] - h, ENC_C[0] + h, ENC_C[1] + h, "ENCODER_REF")
    m = 1.5
    msp.add_line((ENC_C[0] - m, ENC_C[1]), (ENC_C[0] + m, ENC_C[1]), dxfattribs={"layer": "ENCODER_REF"})
    msp.add_line((ENC_C[0], ENC_C[1] - m), (ENC_C[0], ENC_C[1] + m), dxfattribs={"layer": "ENCODER_REF"})
    # ESP32 antenna keep-out strip along the top edge (clipped to the board)
    rect(
        msp,
        max(0.0, ESP_CX - ANT_HALF),
        BOARD_H - ANT_DEPTH,
        ESP_CX + ANT_HALF,
        BOARD_H,
        "ANTENNA_REF",
    )


def new_doc():
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$MEASUREMENT"] = 1
    for name, color in [
        ("EDGE_CUTS", 3),
        ("MOUNT_MARKERS", 1),
        ("DISPLAY_REF", 5),
        ("FPC_TAIL_REF", 6),
        ("ENCODER_REF", 2),
        ("ANTENNA_REF", 4),
    ]:
        doc.layers.add(name, color=color)
    return doc


def save(name, *drawers):
    doc = new_doc()
    msp = doc.modelspace()
    for d in drawers:
        d(msp)
    doc.saveas(OUT / name)
    return doc


if __name__ == "__main__":
    save("board_edge-cuts.dxf", draw_edge_cuts)
    save("board_fpc-slot.dxf", draw_slot)  # slot only, for a board whose outline exists
    save("board_mounting-markers.dxf", draw_markers)
    save("board_display-ref.dxf", draw_display_ref)
    save("board_all.dxf", draw_edge_cuts, draw_markers, draw_display_ref)
    print(f"board {BOARD_W} x {BOARD_H}, corner R{CORNER_R}")
    print(f"LCM  x {DISP_X0:.2f}..{DISP_FPC_X:.2f}  y {DISP_Y0:.2f}..{DISP_Y1:.2f}")
    print(f"slot x {SLOT_X0:.2f}..{SLOT_X1:.2f}  y {SLOT_Y0:.2f}..{SLOT_Y1:.2f}")
    print(f"holes {HOLES}")
    print(
        f"bands  left {DISP_X0:.2f}  right {BOARD_W - DISP_FPC_X:.2f}"
        f"  bottom {DISP_Y0:.2f}  top {BOARD_H - DISP_Y1:.2f}"
    )
