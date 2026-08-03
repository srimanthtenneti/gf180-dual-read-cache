#!/usr/bin/env python3
"""Generate LVS schematics for the four custom 16-row decoder segments."""

from pathlib import Path


HERE = Path(__file__).resolve().parent


def segment_netlist(segment):
    base = 16*segment
    pins = [f"a{i}{s}" for i in range(6) for s in ("", "b")]
    pins += ["tile_en"] + [f"rwl{i}" for i in range(base, base+16)]
    pins += ["vdd", "vss"]
    lines = [".include gf180_cache_predecode3_lvs.spice",
             ".include gf180_cache_row_driver_lvs.spice",
             f".SUBCKT gf180_cache_decoder16_seg{segment} " + " ".join(pins)]
    hi_values = (base//8, base//8+1)
    for hi in hi_values:
        literals = [f"a{bit}" if ((hi >> (bit-3)) & 1) else f"a{bit}b"
                    for bit in range(3, 6)]
        lines.append(f"Xp0_{hi} {' '.join(literals)} pre0_{hi} vdd vss gf180_cache_predecode3")
    for lo in range(8):
        literals = [f"a{bit}" if ((lo >> bit) & 1) else f"a{bit}b"
                    for bit in range(3)]
        lines.append(f"Xp1_{lo} {' '.join(literals)} pre1_{lo} vdd vss gf180_cache_predecode3")
    for row in range(base, base+16):
        lines.append(f"Xrow{row} pre0_{row>>3} pre1_{row&7} tile_en rwl{row} vdd vss gf180_cache_row_driver")
    lines.append(f".ENDS gf180_cache_decoder16_seg{segment}")
    return "\n".join(lines) + "\n"


def main():
    for segment in range(4):
        path = HERE / f"gf180_cache_decoder16_seg{segment}_lvs.spice"
        path.write_text(segment_netlist(segment))
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
