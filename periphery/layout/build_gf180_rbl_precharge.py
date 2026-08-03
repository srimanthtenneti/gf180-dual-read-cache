#!/usr/bin/env python3
"""Build a 7 um-pitch GF180 3.3 V RBL precharge leaf."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pya


HERE = Path(__file__).resolve().parent
PDK_ROOT = Path(os.environ.get(
    "GF180_PDK_ROOT",
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD",
))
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
L_METAL3 = (42, 0)
L_METAL3_LABEL = (42, 10)
L_PR_BNDRY = (63, 0)


def u(value: float) -> int:
    return int(round(value / DBU))


def box(x1: float, y1: float, x2: float, y2: float) -> pya.Box:
    return pya.Box(u(x1), u(y1), u(x2), u(y2))


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def add_via12(top, layers, x, y):
    add(top, layers, "via1", x-0.13, y-0.13, x+0.13, y+0.13)
    add(top, layers, "metal2", x-0.20, y-0.20, x+0.20, y+0.20)


def connect_to_m3_bus(top, layers, x, y, bus_y):
    add_via12(top, layers, x, y)
    add(top, layers, "metal2", x-0.20, min(y, bus_y)-0.20,
        x+0.20, max(y, bus_y)+0.20)
    add(top, layers, "via2", x-0.13, bus_y-0.13, x+0.13, bus_y+0.13)


def main():
    gf180mcu_klayoutapi()
    layout = pya.Layout()
    layout.dbu = DBU
    top = layout.create_cell("gf180_rbl_precharge")
    layers = {
        "nwell": layout.layer(*L_NWELL), "poly": layout.layer(*L_POLY),
        "contact": layout.layer(*L_CONTACT), "metal1": layout.layer(*L_METAL1),
        "via1": layout.layer(*L_VIA1), "metal2": layout.layer(*L_METAL2),
        "via2": layout.layer(*L_VIA2), "metal3": layout.layer(*L_METAL3),
        "metal3_label": layout.layer(*L_METAL3_LABEL),
        "pr_bndry": layout.layer(*L_PR_BNDRY),
    }
    buses = {"vdd": 0.55, "rbl": 1.30, "precharge_n": 2.05}
    for name, y in buses.items():
        # VDD and precharge_n are shared abutment rails.  RBL must remain
        # isolated per column, so it retains legal spacing at both edges.
        x1, x2 = (0.20, 6.80) if name == "rbl" else (0.00, 7.00)
        add(top, layers, "metal3", x1, y-0.20, x2, y+0.20)
        top.shapes(layers["metal3_label"]).insert(
            pya.Text(name, pya.Trans(u(0.30), u(y)))
        )

    pmos = layout.create_cell("pfet", "gf180mcu_klayoutapi", {
        "volt": "3.3V", "bulk": "Bulk Tie", "w": 2.0, "l": 0.28,
        "ld": 0.44, "nf": 6, "grw": 0.36,
        "deepnwell": False, "pcmpgr": False,
    })
    if pmos is None:
        raise RuntimeError("failed to create GF180 PMOS PCell")
    x, base_y = 1.00, 4.35
    top.insert(pya.CellInstArray(pmos.cell_index(), pya.Trans(u(x), u(base_y))))
    terminal_y = base_y + 1.0
    for index in range(7):
        terminal_x = x + 0.18 + 0.80 * index
        net = "vdd" if index % 2 == 0 else "rbl"
        connect_to_m3_bus(top, layers, terminal_x, terminal_y, buses[net])

    gate_y = base_y - 0.60
    gates = [x + 0.58 + 0.80 * index for index in range(6)]
    for gate_x in gates:
        add(top, layers, "poly", gate_x-0.14, gate_y-0.18,
            gate_x+0.14, base_y+0.04)
    add(top, layers, "poly", gates[0]-0.18, gate_y-0.18,
        gates[-1]+0.18, gate_y+0.18)
    add(top, layers, "contact", gates[0]-0.11, gate_y-0.11,
        gates[0]+0.11, gate_y+0.11)
    add(top, layers, "metal1", gates[0]-0.20, gate_y-0.20,
        7.00, gate_y+0.20)
    # Keep the gate M1/M2 stack outside the last source/drain M2 drop.  The
    # previous x=6.35 placement overlapped that drop by 30 nm and shorted the
    # gate to VDD despite being DRC clean.
    connect_to_m3_bus(top, layers, 6.70, gate_y, buses["precharge_n"])

    # Bulk tie is at the left of the generated PCell; strap it to VDD.
    connect_to_m3_bus(top, layers, x-0.54, terminal_y, buses["vdd"])
    top.flatten(1)
    # Extend the equipotential VDD well to both cell boundaries so a 7 um
    # column array merges into one legal continuous well when abutted.
    add(top, layers, "nwell", 0.00, 3.90, 7.00, 6.85)
    add(top, layers, "pr_bndry", 0.0, 0.0, 7.0, 7.0)
    output = HERE / "gf180_rbl_precharge.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print("top=gf180_rbl_precharge boundary_um=7.000x7.000 area_um2=49.000")


if __name__ == "__main__":
    main()
