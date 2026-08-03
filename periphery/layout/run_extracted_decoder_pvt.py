#!/usr/bin/env python3
"""Characterize the DRC/LVS-clean decoder leaves with the 448 um RWL RC."""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PDK = Path(
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"
)
MODEL = PDK / "libs.tech/ngspice/sm141064.ngspice"
DESIGN = PDK / "libs.tech/ngspice/design.ngspice"
PRE = HERE / "signoff_gf180_cache_predecode3_lvs_r0/gf180_cache_decoder_leaves.cir"
ROW = HERE / "signoff_gf180_cache_row_driver_lvs_r0/gf180_cache_decoder_leaves.cir"
PVT = {
    "ss_m25_3v00": ("s", -25, 3.0),
    "ss_m25_3v30": ("s", -25, 3.3),
    "tt_25_3v30": ("t", 25, 3.3),
    "ff_125_3v60": ("f", 125, 3.6),
}
RC_1MM = {
    "min": (225.699, 73.786),
    "nom": (325.127, 77.1655),
    "max": (516.323, 80.855),
}
SCALE = .448


def measure(log: str, name: str) -> float:
    hit = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", log, re.M)
    if not hit:
        raise RuntimeError(f"missing {name}")
    return float(hit.group(1))


def make_deck(corner, suffix, temp, vdd, rc_name, resistance, cap_ff):
    wave = HERE / f"extracted_decoder_{corner}_{rc_name}.dat"
    dummy = "\n".join(
        f"Xrow{i} pre 0 dummy{i} vdd vdd 0 gf180_cache_row_driver"
        for i in range(1, 8)
    )
    return f""".title extracted cache decoder {corner} {rc_name}
.include {PRE}
.include {ROW}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{suffix}
.lib {MODEL} pfet_03v3_{suffix}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temp}
Vvdd vdd 0 {vdd}
Va a 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Vb b 0 {vdd}
Vc c 0 {vdd}
Xpre a b c pre vdd 0 gf180_cache_predecode3
Xrow0 pre vdd rwl_near vdd vdd 0 gf180_cache_row_driver
{dummy}
Rwl0 rwl_near rwl_mid {resistance/2}
Rwl1 rwl_mid rwl_far {resistance/2}
Cwire0 rwl_mid 0 {cap_ff/2}f
Cwire1 rwl_far 0 {cap_ff/2}f
Cgate0 rwl_mid 0 46.4859f
Cgate1 rwl_far 0 46.4859f
.control
set noaskquit
tran 1p 4n
meas tran delay trig v(a) val={vdd/2} rise=1 targ v(rwl_far) val={vdd/2} rise=1
meas tran slew trig v(rwl_far) val={.1*vdd} rise=1 targ v(rwl_far) val={.9*vdd} rise=1
wrdata {wave} time v(a) v(pre) v(rwl_near) v(rwl_far)
quit
.endc
.end
"""


def main():
    rows = []
    for corner, (suffix, temp, vdd) in PVT.items():
        for rc_name, (r1mm, c1mm) in RC_1MM.items():
            resistance, cap_ff = r1mm*SCALE, c1mm*SCALE
            deck = HERE / f"generated_extracted_decoder_{corner}_{rc_name}.spice"
            deck.write_text(make_deck(corner, suffix, temp, vdd, rc_name,
                                      resistance, cap_ff))
            run = subprocess.run(["ngspice", "-b", str(deck)], text=True,
                                 stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, check=True)
            (HERE / f"extracted_decoder_{corner}_{rc_name}.log").write_text(run.stdout)
            delay, slew = measure(run.stdout, "delay"), measure(run.stdout, "slew")
            rows.append({"corner": corner, "temperature_c": temp,
                         "vdd_v": vdd, "rc_corner": rc_name,
                         "rwl_r_ohm": resistance,
                         "rwl_wire_c_ff": cap_ff,
                         "addr_to_far_rwl_ps": delay*1e12,
                         "rwl_10_90_slew_ps": slew*1e12,
                         "pass": delay > 0 and slew > 0})
            print(f"{corner:14s} {rc_name}: {delay*1e12:8.2f} ps "
                  f"slew={slew*1e12:8.2f} ps")
    output = HERE / "extracted_decoder_pvt.csv"
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
