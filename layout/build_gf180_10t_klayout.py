#!/usr/bin/env python3
"""Build a connected GF180 10T dual-read SRAM bitcell with PDK MOS PCells.

The device row is deliberately regular.  Each source, gate, drain, and explicit
well/substrate tie rises on a private Metal2 column to a named Metal3 bus.  This
makes connectivity auditable and provides a conservative, reproducible first
LVS-clean implementation before diffusion-sharing compaction.
"""

import os
import sys

import pya


PDK_ROOT = os.environ.get(
    "GF180_PDK_ROOT",
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD",
)
PCELL_ROOT = os.path.join(PDK_ROOT, "libs.tech/klayout/tech/pymacros")
sys.path.insert(0, PCELL_ROOT)

from klayout_api_cells import gf180mcu_klayoutapi  # noqa: E402


DBU = 0.001
TOP_NAME = "gf180_sram10t_2r"
DEVICE_Y = 12.5
PITCH_X = 3.3

# GDS layer/datatype pairs from the GF180 PDK.
L_POLY = (30, 0)
L_CONTACT = (33, 0)
L_METAL1 = (34, 0)
L_VIA1 = (35, 0)
L_METAL2 = (36, 0)
L_VIA2 = (38, 0)
L_METAL3 = (42, 0)
L_METAL3_LABEL = (42, 10)
L_PR_BNDRY = (63, 0)

BUS_NETS = [
    "vss",
    "vdd",
    "bl",
    "br",
    "wl",
    "rbl0",
    "rwl0",
    "rbl1",
    "rwl1",
    "q",
    "qb",
    "r0n",
    "r1n",
]
BUS_Y = {net: 0.7 + 0.8 * idx for idx, net in enumerate(BUS_NETS)}
PORT_NETS = {"bl", "br", "rbl0", "rbl1", "wl", "rwl0", "rwl1", "vdd", "vss"}

# name, type, width, drain/left, gate, source/right, explicit bulk tie
DEVICES = [
    ("Mpu0", "p", 1.20, "q", "qb", "vdd", "vdd"),
    ("Mpu1", "p", 1.20, "qb", "q", "vdd", "vdd"),
    ("Mpd0", "n", 0.80, "q", "qb", "vss", "vss"),
    ("Mpd1", "n", 0.80, "qb", "q", "vss", None),
    ("Mwa0", "n", 0.70, "q", "wl", "bl", None),
    ("Mwa1", "n", 0.70, "qb", "wl", "br", "vss"),
    ("Mr0a", "n", 0.70, "r0n", "rwl0", "vss", None),
    ("Mr0b", "n", 0.70, "rbl0", "q", "r0n", None),
    ("Mr1a", "n", 0.70, "r1n", "rwl1", "vss", None),
    ("Mr1b", "n", 0.70, "rbl1", "q", "r1n", "vss"),
]


def to_dbu(value_um):
    return int(round(value_um / DBU))


def box_um(x1, y1, x2, y2):
    return pya.Box(to_dbu(x1), to_dbu(y1), to_dbu(x2), to_dbu(y2))


def add_box(cell, layer, x1, y1, x2, y2):
    cell.shapes(layer).insert(box_um(x1, y1, x2, y2))


