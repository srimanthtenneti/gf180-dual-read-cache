#!/usr/bin/env python3
"""Build the custom GF180 3.3 V differential tri-state write driver."""

from pathlib import Path
import sys

import pya

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_gf180_decoder_leaves as leaf  # noqa: E402


def main():
    leaf.gf180mcu_klayoutapi()
    layout = pya.Layout()
    layout.dbu = leaf.DBU
    layers = {name: layout.layer(*spec) for name, spec in leaf.LS.items()}

    # Local D-bar inverter followed by two complementary tri-state inverters.
    # The sizes exactly match periphery/spice/gf180_3v3_precharge_write.spice.
    devices = (
        ("n", 5, 5, 1.0, 12.0, "db", "d", "vss", "vss"),
        ("p", 10, 5, 1.0, 18.3, "db", "d", "vdd", "vdd"),

        ("n", 10, 5, 8.0, 12.0, "bl", "db", "nbl", "vss"),
        ("n", 10, 5, 15.0, 12.0, "nbl", "wen", "vss", "vss"),
        ("p", 20, 10, 8.0, 18.3, "pbl", "wen_b", "vdd", "vdd"),
        ("p", 20, 10, 19.0, 18.3, "bl", "db", "pbl", "vdd"),

        ("n", 10, 5, 22.0, 12.0, "br", "d", "nbr", "vss"),
        ("n", 10, 5, 29.0, 12.0, "nbr", "wen", "vss", "vss"),
        ("p", 20, 10, 30.0, 18.3, "pbr", "wen_b", "vdd", "vdd"),
        ("p", 20, 10, 41.0, 18.3, "br", "d", "pbr", "vdd"),
    )
    leaf.make_cell(
        layout, layers, "gf180_cache_write_driver",
        ("d", "wen", "wen_b", "bl", "br", "vdd", "vss"),
        devices, 52.0, 24.0, (.40, 17.85, 51.60, 23.45),
    )
    output = HERE / "gf180_cache_write_driver.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print("top=gf180_cache_write_driver boundary_um=52.000x24.000 area_um2=1248.000")


if __name__ == "__main__":
    main()
