#!/usr/bin/env python3
"""Build the fully connected 64-row by 79-column data+tag+valid array core."""

from pathlib import Path

import pya

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DBU = .001
ROWS = 64
COLS = 79
X0 = 10.0
Y0 = 0.0
PITCH_X = 7.0
PITCH_Y = 9.28
WIDTH = X0 + COLS * PITCH_X + 2.0
HEIGHT = ROWS * PITCH_Y
OUT = HERE / "gf180_cache_way_array_64x79.gds"
LS = {
    "via3": (40, 0), "via4": (41, 0), "metal3": (42, 0),
    "metal3_label": (42, 10), "metal4": (46, 0),
    "metal4_label": (46, 10), "metal5": (81, 0),
    "metal5_label": (81, 10), "pr_bndry": (63, 0),
}


def u(value):
    return int(round(value / DBU))


def box(x1, y1, x2, y2):
    return pya.Box(u(x1), u(y1), u(x2), u(y2))


def add(top, layers, layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(box(x1, y1, x2, y2))


def text(top, layers, layer, name, x, y):
    top.shapes(layers[layer]).insert(pya.Text(name, pya.Trans(u(x), u(y))))


def via3(top, layers, x, y):
    add(top, layers, "via3", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal3", x-.20, y-.20, x+.20, y+.20)
    add(top, layers, "metal4", x-.20, y-.20, x+.20, y+.20)


def via4(top, layers, x, y):
    add(top, layers, "via4", x-.13, y-.13, x+.13, y+.13)
    add(top, layers, "metal4", x-.20, y-.20, x+.20, y+.20)
    add(top, layers, "metal5", x-.25, y-.25, x+.25, y+.25)


def main():
    layout = pya.Layout()
    layout.dbu = DBU
    layout.read(str(ROOT / "layout/gf180_10t_dualread_compact.gds"))
    bitcell = layout.cell("gf180_sram10t_2r_compact")
    if bitcell is None:
        raise RuntimeError("compact 10T bitcell is missing")
    top = layout.create_cell("gf180_cache_way_array_64x79")
    layers = {name: layout.layer(*spec) for name, spec in LS.items()}
    top.insert(pya.CellInstArray(
        bitcell.cell_index(), pya.Trans(u(X0), u(Y0)),
        pya.Vector(u(PITCH_X), 0), pya.Vector(0, u(PITCH_Y)), COLS, ROWS,
    ))

    # Two independent M5 supply trunks tie every horizontal M3 cell rail.
    for name, x, offset in (("vdd", 7.0, 9.0), ("vss", 8.5, 5.4)):
        add(top, layers, "metal5", x-.25, 0, x+.25, HEIGHT)
        for row in range(ROWS):
            y = Y0 + row * PITCH_Y + offset
            add(top, layers, "metal3", x, y-.20, X0, y+.20)
            via3(top, layers, x, y)
            via4(top, layers, x, y)
        text(top, layers, "metal5_label", name, x, .30)

    # Unique top-level array pins.  The geometry beneath each label is the
    # continuous abutted cell rail, so labels expose real connected nets.
    for col in range(COLS):
        base = X0 + col * PITCH_X
        for net, dx in (("rbl0", .34), ("bl", 2.55),
                        ("br", 4.20), ("rbl1", 6.66)):
            text(top, layers, "metal4_label", f"{net}_{col}", base+dx, .18)
    for row in range(ROWS):
        base = Y0 + row * PITCH_Y
        for net, dy in (("rwl0", .40), ("rwl1", 2.70), ("wl", 3.50)):
            text(top, layers, "metal3_label", f"{net}_{row}", X0+.18, base+dy)

    add(top, layers, "pr_bndry", 0, 0, WIDTH, HEIGHT)
    layout.write(str(OUT))
    print(f"wrote {OUT}")
    print("top=gf180_cache_way_array_64x79")
    print(f"boundary_um={WIDTH:.3f}x{HEIGHT:.3f} area_mm2={WIDTH*HEIGHT/1e6:.6f}")
    print(f"bitcells={ROWS*COLS} data_bits=4096 tag_bits=896 valid_bits=64")


if __name__ == "__main__":
    main()
