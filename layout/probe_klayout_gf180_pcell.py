#!/usr/bin/env python3
"""Generate standalone GF180 3.3 V MOS PCells for flow validation."""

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


gf180mcu_klayoutapi()

layout = pya.Layout()
layout.dbu = 0.001
top = layout.create_cell("gf180_pcell_probe")

nfet = layout.create_cell(
    "nfet",
    "gf180mcu_klayoutapi",
    {
        "volt": "3.3V",
        "bulk": "None",
        "w": 0.70,
        "l": 0.50,
        "ld": 0.44,
        "nf": 1,
        "grw": 0.36,
        "deepnwell": False,
        "pcmpgr": False,
    },
)
pfet = layout.create_cell(
    "pfet",
    "gf180mcu_klayoutapi",
    {
        "volt": "3.3V",
        "bulk": "None",
        "w": 1.20,
        "l": 0.50,
        "ld": 0.44,
        "nf": 1,
        "grw": 0.36,
        "deepnwell": False,
        "pcmpgr": False,
    },
)

if nfet is None or pfet is None:
    raise RuntimeError("GF180 KLayout PCell creation failed")

top.insert(pya.CellInstArray(nfet.cell_index(), pya.Trans(0, 0)))
top.insert(pya.CellInstArray(pfet.cell_index(), pya.Trans(5000, 0)))
top.flatten(1)

out = os.path.join(os.path.dirname(__file__), "gf180_pcell_probe.gds")
layout.write(out)
print(f"wrote {out}")
print(f"bbox_um={top.bbox().width() * layout.dbu:.3f}x{top.bbox().height() * layout.dbu:.3f}")
