#!/usr/bin/env python3
"""Build a diffusion-shared GF180 3.3 V 10T dual-read SRAM bitcell.

The cell uses three topology-aware diffusion structures instead of ten
standalone MOS PCells:

* a two-gate PMOS strip sharing the central VDD diffusion,
* two two-gate NMOS strips sharing each Q/QB storage diffusion, and
* a four-gate NMOS read strip sharing both internal read-stack diffusions and
  one central VSS diffusion.

External bitlines use Metal4, horizontal word/power rails use Metal3, and the
two storage-node trunks use Metal2.  The validated PCell implementation is
left untouched as the conservative baseline.
"""

import os

import pya


DBU = 0.001
TOP_NAME = "gf180_sram10t_2r_compact"
OUT_GDS = os.path.join(os.path.dirname(__file__), "gf180_10t_dualread_compact.gds")

# GF180 GDS layer/datatype pairs.
L_NWELL = (21, 0)
L_COMP = (22, 0)
L_POLY = (30, 0)
L_PPLUS = (31, 0)
L_NPLUS = (32, 0)
L_CONTACT = (33, 0)
L_METAL1 = (34, 0)
L_VIA1 = (35, 0)
L_METAL2 = (36, 0)
L_METAL2_LABEL = (36, 10)
L_VIA2 = (38, 0)
L_METAL3 = (42, 0)
L_METAL3_LABEL = (42, 10)
L_VIA3 = (40, 0)
L_METAL4 = (46, 0)
L_METAL4_LABEL = (46, 10)
L_PR_BNDRY = (63, 0)

layout = pya.Layout()
layout.dbu = DBU
top = layout.create_cell(TOP_NAME)

layers = {
    "nwell": layout.layer(*L_NWELL),
    "comp": layout.layer(*L_COMP),
    "poly": layout.layer(*L_POLY),
    "pplus": layout.layer(*L_PPLUS),
    "nplus": layout.layer(*L_NPLUS),
    "contact": layout.layer(*L_CONTACT),
    "metal1": layout.layer(*L_METAL1),
    "via1": layout.layer(*L_VIA1),
    "metal2": layout.layer(*L_METAL2),
    "metal2_label": layout.layer(*L_METAL2_LABEL),
    "via2": layout.layer(*L_VIA2),
    "metal3": layout.layer(*L_METAL3),
    "metal3_label": layout.layer(*L_METAL3_LABEL),
    "via3": layout.layer(*L_VIA3),
    "metal4": layout.layer(*L_METAL4),
    "metal4_label": layout.layer(*L_METAL4_LABEL),
    "pr_bndry": layout.layer(*L_PR_BNDRY),
}


def dbu(value_um):
    return int(round(value_um / DBU))


def box(x1, y1, x2, y2):
    return pya.Box(dbu(x1), dbu(y1), dbu(x2), dbu(y2))


