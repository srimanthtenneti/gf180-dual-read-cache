#!/usr/bin/env python3
"""Characterize custom read precharge and differential write driver."""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
PDK = Path(
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"
)
MODEL = PDK / "libs.tech/ngspice/sm141064.ngspice"
DESIGN = PDK / "libs.tech/ngspice/design.ngspice"
SCHEMATIC = HERE / "spice/gf180_3v3_precharge_write.spice"
PVT = {
    "ss_m25_3v00": ("s", -25, 3.0),
    "ss_m25_3v30": ("s", -25, 3.3),
    "tt_25_3v30": ("t", 25, 3.3),
    "ff_125_3v60": ("f", 125, 3.6),
}


def measurement(log: str, name: str) -> float:
    match = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", log, re.M)
    if not match:
        raise RuntimeError(f"missing {name}")
    return float(match.group(1))


def make_deck(corner: str, suffix: str, temp: int, vdd: float) -> str:
    waveform = HERE / "results" / f"precharge_write_{corner}.dat"
    return f""".title custom precharge and write driver {corner}
.include {SCHEMATIC}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{suffix}
.lib {MODEL} pfet_03v3_{suffix}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temp}

Vvdd vdd 0 {vdd}
Vpch pch_n 0 PULSE({vdd} 0 1n 20p 20p 1n 4n)
Xpch pch_n rbl vdd 0 cache_rbl_precharge
Crbl rbl 0 40f
Rinit rbl 0 1meg

Vwe we 0 PULSE(0 {vdd} 1n 20p 20p 2n 5n)
Vweb we_b 0 PULSE({vdd} 0 1n 20p 20p 2n 5n)
Vd d 0 PULSE(0 {vdd} 1.5n 20p 20p 1n 4n)
Xwr d we we_b bl br vdd 0 cache_write_driver
Cbl bl 0 40f
Cbr br 0 40f

.control
set noaskquit
tran 0.5p 3n
meas tran pch50 when v(pch_n)={vdd/2} fall=1
meas tran rbl90 when v(rbl)={0.9*vdd} rise=1
meas tran precharge_delay trig v(pch_n) val={vdd/2} fall=1 targ v(rbl) val={0.9*vdd} rise=1
meas tran d50 when v(d)={vdd/2} rise=1
meas tran bl90 when v(bl)={0.9*vdd} rise=1
meas tran br10 when v(br)={0.1*vdd} fall=1
meas tran write_bl_delay trig v(d) val={vdd/2} rise=1 targ v(bl) val={0.9*vdd} rise=1
meas tran write_br_delay trig v(d) val={vdd/2} rise=1 targ v(br) val={0.1*vdd} fall=1
wrdata {waveform} time v(pch_n) v(rbl) v(we) v(d) v(bl) v(br)
quit
.endc
.end
"""


def main() -> None:
    generated = HERE / "generated"
    results = HERE / "results"
    generated.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    rows = []
    for corner, (suffix, temp, vdd) in PVT.items():
        path = generated / f"precharge_write_{corner}.spice"
        path.write_text(make_deck(corner, suffix, temp, vdd))
        run = subprocess.run(["ngspice", "-b", str(path)], text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             check=True)
        (results / f"precharge_write_{corner}.log").write_text(run.stdout)
        row = {
            "corner": corner, "temperature_c": temp, "vdd_v": vdd,
            "load_ff": 40,
            "precharge_to_90_ps": measurement(run.stdout, "precharge_delay") * 1e12,
            "write_bl_to_90_ps": measurement(run.stdout, "write_bl_delay") * 1e12,
            "write_br_to_10_ps": measurement(run.stdout, "write_br_delay") * 1e12,
        }
        row["pass"] = min(row["precharge_to_90_ps"], row["write_bl_to_90_ps"],
                          row["write_br_to_10_ps"]) > 0
        rows.append(row)
        print(f"{corner:14s}: precharge={row['precharge_to_90_ps']:7.2f} ps "
              f"writeBL={row['write_bl_to_90_ps']:7.2f} ps "
              f"writeBR={row['write_br_to_10_ps']:7.2f} ps")
    output = HERE / "custom_precharge_write_pvt.csv"
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
