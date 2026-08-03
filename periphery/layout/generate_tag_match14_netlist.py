#!/usr/bin/env python3
"""Generate the exact LVS reference for gf180_cache_tag_match14."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
pins = []
for prefix in ("q", "qb", "st", "stb"):
    pins.extend(f"{prefix}{bit}" for bit in range(14))
pins += ["valid_n", "pch_n", "eval", "hit", "hit_n", "vdd", "vss"]

lines = ["* GF180 dynamic 14-bit dual-rail tag comparator",
         ".SUBCKT gf180_cache_tag_match14 " + " ".join(pins)]
for bit in range(14):
    lines += [
        f"Mma{bit}a ml st{bit} ma{bit} vss nfet_03v3 L=0.28u W=2u",
        f"Mma{bit}b ma{bit} qb{bit} etail vss nfet_03v3 L=0.28u W=2u",
        f"Mmb{bit}a ml stb{bit} mb{bit} vss nfet_03v3 L=0.28u W=2u",
        f"Mmb{bit}b mb{bit} q{bit} etail vss nfet_03v3 L=0.28u W=2u",
    ]
lines += [
    "Mvalid ml valid_n etail vss nfet_03v3 L=0.28u W=2u",
    "Meval etail eval vss vss nfet_03v3 L=0.28u W=28u",
    "Mpch ml pch_n vdd vdd pfet_03v3 L=0.28u W=10u",
    "Mhnn hit_n ml vss vss nfet_03v3 L=0.28u W=4u",
    "Mhnp hit_n ml vdd vdd pfet_03v3 L=0.28u W=8u",
    "Mhn2 hit hit_n vss vss nfet_03v3 L=0.28u W=12u",
    "Mhp2 hit hit_n vdd vdd pfet_03v3 L=0.28u W=24u",
    ".ENDS gf180_cache_tag_match14",
]
(HERE / "gf180_cache_tag_match14_lvs.spice").write_text("\n".join(lines) + "\n")