def add(layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def add_text(layer, name, x, y):
    top.shapes(layers[layer]).insert(pya.Text(name, pya.Trans(dbu(x), dbu(y))))


def hwire(layer, x1, x2, y, width=0.40):
    add(layer, min(x1, x2), y - width / 2, max(x1, x2), y + width / 2)


def vwire(layer, x, y1, y2, width=0.40):
    add(layer, x - width / 2, min(y1, y2), x + width / 2, max(y1, y2))


def contact(x, y):
    add("contact", x - 0.11, y - 0.11, x + 0.11, y + 0.11)


def via1(x, y):
    add("via1", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add("metal1", x - 0.19, y - 0.19, x + 0.19, y + 0.19)
    add("metal2", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def via2(x, y):
    add("via2", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add("metal2", x - 0.20, y - 0.20, x + 0.20, y + 0.20)
    add("metal3", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def via3(x, y):
    add("via3", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add("metal3", x - 0.20, y - 0.20, x + 0.20, y + 0.20)
    add("metal4", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def stack_m1_to_m4(x, y):
    via1(x, y)
    via2(x, y)
    via3(x, y)


def diffusion_contact(x, y0, width):
    """Add legal diffusion contacts and a vertical Metal1 landing pad."""
    if width >= 1.0:
        ys = (y0 + 0.35, y0 + width - 0.35)
    else:
        ys = (y0 + width / 2,)
    for y in ys:
        contact(x, y)
    add("metal1", x - 0.19, y0 - 0.01, x + 0.19, y0 + width + 0.01)
    return (x, y0 + width / 2)


def gate(x, y0, width, contact_y):
    """Draw a 0.5 um gate and extend it to a contacted poly landing."""
    add("poly", x - 0.25, min(y0 - 0.22, contact_y - 0.18),
        x + 0.25, max(y0 + width + 0.22, contact_y + 0.18))
    contact(x, contact_y)
    add("metal1", x - 0.19, contact_y - 0.19, x + 0.19, contact_y + 0.19)
    return (x, contact_y)


def implant(kind, x0, y0, x1, y1):
    layer = "nplus" if kind == "n" else "pplus"
    add(layer, x0 - 0.16, y0 - 0.23, x1 + 0.16, y1 + 0.23)


def connect_m1_to_m2_trunk(point, trunk_x):
    x, y = point
    hwire("metal1", x, trunk_x, y, 0.38)
    via1(trunk_x, y)


def connect_m1_to_m3_rail(point, rail_y, via_x=None):
    x, y = point
    vx = x if via_x is None else via_x
    hwire("metal1", x, vx, y, 0.38)
    via1(vx, y)
    vwire("metal2", vx, y, rail_y)
    via2(vx, rail_y)


def connect_m1_to_m4_bus(point, bus_x):
    x, y = point
    hwire("metal1", x, bus_x, y, 0.38)
    stack_m1_to_m4(bus_x, y)


# Cell-level routing tracks.
CELL_X0, CELL_X1 = 0.0, 7.0
CELL_Y0, CELL_Y1 = 0.0, 9.28
RWL0_Y = 0.40
RWL1_Y = 2.70
WL_Y = 3.50
VSS_Y = 5.40
VDD_Y = 9.00
Q_X = 1.70
QB_X = 5.10
BITLINE_X = {"rbl0": 0.34, "bl": 2.55, "br": 4.20, "rbl1": 6.66}

# Horizontal Metal3 word and power rails.
for name, y in (("rwl0", RWL0_Y), ("rwl1", RWL1_Y), ("wl", WL_Y),
                ("vss", VSS_Y), ("vdd", VDD_Y)):
    hwire("metal3", CELL_X0, CELL_X1, y)
    add_text("metal3_label", name, 0.18, y)

# Vertical Metal4 bitline rails.
for name, x in BITLINE_X.items():
    vwire("metal4", x, CELL_Y0, CELL_Y1)
    add_text("metal4_label", name, x, 0.18)

# -------------------------------------------------------------------------
# Four-device dual-read strip:
# RBL0--[Q]--r0n--[RWL0]--VSS--[RWL1]--r1n--[Q]--RBL1
# -------------------------------------------------------------------------
read_x0, read_x1 = 1.02, 5.24
read_y, read_w = 1.20, 0.70
add("comp", read_x0, read_y, read_x1, read_y + read_w)
implant("n", read_x0, read_y, read_x1, read_y + read_w)
read_gates = (1.71, 2.45, 3.81, 4.55)
rbl0_pt = diffusion_contact(1.20, read_y, read_w)
read_vss_pt = diffusion_contact(3.13, read_y, read_w)
rbl1_pt = diffusion_contact(5.06, read_y, read_w)
qg0 = gate(read_gates[0], read_y, read_w, 0.65)
rwl0g = gate(read_gates[1], read_y, read_w, 2.45)
rwl1g = gate(read_gates[2], read_y, read_w, 2.45)
qg1 = gate(read_gates[3], read_y, read_w, 0.65)
hwire("metal1", qg0[0], qg1[0], qg0[1], 0.38)
via1(Q_X, qg0[1])
connect_m1_to_m3_rail(rwl0g, RWL0_Y)
connect_m1_to_m3_rail(rwl1g, RWL1_Y, via_x=4.30)
connect_m1_to_m3_rail(read_vss_pt, VSS_Y, via_x=3.40)
connect_m1_to_m4_bus(rbl0_pt, BITLINE_X["rbl0"])
connect_m1_to_m4_bus(rbl1_pt, BITLINE_X["rbl1"])

# -------------------------------------------------------------------------
# Left NMOS strip: VSS--[QB]--Q--[WL]--BL.
# The first device is 0.8 um wide and the access device is 0.7 um wide.
# -------------------------------------------------------------------------
nw_y = 4.00
add("comp", 0.70, nw_y, 2.04, nw_y + 0.80)
add("comp", 1.06, nw_y + 0.05, 3.10, nw_y + 0.75)
implant("n", 0.70, nw_y, 3.10, nw_y + 0.80)
vss_l_pt = diffusion_contact(0.88, nw_y, 0.80)
q_pt = diffusion_contact(1.90, nw_y, 0.70)
bl_pt = diffusion_contact(2.92, nw_y, 0.70)
qb_gate = gate(1.39, nw_y, 0.80, 5.55)
wl_l_gate = gate(2.41, nw_y + 0.05, 0.70, 3.45)
connect_m1_to_m2_trunk(q_pt, Q_X)
connect_m1_to_m2_trunk(qb_gate, QB_X)
connect_m1_to_m3_rail(wl_l_gate, WL_Y, via_x=4.30)
connect_m1_to_m3_rail(vss_l_pt, VSS_Y)
connect_m1_to_m4_bus(bl_pt, BITLINE_X["bl"])

# Right NMOS strip: BR--[WL]--QB--[Q]--VSS.
add("comp", 3.90, nw_y + 0.05, 5.94, nw_y + 0.75)
add("comp", 4.96, nw_y, 6.30, nw_y + 0.80)
implant("n", 3.90, nw_y, 6.30, nw_y + 0.80)
br_pt = diffusion_contact(4.08, nw_y, 0.70)
qb_pt = diffusion_contact(QB_X, nw_y, 0.70)
vss_r_pt = diffusion_contact(6.12, nw_y, 0.80)
wl_r_gate = gate(4.59, nw_y + 0.05, 0.70, 3.45)
q_gate = gate(5.61, nw_y, 0.80, 6.20)
connect_m1_to_m2_trunk(qb_pt, QB_X)
connect_m1_to_m2_trunk(q_gate, Q_X)
connect_m1_to_m3_rail(wl_r_gate, WL_Y, via_x=4.30)
connect_m1_to_m3_rail(vss_r_pt, VSS_Y)
connect_m1_to_m4_bus(br_pt, BITLINE_X["br"])

# -------------------------------------------------------------------------
# PMOS strip: Q--[QB]--VDD--[Q]--QB.  The enlarged central diffusion allows
# the two outer storage-node contacts to align with the Q/QB Metal2 trunks.
# -------------------------------------------------------------------------
p_x0, p_x1 = 1.72, 5.28
p_y, p_w = 7.30, 1.20
add("comp", p_x0, p_y, p_x1, p_y + p_w)
implant("p", p_x0, p_y, p_x1, p_y + p_w)
add("nwell", 1.29, 6.87, 6.87, 8.93)
p_q_pt = diffusion_contact(1.90, p_y, p_w)
p_vdd_pt = diffusion_contact(3.50, p_y, p_w)
p_qb_pt = diffusion_contact(QB_X, p_y, p_w)
p_qb_gate = gate(2.41, p_y, p_w, 6.82)
p_q_gate = gate(4.59, p_y, p_w, 9.05)
connect_m1_to_m2_trunk(p_q_pt, Q_X)
connect_m1_to_m2_trunk(p_qb_pt, QB_X)
connect_m1_to_m2_trunk(p_qb_gate, QB_X)
connect_m1_to_m2_trunk(p_q_gate, Q_X)
connect_m1_to_m3_rail(p_vdd_pt, VDD_Y)

# Shared substrate tap tied to VSS.
add("comp", 0.19, 5.81, 0.65, 6.27)
add("pplus", 0.03, 5.58, 0.81, 6.50)
sub_pt = diffusion_contact(0.42, 5.81, 0.46)
connect_m1_to_m3_rail(sub_pt, VSS_Y, via_x=0.20)

# Shared N-well tap tied to VDD.
add("comp", 5.99, 7.67, 6.45, 8.13)
add("nplus", 5.83, 7.44, 6.61, 8.36)
nwell_pt = diffusion_contact(6.22, 7.67, 0.46)
connect_m1_to_m3_rail(nwell_pt, VDD_Y)

# Storage-node Metal2 trunks are inserted last so all Via1 landings merge.
vwire("metal2", Q_X, 0.65, 9.05)
vwire("metal2", QB_X, 4.35, 7.90)

add("pr_bndry", CELL_X0, CELL_Y0, CELL_X1, CELL_Y1)
layout.write(OUT_GDS)
print(f"wrote {OUT_GDS}")
print(f"top={TOP_NAME}")
print(f"boundary_um={CELL_X1 - CELL_X0:.3f}x{CELL_Y1 - CELL_Y0:.3f}")
print(f"area_um2={(CELL_X1 - CELL_X0) * (CELL_Y1 - CELL_Y0):.3f}")