def add_via_stack(cell, layers, x, y):
    """Add M1/V1/M2 at (x,y); M2 continues vertically to the bus."""
    add_box(cell, layers["via1"], x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add_box(cell, layers["metal2"], x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def connect_to_bus(cell, layers, x, y, net):
    """Rise from existing M1 at (x,y) to the named horizontal M3 bus."""
    by = BUS_Y[net]
    add_via_stack(cell, layers, x, y)
    add_box(cell, layers["metal2"], x - 0.20, min(y, by) - 0.20,
            x + 0.20, max(y, by) + 0.20)
    add_box(cell, layers["via2"], x - 0.13, by - 0.13, x + 0.13, by + 0.13)


gf180mcu_klayoutapi()
layout = pya.Layout()
layout.dbu = DBU
top = layout.create_cell(TOP_NAME)
layers = {
    "poly": layout.layer(*L_POLY),
    "contact": layout.layer(*L_CONTACT),
    "metal1": layout.layer(*L_METAL1),
    "via1": layout.layer(*L_VIA1),
    "metal2": layout.layer(*L_METAL2),
    "via2": layout.layer(*L_VIA2),
    "metal3": layout.layer(*L_METAL3),
    "metal3_label": layout.layer(*L_METAL3_LABEL),
    "pr_bndry": layout.layer(*L_PR_BNDRY),
}

device_records = []
for idx, (name, kind, width, left_net, gate_net, right_net, bulk_net) in enumerate(DEVICES):
    x = 2.0 + idx * PITCH_X
    bulk = "Bulk Tie" if bulk_net is not None else "None"
    pcell_name = "pfet" if kind == "p" else "nfet"
    device = layout.create_cell(
        pcell_name,
        "gf180mcu_klayoutapi",
        {
            "volt": "3.3V",
            "bulk": bulk,
            "w": width,
            "l": 0.50,
            "ld": 0.44,
            "nf": 1,
            "grw": 0.36,
            "deepnwell": False,
            "pcmpgr": False,
        },
    )
    if device is None:
        raise RuntimeError(f"failed to create {name} PCell")
    top.insert(pya.CellInstArray(device.cell_index(), pya.Trans(to_dbu(x), to_dbu(DEVICE_Y))))
    device_records.append((name, x, width, left_net, gate_net, right_net, bulk_net))

# Flatten the generated transistor variants so the GDS is self-contained.
top.flatten(1)

# Metal3 buses.  Every external and internal node is explicitly named once.
x_min = 0.4
x_max = 2.0 + (len(DEVICES) - 1) * PITCH_X + 2.5
for net, y in BUS_Y.items():
    width = 0.40
    add_box(top, layers["metal3"], x_min, y - width / 2, x_max, y + width / 2)
    if net in PORT_NETS:
        top.shapes(layers["metal3_label"]).insert(
            pya.Text(net, pya.Trans(to_dbu(x_min + 0.25), to_dbu(y)))
        )

# Device terminal and gate connections.
for name, x, width, left_net, gate_net, right_net, bulk_net in device_records:
    terminal_y = DEVICE_Y + width / 2
    left_x = x + 0.18
    right_x = x + 1.20
    gate_x = x + 0.69
    gate_drop_x = x + 2.00
    gate_y = DEVICE_Y - 0.60

    connect_to_bus(top, layers, left_x, terminal_y, left_net)
    connect_to_bus(top, layers, right_x, terminal_y, right_net)

    # Legal poly-to-M1 contact below the active region, followed by a short M1
    # jog to a private M2 column.  The jog avoids tight M2 spacing among D/G/S.
    add_box(top, layers["poly"], gate_x - 0.25, gate_y - 0.18,
            gate_x + 0.25, DEVICE_Y - 0.20)
    add_box(top, layers["contact"], gate_x - 0.11, gate_y - 0.11,
            gate_x + 0.11, gate_y + 0.11)
    add_box(top, layers["metal1"], gate_x - 0.25, gate_y - 0.25,
            gate_drop_x + 0.25, gate_y + 0.25)
    add_via_stack(top, layers, gate_drop_x, gate_y)
    by = BUS_Y[gate_net]
    add_box(top, layers["metal2"], gate_drop_x - 0.20, by - 0.20,
            gate_drop_x + 0.20, gate_y + 0.20)
    add_box(top, layers["via2"], gate_drop_x - 0.13, by - 0.13,
            gate_drop_x + 0.13, by + 0.13)

    if bulk_net is not None:
        bulk_x = x - 0.54
        connect_to_bus(top, layers, bulk_x, terminal_y, bulk_net)

# A macro boundary for later OpenLane integration; it has no electrical role.
boundary_x1 = 0.0
boundary_y1 = 0.0
boundary_x2 = x_max + 0.4
boundary_y2 = DEVICE_Y + 1.85
add_box(top, layers["pr_bndry"], boundary_x1, boundary_y1, boundary_x2, boundary_y2)

output = os.path.join(os.path.dirname(__file__), "gf180_10t_dualread_klayout.gds")
layout.write(output)
print(f"wrote {output}")
print(f"top={TOP_NAME}")
print(f"boundary_um={boundary_x2:.3f}x{boundary_y2:.3f}")
print(f"area_um2={boundary_x2 * boundary_y2:.3f}")
