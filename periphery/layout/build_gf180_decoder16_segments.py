#!/usr/bin/env python3
"""Assemble four latency-first 16-row decoder segments from signed-off leaves.

Each segment duplicates the required 3-to-8 predecode leaves.  Metal5 carries
vertical address/predecode trunks and Metal4 carries short horizontal taps, so
unrelated signals cross without shorts.  Replication deliberately trades area
for lower predecode RC and local 448 um wordline drive.
"""

from pathlib import Path
import pya


HERE = Path(__file__).resolve().parent
DBU = .001
LEAF_GDS = HERE / "gf180_cache_decoder_leaves.gds"
OUT_GDS = HERE / "gf180_cache_decoder16_segments.gds"
LS = {"via3": (40, 0), "via4": (41, 0), "metal3": (42, 0),
      "metal4": (46, 0), "metal4_label": (46, 10),
      "metal5": (81, 0), "metal5_label": (81, 10),
      "pr_bndry": (63, 0)}


def u(v):
    return int(round(v / DBU))


def box(x1, y1, x2, y2):
    return pya.Box(u(x1), u(y1), u(x2), u(y2))


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def hwire(top, layers, layer, x1, x2, y, width=.40):
    add(top, layers, layer, min(x1, x2), y-width/2,
        max(x1, x2), y+width/2)


def vwire(top, layers, layer, x, y1, y2, width=.40):
    add(top, layers, layer, x-width/2, min(y1, y2),
        x+width/2, max(y1, y2))


def via3(top, layers, x, y):
    add(top, layers, "via3", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal4", x-.20, y-.20, x+.20, y+.20)


def via4(top, layers, x, y):
    add(top, layers, "via4", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal4", x-.20, y-.20, x+.20, y+.20)
    add(top, layers, "metal5", x-.20, y-.20, x+.20, y+.20)


def m3_to_m5_branch(top, layers, pin_x, trunk_x, y):
    via3(top, layers, pin_x, y)
    hwire(top, layers, "metal4", pin_x, trunk_x, y)
    via4(top, layers, trunk_x, y)


def connect_m5_trunks(top, layers, xa, xb, y):
    via4(top, layers, xa, y)
    hwire(top, layers, "metal4", xa, xb, y)
    via4(top, layers, xb, y)


def build_segment(layout, layers, pre_cell, row_cell, segment):
    base = 16 * segment
    name = f"gf180_cache_decoder16_seg{segment}"
    top = layout.create_cell(name)
    pin_x_pre = 5.0 + 21.60
    pre_y = {}
    pre_names = [f"pre0_{base//8}", f"pre0_{base//8+1}"]
    pre_names += [f"pre1_{index}" for index in range(8)]

    # Ten local predecode leaves: the two high-group values used by this
    # segment and all eight low-group values.
    for index, net in enumerate(pre_names):
        y = 10.0 + 18.0 * index
        pre_y[net] = y
        top.insert(pya.CellInstArray(pre_cell.cell_index(),
                                    pya.Trans(u(5.0), u(y))))

    # Left-side vertical Metal5 trunks: 12 true/complement address literals,
    # ten local predecode outputs, and the two supplies.
    addr_names = [f"a{bit}{suffix}" for bit in range(6)
                  for suffix in ("", "b")]
    left_names = addr_names + pre_names + ["vdd", "vss"]
    left_x = {net: 35.0 + 1.00*index for index, net in enumerate(left_names)}
    for net, x in left_x.items():
        vwire(top, layers, "metal5", x, 5.0, 385.0, .50)
        if net in addr_names:
            top.shapes(layers["metal5_label"]).insert(
                pya.Text(net, pya.Trans(u(x), u(5.4))))

    # Right-side trunks feed the 16 final row-driver leaves.
    right_names = pre_names + ["tile_en", "vdd", "vss"]
    right_x = {net: 155.0 + 1.00*index for index, net in enumerate(right_names)}
    for net, x in right_x.items():
        vwire(top, layers, "metal5", x, 5.0, 385.0, .50)
    for net in pre_names + ["vdd", "vss"]:
        y = 365.0 + .80*(pre_names + ["vdd", "vss"]).index(net)
        connect_m5_trunks(top, layers, left_x[net], right_x[net], y)

    # Export tile enable on its right-side M5 trunk.
    top.shapes(layers["metal5_label"]).insert(
        pya.Text("tile_en", pya.Trans(u(right_x["tile_en"]), u(5.4))))
    top.shapes(layers["metal5_label"]).insert(
        pya.Text("vdd", pya.Trans(u(right_x["vdd"]), u(5.4))))
    top.shapes(layers["metal5_label"]).insert(
        pya.Text("vss", pya.Trans(u(right_x["vss"]), u(5.4))))

    # Connect each predecoder leaf.  External leaf rails are vss/vdd/a/b/c/pre
    # at 0.55/1.25/1.95/2.65/3.35/4.05 um from its origin.
    for net in pre_names:
        y0 = pre_y[net]
        if net.startswith("pre0"):
            value = int(net.split("_")[1])
            bits = (3, 4, 5)
        else:
            value = int(net.split("_")[1])
            bits = (0, 1, 2)
        for offset, bit in zip((1.95, 2.65, 3.35), bits):
            literal = f"a{bit}" if ((value >> (bit % 3)) & 1) else f"a{bit}b"
            m3_to_m5_branch(top, layers, pin_x_pre, left_x[literal], y0+offset)
        m3_to_m5_branch(top, layers, pin_x_pre, left_x[net], y0+4.05)
        m3_to_m5_branch(top, layers, pin_x_pre, left_x["vdd"], y0+1.25)
        m3_to_m5_branch(top, layers, pin_x_pre, left_x["vss"], y0+.55)

    # Sixteen final row drivers.  A 22 um vertical pitch clears the 20 um leaf
    # boundary.  M4 outputs are individually labeled at the segment boundary.
    row_pin_x = 149.60
    for local in range(16):
        row = base + local
        y0 = 10.0 + 22.0*local
        top.insert(pya.CellInstArray(row_cell.cell_index(),
                                    pya.Trans(u(100.0), u(y0))))
        hi, lo = row >> 3, row & 7
        taps = ((1.95, f"pre0_{hi}"), (2.65, f"pre1_{lo}"),
                (3.35, "tile_en"), (1.25, "vdd"), (.55, "vss"))
        for offset, net in taps:
            m3_to_m5_branch(top, layers, row_pin_x, right_x[net], y0+offset)
        via3(top, layers, row_pin_x, y0+4.05)
        hwire(top, layers, "metal4", row_pin_x, 185.0, y0+4.05)
        top.shapes(layers["metal4_label"]).insert(
            pya.Text(f"rwl{row}", pya.Trans(u(184.5), u(y0+4.05))))

    add(top, layers, "pr_bndry", 0, 0, 190.0, 390.0)
    return top


def main():
    layout = pya.Layout()
    layout.dbu = DBU
    layout.read(str(LEAF_GDS))
    layers = {name: layout.layer(*spec) for name, spec in LS.items()}
    pre = layout.cell("gf180_cache_predecode3")
    row = layout.cell("gf180_cache_row_driver")
    if pre is None or row is None:
        raise RuntimeError("decoder leaf cells are missing")
    for segment in range(4):
        build_segment(layout, layers, pre, row, segment)
    layout.write(str(OUT_GDS))
    print(f"wrote {OUT_GDS}")
    print("four segment tops, each boundary_um=190.000x390.000 area_um2=74100.000")


if __name__ == "__main__":
    main()
