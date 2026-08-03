#!/usr/bin/env python3
"""Simulate the LVS-extracted precharge device at the four anchor corners."""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
PDK = Path("/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD")
MODEL = PDK / "libs.tech/ngspice/sm141064.ngspice"
DESIGN = PDK / "libs.tech/ngspice/design.ngspice"
EXTRACTED = HERE / "signoff_rbl_precharge_lvs_r2/gf180_rbl_precharge.cir"
PVT = {
    "ss_m25_3v00": ("s", -25, 3.0),
    "ss_m25_3v30": ("s", -25, 3.3),
    "tt_25_3v30": ("t", 25, 3.3),
    "ff_125_3v60": ("f", 125, 3.6),
}


def main():
    rows = []
    for corner, (suffix, temp, vdd) in PVT.items():
        deck = HERE / f"generated_extracted_precharge_{corner}.spice"
        deck.write_text(f""".title LVS-extracted RBL precharge {corner}
.include {EXTRACTED}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{suffix}
.lib {MODEL} pfet_03v3_{suffix}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temp}
Vvdd vdd 0 {vdd}
Vpch precharge_n 0 PULSE({vdd} 0 1n 20p 20p 1n 4n)
Xdut precharge_n rbl vdd gf180_rbl_precharge
Crbl rbl 0 40f
Rinit rbl 0 1meg
.control
set noaskquit
tran 0.5p 2n
meas tran delay trig v(precharge_n) val={vdd/2} fall=1 targ v(rbl) val={0.9*vdd} rise=1
quit
.endc
.end
""")
        run = subprocess.run(["ngspice", "-b", str(deck)], text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             check=True)
        (HERE / f"extracted_precharge_{corner}.log").write_text(run.stdout)
        match = re.search(r"^delay\s*=\s*([-+0-9.eE]+)", run.stdout, re.M)
        if not match:
            raise RuntimeError(f"missing delay for {corner}")
        delay_ps = float(match.group(1)) * 1e12
        rows.append({"corner": corner, "temperature_c": temp, "vdd_v": vdd,
                     "load_ff": 40, "precharge_to_90_ps": delay_ps,
                     "pass": delay_ps > 0})
        print(f"{corner:14s}: {delay_ps:.2f} ps")
    output = HERE / "extracted_precharge_pvt.csv"
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
