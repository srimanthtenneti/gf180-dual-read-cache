#!/usr/bin/env python3
"""Generate the hierarchical LVS reference for the 64x79 way array."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = 64
COLS = 79
pins = []
for prefix in ("bl", "br", "rbl0", "rbl1"):
    pins += [f"{prefix}_{col}" for col in range(COLS)]
for prefix in ("rwl0", "rwl1", "wl"):
    pins += [f"{prefix}_{row}" for row in range(ROWS)]
pins += ["vdd", "vss"]

lines = [
    ".include ../layout/gf180_10t_dualread_compact_lvs.spice",
    ".SUBCKT gf180_cache_way_array_64x79 " + " ".join(pins),
]
for row in range(ROWS):
    for col in range(COLS):
        lines.append(
            f"Xc_r{row}_c{col} bl_{col} br_{col} rbl0_{col} rbl1_{col} "
            f"rwl0_{row} rwl1_{row} vdd vss wl_{row} gf180_sram10t_2r_compact"
        )
lines.append(".ENDS gf180_cache_way_array_64x79")
(HERE / "gf180_cache_way_array_64x79_lvs.spice").write_text("\n".join(lines) + "\n")
