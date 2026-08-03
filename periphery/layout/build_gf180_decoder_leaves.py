#!/usr/bin/env python3
"""Generate custom GF180 3.3 V decoder leaves used by the cache row path.

The cells intentionally expose horizontal Metal3 pin rails.  A full decoder
can abut/route these leaves with upper-metal trunks while preserving the
transistor sizes used by the characterized critical-path schematic.
"""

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
LS = {
    "nwell": (21, 0), "poly": (30, 0), "contact": (33, 0),
    "metal1": (34, 0), "via1": (35, 0), "metal2": (36, 0),
    "via2": (38, 0), "via3": (40, 0), "metal3": (42, 0),
    "metal3_label": (42, 10), "metal4": (46, 0),
    "pr_bndry": (63, 0),
}


def u(value: float) -> int:
    return int(round(value / DBU))


def box(x1: float, y1: float, x2: float, y2: float) -> pya.Box:
    return pya.Box(u(x1), u(y1), u(x2), u(y2))


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def m1_m2(top, layers, x, y):
    add(top, layers, "via1", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal2", x-.20, y-.20, x+.20, y+.20)


def m1_m4(top, layers, x, y):
    m1_m2(top, layers, x, y)
    add(top, layers, "via2", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal3", x-.20, y-.20, x+.20, y+.20)
    add(top, layers, "via3", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal4", x-.20, y-.20, x+.20, y+.20)


def connect(top, layers, x, y, bus_y, upper):
    if upper:
        m1_m4(top, layers, x, y)
        add(top, layers, "metal4", x-.20, min(y, bus_y)-.20,
            x+.20, max(y, bus_y)+.20)
        add(top, layers, "via3", x-.13, bus_y-.13, x+.13, bus_y+.13)
    else:
        m1_m2(top, layers, x, y)
        add(top, layers, "metal2", x-.20, min(y, bus_y)-.20,
            x+.20, max(y, bus_y)+.20)
        add(top, layers, "via2", x-.13, bus_y-.13, x+.13, bus_y+.13)


def place_device(layout, top, layers, buses, *, kind, width, nf, x, y,
                 left, gate, right, bulk):
    finger_width = width / nf
    dev = layout.create_cell(
        "pfet" if kind == "p" else "nfet", "gf180mcu_klayoutapi",
        {"volt": "3.3V", "bulk": "Bulk Tie", "w": finger_width,
         "l": .28, "ld": .44, "nf": nf, "grw": .36,
         "deepnwell": False, "pcmpgr": False},
    )
    if dev is None:
        raise RuntimeError("GF180 MOS PCell creation failed")
    top.insert(pya.CellInstArray(dev.cell_index(), pya.Trans(u(x), u(y))))
    upper = kind == "p"
    terminal_y = y + finger_width / 2
    for index in range(nf + 1):
        terminal_x = x + .18 + .80 * index
        net = left if index % 2 == 0 else right
        connect(top, layers, terminal_x, terminal_y, buses[net], upper)

    gate_y = y - .60
    gates = [x + .58 + .80 * index for index in range(nf)]
    for gate_x in gates:
        add(top, layers, "poly", gate_x-.14, gate_y-.18,
            gate_x+.14, y+.04)
    add(top, layers, "poly", gates[0]-.18, gate_y-.18,
        gates[-1]+.18, gate_y+.18)
    add(top, layers, "contact", gates[0]-.11, gate_y-.11,
        gates[0]+.11, gate_y+.11)
    active_span = 1.16 + .80 * (nf - 1)
    gate_x = x + active_span + .52
    add(top, layers, "metal1", gates[0]-.20, gate_y-.20,
        gate_x+.20, gate_y+.20)
    connect(top, layers, gate_x, gate_y, buses[gate], upper)
    connect(top, layers, x-.54, terminal_y, buses[bulk], upper)


def make_cell(layout, layers, name, external, devices, width, height,
              nwell_box):
    top = layout.create_cell(name)
    nets = []
    for device in devices:
        for net in (device[5], device[6], device[7], device[8]):
            if net not in nets:
                nets.append(net)
    # Put supplies first, then external pins, then internal nodes.  A 0.70 um
    # pitch gives the validated 0.40/0.30 um Metal3 width/space pattern.
    ordered = [n for n in ("vss", "vdd") if n in nets]
    ordered += [n for n in external if n not in ordered]
    ordered += [n for n in nets if n not in ordered]
    buses = {net: .55 + .70 * index for index, net in enumerate(ordered)}
    for net, y in buses.items():
        add(top, layers, "metal3", .10, y-.20, width-.10, y+.20)
        if net in external:
            top.shapes(layers["metal3_label"]).insert(
                pya.Text(net, pya.Trans(u(.30), u(y))))

    for kind, total_w, nf, x, y, left, gate, right, bulk in devices:
        place_device(layout, top, layers, buses, kind=kind, width=total_w,
                     nf=nf, x=x, y=y, left=left, gate=gate,
                     right=right, bulk=bulk)
    top.flatten(1)
    add(top, layers, "nwell", *nwell_box)
    add(top, layers, "pr_bndry", 0, 0, width, height)
    return top


def main():
    gf180mcu_klayoutapi()
    layout = pya.Layout()
    layout.dbu = DBU
    layers = {name: layout.layer(*spec) for name, spec in LS.items()}

    # NAND3 WN=3/WP=2 followed by INV WN=4/WP=8.
    pre_devices = (
        ("n", 3, 3, 1.0, 8.3, "zn", "a", "n0", "vss"),
        ("n", 3, 3, 5.6, 8.3, "n0", "b", "n1", "vss"),
        ("n", 3, 3, 10.2, 8.3, "n1", "c", "vss", "vss"),
        ("p", 2, 2, 1.0, 11.8, "zn", "a", "vdd", "vdd"),
        ("p", 2, 2, 5.6, 11.8, "zn", "b", "vdd", "vdd"),
        ("p", 2, 2, 10.2, 11.8, "zn", "c", "vdd", "vdd"),
        ("n", 4, 2, 15.2, 8.3, "pre", "zn", "vss", "vss"),
        ("p", 8, 4, 15.2, 11.8, "pre", "zn", "vdd", "vdd"),
    )
    make_cell(layout, layers, "gf180_cache_predecode3",
              ("a", "b", "c", "pre", "vdd", "vss"), pre_devices,
              22.0, 16.0, (.40, 11.35, 21.60, 15.45))

    # Final NAND3 WN=4/WP=2.5 and the characterized 2/4, 7/14,
    # 22/44 inverter taper.  All stages retain exact total device widths.
    row_devices = (
        ("n", 4, 2, 1.0, 10.4, "fn", "p0", "n0", "vss"),
        ("n", 4, 2, 5.2, 10.4, "n0", "p1", "n1", "vss"),
        ("n", 4, 2, 9.4, 10.4, "n1", "tile_en", "vss", "vss"),
        ("p", 2.5, 1, 1.0, 15.0, "fn", "p0", "vdd", "vdd"),
        ("p", 2.5, 1, 4.5, 15.0, "fn", "p1", "vdd", "vdd"),
        ("p", 2.5, 1, 8.0, 15.0, "fn", "tile_en", "vdd", "vdd"),
        ("n", 2, 1, 13.8, 10.4, "b0", "fn", "vss", "vss"),
        ("p", 4, 2, 13.5, 15.0, "b0", "fn", "vdd", "vdd"),
        ("n", 7, 4, 18.0, 10.4, "b1", "b0", "vss", "vss"),
        ("p", 14, 7, 18.0, 15.0, "b1", "b0", "vdd", "vdd"),
        ("n", 22, 11, 27.0, 10.4, "rwl", "b1", "vss", "vss"),
        ("p", 44, 22, 29.0, 15.0, "rwl", "b1", "vdd", "vdd"),
    )
    make_cell(layout, layers, "gf180_cache_row_driver",
              ("p0", "p1", "tile_en", "rwl", "vdd", "vss"), row_devices,
              50.0, 20.0, (.40, 14.55, 49.60, 19.45))

    output = HERE / "gf180_cache_decoder_leaves.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print("gf180_cache_predecode3 boundary_um=22.000x16.000 area_um2=352.000")
    print("gf180_cache_row_driver boundary_um=50.000x20.000 area_um2=1000.000")


if __name__ == "__main__":
    main()
