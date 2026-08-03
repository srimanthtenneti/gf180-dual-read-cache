#!/usr/bin/env python3
"""Build GF180 PCell layouts for the selected sense amp and replica reference."""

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
L_POLY = (30, 0)
L_CONTACT = (33, 0)
L_METAL1 = (34, 0)
L_VIA1 = (35, 0)
L_METAL2 = (36, 0)
L_VIA2 = (38, 0)
L_METAL3 = (42, 0)
L_METAL3_LABEL = (42, 10)
L_PR_BNDRY = (63, 0)


def dbu(value_um: float) -> int:
    return int(round(value_um / DBU))


def box(x1: float, y1: float, x2: float, y2: float) -> pya.Box:
    return pya.Box(dbu(x1), dbu(y1), dbu(x2), dbu(y2))


def new_layout(top_name: str):
    layout = pya.Layout()
    layout.dbu = DBU
    top = layout.create_cell(top_name)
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
    return layout, top, layers


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def add_text(top, layers, name, x, y):
    top.shapes(layers["metal3_label"]).insert(
        pya.Text(name, pya.Trans(dbu(x), dbu(y)))
    )


def add_m1_m2_via(top, layers, x, y):
    add(top, layers, "via1", x - 0.13, y - 0.13, x + 0.13, y + 0.13)
    add(top, layers, "metal2", x - 0.20, y - 0.20, x + 0.20, y + 0.20)


def connect_to_bus(top, layers, x, y, bus_y):
    add_m1_m2_via(top, layers, x, y)
    add(top, layers, "metal2", x - 0.20, min(y, bus_y) - 0.20,
        x + 0.20, max(y, bus_y) + 0.20)
    add(top, layers, "via2", x - 0.13, bus_y - 0.13,
        x + 0.13, bus_y + 0.13)


def place_device(layout, top, layers, record, x, base_y, buses):
    name, kind, width, length, left_net, gate_net, right_net, bulk_net = record
    pcell_name = "pfet" if kind == "p" else "nfet"
    device = layout.create_cell(
        pcell_name,
        "gf180mcu_klayoutapi",
        {
            "volt": "3.3V",
            "bulk": "Bulk Tie" if bulk_net else "None",
            "w": width,
            "l": length,
            "ld": 0.44,
            "nf": 1,
            "grw": 0.36,
            "deepnwell": False,
            "pcmpgr": False,
        },
    )
    if device is None:
        raise RuntimeError(f"failed to create {name}")
    top.insert(pya.CellInstArray(device.cell_index(), pya.Trans(dbu(x), dbu(base_y))))

    left_x = x + 0.18
    right_x = x + 0.18 + 0.44 + length + 0.08
    terminal_y = base_y + width / 2
    gate_x = x + 0.44 + length / 2
    gate_y = base_y - 0.60
    gate_drop_x = x + 1.90

    connect_to_bus(top, layers, left_x, terminal_y, buses[left_net])
    connect_to_bus(top, layers, right_x, terminal_y, buses[right_net])

    # Extend the generated gate to a contacted poly landing below active.
    add(top, layers, "poly", gate_x - length / 2, gate_y - 0.18,
        gate_x + length / 2, base_y + 0.04)
    add(top, layers, "poly", gate_x - 0.18, gate_y - 0.18,
        gate_x + 0.18, gate_y + 0.18)
    add(top, layers, "contact", gate_x - 0.11, gate_y - 0.11,
        gate_x + 0.11, gate_y + 0.11)
    add(top, layers, "metal1", gate_x - 0.20, gate_y - 0.20,
        gate_drop_x + 0.20, gate_y + 0.20)
    add_m1_m2_via(top, layers, gate_drop_x, gate_y)
    add(top, layers, "metal2", gate_drop_x - 0.20,
        buses[gate_net] - 0.20, gate_drop_x + 0.20, gate_y + 0.20)
    add(top, layers, "via2", gate_drop_x - 0.13, buses[gate_net] - 0.13,
        gate_drop_x + 0.13, buses[gate_net] + 0.13)

    if bulk_net:
        bulk_x = x - 0.54
        connect_to_bus(top, layers, bulk_x, terminal_y, buses[bulk_net])


