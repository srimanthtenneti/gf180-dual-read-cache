#!/usr/bin/env python3
"""Build a dynamic 14-bit dual-rail GF180 tag-match leaf."""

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

    devices = []
    # Every mismatch branch discharges ML through the common evaluation tail.
    for bit in range(14):
        x = 1.0 + 15.2 * bit
        devices.extend((
            ("n", 2, 2, x,       74.0, "ml", f"st{bit}",  f"ma{bit}", "vss"),
            ("n", 2, 2, x+3.8,   74.0, f"ma{bit}", f"qb{bit}", "etail", "vss"),
            ("n", 2, 2, x+7.6,   74.0, "ml", f"stb{bit}", f"mb{bit}", "vss"),
            ("n", 2, 2, x+11.4,  74.0, f"mb{bit}", f"q{bit}", "etail", "vss"),
        ))

    devices.extend((
        # Invalid entries are forced to mismatch during evaluation.
        ("n", 2, 2, 215.0, 74.0, "ml", "valid_n", "etail", "vss"),
        ("n", 28, 14, 220.0, 74.0, "etail", "eval", "vss", "vss"),
        ("p", 10, 5, 220.0, 84.0, "ml", "pch_n", "vdd", "vdd"),
        # Two-stage matchline buffer exports complementary one-hot controls.
        ("n", 4, 2, 240.0, 74.0, "hit_n", "ml", "vss", "vss"),
        ("p", 8, 4, 240.0, 84.0, "hit_n", "ml", "vdd", "vdd"),
        ("n", 12, 6, 249.0, 74.0, "hit", "hit_n", "vss", "vss"),
        ("p", 24, 12, 249.0, 84.0, "hit", "hit_n", "vdd", "vdd"),
    ))

    external = []
    for prefix in ("q", "qb", "st", "stb"):
        external.extend(f"{prefix}{bit}" for bit in range(14))
    external += ["valid_n", "pch_n", "eval", "hit", "hit_n", "vdd", "vss"]
    leaf.make_cell(
        layout, layers, "gf180_cache_tag_match14", tuple(external),
        tuple(devices), 265.0, 92.0, (.40, 83.55, 264.60, 91.45),
    )
    output = HERE / "gf180_cache_tag_match14.gds"
    layout.write(str(output))
    print(f"wrote {output}")
    print("top=gf180_cache_tag_match14 boundary_um=265.000x92.000 area_um2=24380.000")


if __name__ == "__main__":
    main()
