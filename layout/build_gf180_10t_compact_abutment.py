#!/usr/bin/env python3
"""Build an exact-pitch 2x2 abutment coupon from the compact 10T bitcell."""

import os

import pya


HERE = os.path.dirname(__file__)
SOURCE = os.path.join(HERE, "gf180_10t_dualread_compact.gds")
OUTPUT = os.path.join(HERE, "gf180_10t_dualread_compact_abutment_2x2.gds")
SOURCE_TOP = "gf180_sram10t_2r_compact"
TOP = "gf180_sram10t_2r_compact_abutment_2x2"
PITCH_X = 7.0
PITCH_Y = 9.28

layout = pya.Layout()
layout.read(SOURCE)
bitcell = layout.cell(SOURCE_TOP)
if bitcell is None:
    raise RuntimeError(f"missing {SOURCE_TOP} in {SOURCE}")
coupon = layout.create_cell(TOP)
for row in range(2):
    for col in range(2):
        coupon.insert(
            pya.CellInstArray(
                bitcell.cell_index(),
                pya.Trans(int(round(col * PITCH_X / layout.dbu)),
                          int(round(row * PITCH_Y / layout.dbu))),
            )
        )
layout.write(OUTPUT)
print(f"wrote {OUTPUT}")
print(f"top={TOP}")
print(f"coupon_um={2 * PITCH_X:.3f}x{2 * PITCH_Y:.3f}")