def build_sense_amp():
    top_name = "gf180_se_latch_sa"
    layout, top, layers = new_layout(top_name)
    buses = {
        name: 0.60 + 0.80 * index
        for index, name in enumerate(
            ("vss", "vdd", "rbl", "rbl_ref", "sen", "dout", "dout_b", "sn", "snb", "ntail")
        )
    }
    external = {"vss", "vdd", "rbl", "rbl_ref", "sen", "dout", "dout_b"}
    x0, x1 = 0.10, 38.20
    for net, y in buses.items():
        add(top, layers, "metal3", x0, y - 0.20, x1, y + 0.20)
        if net in external:
            add_text(top, layers, net, 0.35, y)

    # Symmetric ordering around Mtail.  Source/drain orientation is chosen so
    # that the left and right halves are topological mirror images.
    devices = [
        ("Moutn", "n", 2.00, 0.28, "dout", "sn", "vss", "vss"),
        ("Moutp", "p", 4.00, 0.28, "dout", "sn", "vdd", "vdd"),
        ("Msample_data", "p", 3.00, 0.28, "sn", "sen", "rbl", "vdd"),
        ("Mln0", "n", 2.00, 0.28, "sn", "snb", "ntail", None),
        ("Mlp0", "p", 4.00, 0.28, "sn", "snb", "vdd", "vdd"),
        ("Mtail", "n", 12.00, 0.28, "ntail", "sen", "vss", None),
        ("Mlp1", "p", 4.00, 0.28, "snb", "sn", "vdd", "vdd"),
        ("Mln1", "n", 2.00, 0.28, "snb", "sn", "ntail", None),
        ("Msample_ref", "p", 3.00, 0.28, "snb", "sen", "rbl_ref", "vdd"),
        ("Moutbp", "p", 4.00, 0.28, "dout_b", "snb", "vdd", "vdd"),
        ("Moutbn", "n", 2.00, 0.28, "dout_b", "snb", "vss", "vss"),
    ]
    base_y = 9.20
    for index, record in enumerate(devices):
        place_device(layout, top, layers, record, 1.10 + 3.30 * index, base_y, buses)

    top.flatten(1)
    add(top, layers, "pr_bndry", 0.0, 0.0, 38.40, 22.00)
    output = HERE / "gf180_se_latch_sa.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print(f"top={top_name} boundary_um=38.400x22.000 area_um2=844.800")


def build_reference():
    top_name = "gf180_tracking_rbl_ref"
    layout, top, layers = new_layout(top_name)
    buses = {
        name: 0.60 + 0.80 * index
        for index, name in enumerate(("vss", "vdd", "rwl", "rbl_ref", "nref"))
    }
    external = {"vss", "vdd", "rwl", "rbl_ref"}
    x0, x1 = 0.10, 8.30
    for net, y in buses.items():
        add(top, layers, "metal3", x0, y - 0.20, x1, y + 0.20)
        if net in external:
            add_text(top, layers, net, 0.35, y)

    devices = [
        ("Mref_gate", "n", 0.47, 0.50, "rbl_ref", "vdd", "nref", None),
        ("Mref_sel", "n", 0.47, 0.50, "nref", "rwl", "vss", "vss"),
    ]
    for index, record in enumerate(devices):
        place_device(layout, top, layers, record, 1.10 + 3.30 * index, 5.20, buses)
    top.flatten(1)
    add(top, layers, "pr_bndry", 0.0, 0.0, 8.50, 7.00)
    output = HERE / "gf180_tracking_rbl_ref.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print(f"top={top_name} boundary_um=8.500x7.000 area_um2=59.500")


gf180mcu_klayoutapi()
build_sense_amp()
build_reference()
