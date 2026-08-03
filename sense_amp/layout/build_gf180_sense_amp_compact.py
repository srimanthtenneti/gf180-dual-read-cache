#!/usr/bin/env python3
"""Build a folded, two-row GF180 layout of the selected latch sense amp."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pya


HERE = Path(__file__).resolve().parent
PDK_ROOT = Path(
    os.environ.get(
        "GF180_PDK_ROOT",
        "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
        "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD",
    )
)
sys.path.insert(0, str(PDK_ROOT / "libs.tech/klayout/tech/pymacros"))

from klayout_api_cells import gf180mcu_klayoutapi  # noqa: E402


DBU = 0.001
L_NWELL = (21, 0)
L_POLY = (30, 0)
L_CONTACT = (33, 0)
L_METAL1 = (34, 0)
L_VIA1 = (35, 0)
L_METAL2 = (36, 0)
L_VIA2 = (38, 0)
L_VIA3 = (40, 0)
L_METAL3 = (42, 0)
L_METAL3_LABEL = (42, 10)
L_METAL4 = (46, 0)
L_PR_BNDRY = (63, 0)


def dbu(value_um: float) -> int:
    return int(round(value_um / DBU))


def box(x1: float, y1: float, x2: float, y2: float) -> pya.Box:
    return pya.Box(dbu(x1), dbu(y1), dbu(x2), dbu(y2))


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def add_text(top, layers, name, x, y):
    top.shapes(layers["metal3_label"]).insert(
        pya.Text(name, pya.Trans(dbu(x), dbu(y)))
    )


def add_m1_m2(top, layers, x, y):
    add(top, layers, "via1", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add(top, layers, "metal2", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def connect_m2_to_bus(top, layers, x, y, bus_y):
    add_m1_m2(top, layers, x, y)
    add(top, layers, "metal2", x - 0.20, min(y, bus_y) - 0.20,
        x + 0.20, max(y, bus_y) + 0.20)
    add(top, layers, "via2", x - 0.13, bus_y - 0.13,
        x + 0.13, bus_y + 0.13)


def add_m1_to_m4_stack(top, layers, x, y):
    add_m1_m2(top, layers, x, y)
    add(top, layers, "via2", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add(top, layers, "metal3", x - 0.20, y - 0.20, x + 0.20, y + 0.20)
    add(top, layers, "via3", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add(top, layers, "metal4", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def connect_m4_to_bus(top, layers, x, y, bus_y):
    add_m1_to_m4_stack(top, layers, x, y)
    add(top, layers, "metal4", x - 0.20, min(y, bus_y) - 0.20,
        x + 0.20, max(y, bus_y) + 0.20)
    add(top, layers, "via3", x - 0.13, bus_y - 0.13,
        x + 0.13, bus_y + 0.13)


def place_folded_device(layout, top, layers, record, x, base_y, buses, route_layer):
    name, kind, total_width, length, fingers, left_net, gate_net, right_net, bulk_net = record
    finger_width = total_width / fingers
    device = layout.create_cell(
        "pfet" if kind == "p" else "nfet",
        "gf180mcu_klayoutapi",
        {
            "volt": "3.3V",
            "bulk": "Bulk Tie" if bulk_net else "None",
            "w": finger_width,
            "l": length,
            "ld": 0.44,
            "nf": fingers,
            "grw": 0.36,
            "deepnwell": False,
            "pcmpgr": False,
        },
    )
    if device is None:
        raise RuntimeError(f"failed to create {name}")
    top.insert(pya.CellInstArray(device.cell_index(), pya.Trans(dbu(x), dbu(base_y))))

    connect = connect_m4_to_bus if route_layer == "metal4" else connect_m2_to_bus
    terminal_y = base_y + finger_width / 2

    # GF180 PCell diffusion terminals alternate at 0.8 um pitch.  Even
    # terminals are tied together as left_net and odd terminals as right_net,
    # preserving the original effective W/L with shared diffusion.
    for index in range(fingers + 1):
        terminal_x = x + 0.18 + 0.80 * index
        net = left_net if index % 2 == 0 else right_net
        connect(top, layers, terminal_x, terminal_y, buses[net])

    # Strap every poly finger below active and use a routing lane to the right.
    gate_y = base_y - 0.60
    gate_centers = [x + 0.58 + 0.80 * index for index in range(fingers)]
    for gate_x in gate_centers:
        add(top, layers, "poly", gate_x - length / 2, gate_y - 0.18,
            gate_x + length / 2, base_y + 0.04)
    add(top, layers, "poly", gate_centers[0] - 0.18, gate_y - 0.18,
        gate_centers[-1] + 0.18, gate_y + 0.18)
    add(top, layers, "contact", gate_centers[0] - 0.11, gate_y - 0.11,
        gate_centers[0] + 0.11, gate_y + 0.11)

    active_span = 1.16 + 0.80 * (fingers - 1)
    gate_drop_x = x + active_span + 0.52
    add(top, layers, "metal1", gate_centers[0] - 0.20, gate_y - 0.20,
        gate_drop_x + 0.20, gate_y + 0.20)
    connect(top, layers, gate_drop_x, gate_y, buses[gate_net])

    if bulk_net:
        bulk_x = x - 0.54
        connect(top, layers, bulk_x, terminal_y, buses[bulk_net])


def build_compact_sense_amp():
    top_name = "gf180_se_latch_sa_compact"
    layout = pya.Layout()
    layout.dbu = DBU
    top = layout.create_cell(top_name)
    layers = {
        "nwell": layout.layer(*L_NWELL),
        "poly": layout.layer(*L_POLY),
        "contact": layout.layer(*L_CONTACT),
        "metal1": layout.layer(*L_METAL1),
        "via1": layout.layer(*L_VIA1),
        "metal2": layout.layer(*L_METAL2),
        "via2": layout.layer(*L_VIA2),
        "via3": layout.layer(*L_VIA3),
        "metal3": layout.layer(*L_METAL3),
        "metal3_label": layout.layer(*L_METAL3_LABEL),
        "metal4": layout.layer(*L_METAL4),
        "pr_bndry": layout.layer(*L_PR_BNDRY),
    }
    buses = {
        name: 0.55 + 0.70 * index
        for index, name in enumerate(
            ("vss", "vdd", "rbl", "rbl_ref", "sen", "dout", "dout_b", "sn", "snb", "ntail")
        )
    }
    external = {"vss", "vdd", "rbl", "rbl_ref", "sen", "dout", "dout_b"}
    for net, y in buses.items():
        add(top, layers, "metal3", 0.10, y - 0.20, 22.90, y + 0.20)
        if net in external:
            add_text(top, layers, net, 0.30, y)

    # PMOS row is a strict mirror about x=11.48 um and uses M4 drops.
    pmos = (
        (1.00, ("Moutp", "p", 4.00, 0.28, 2, "dout", "sn", "vdd", "vdd")),
        (4.80, ("Msample_data", "p", 3.00, 0.28, 2, "sn", "sen", "rbl", "vdd")),
        (8.60, ("Mlp0", "p", 4.00, 0.28, 2, "sn", "snb", "vdd", "vdd")),
        (12.40, ("Mlp1", "p", 4.00, 0.28, 2, "snb", "sn", "vdd", "vdd")),
        (16.20, ("Msample_ref", "p", 3.00, 0.28, 2, "snb", "sen", "rbl_ref", "vdd")),
        (20.00, ("Moutbp", "p", 4.00, 0.28, 2, "dout_b", "snb", "vdd", "vdd")),
    )
    for x, record in pmos:
        place_folded_device(layout, top, layers, record, x, 11.15, buses, "metal4")

    # NMOS row mirrors the data/reference halves around the six-finger tail.
    nmos = (
        (1.90, ("Moutn", "n", 2.00, 0.28, 1, "dout", "sn", "vss", "vss")),
        (6.30, ("Mln0", "n", 2.00, 0.28, 1, "sn", "snb", "ntail", None)),
        (8.90, ("Mtail", "n", 12.00, 0.28, 6, "ntail", "sen", "vss", None)),
        (15.50, ("Mln1", "n", 2.00, 0.28, 1, "snb", "sn", "ntail", None)),
        (19.90, ("Moutbn", "n", 2.00, 0.28, 1, "dout_b", "snb", "vss", "vss")),
    )
    for x, record in nmos:
        place_folded_device(layout, top, layers, record, x, 7.90, buses, "metal2")

    top.flatten(1)
    # All PMOS bulks are VDD.  Merge their otherwise closely spaced PCell
    # wells into one equipotential well instead of paying 0.6 um gaps.
    add(top, layers, "nwell", 0.40, 10.70, 22.60, 13.60)
    add(top, layers, "pr_bndry", 0.0, 0.0, 23.00, 14.00)
    output = HERE / "gf180_se_latch_sa_compact.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print(f"top={top_name} boundary_um=23.000x14.000 area_um2=322.000")


gf180mcu_klayoutapi()
build_compact_sense_amp()
