#!/usr/bin/env python3
"""Run the custom 3.3 V local decoder across PVT and extracted M3 RC."""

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
SCHEMATIC = HERE / "spice/gf180_3v3_decoder_critical_path.spice"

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
SCALE = 0.448


def deck(corner: str, model_suffix: str, temperature: int, vdd: float,
         rc_name: str, resistance: float, capacitance_ff: float) -> str:
    waveform = HERE / "results" / f"decoder_{corner}_{rc_name}.dat"
    return f""".title custom GF180 cache decoder {corner} {rc_name}RC
.include {SCHEMATIC}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{model_suffix}
.lib {MODEL} pfet_03v3_{model_suffix}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temperature}

Vvdd vdd 0 {vdd}
Vtile tile_en 0 {vdd}
Vaddr addr 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Vaddrb addr_b 0 PULSE({vdd} 0 1n 20p 20p 3n 8n)
Xdut addr addr_b tile_en rwl_far vdd 0 cache_decoder_selected_path RWL_R={resistance} RWL_C={capacitance_ff}f

.control
set noaskquit
tran 1p 4n
meas tran addr50 when v(addr)={vdd/2} rise=1
meas tran rwl50 when v(rwl_far)={vdd/2} rise=1
meas tran decoder_delay trig v(addr) val={vdd/2} rise=1 targ v(rwl_far) val={vdd/2} rise=1
meas tran rwl10 when v(rwl_far)={0.1*vdd} rise=1
meas tran rwl90 when v(rwl_far)={0.9*vdd} rise=1
meas tran rwl_slew trig v(rwl_far) val={0.1*vdd} rise=1 targ v(rwl_far) val={0.9*vdd} rise=1
wrdata {waveform} time v(addr) v(xdut.pre_sel) v(xdut.final_n) v(rwl_far)
quit
.endc
.end
"""


def measurement(log: str, name: str) -> float:
    match = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", log, re.M)
    if not match:
        raise RuntimeError(f"missing {name} in ngspice log")
    return float(match.group(1))


def main() -> None:
    generated = HERE / "generated"
    results = HERE / "results"
    generated.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    rows = []
    for corner, (model_suffix, temperature, vdd) in PVT.items():
        for rc_name, (r_1mm, c_1mm_ff) in RC_1MM.items():
            resistance = r_1mm * SCALE
            capacitance_ff = c_1mm_ff * SCALE
            path = generated / f"decoder_{corner}_{rc_name}.spice"
            path.write_text(deck(corner, model_suffix, temperature, vdd,
                                 rc_name, resistance, capacitance_ff))
            run = subprocess.run(
                ["ngspice", "-b", str(path)], text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True,
            )
            log_path = results / f"decoder_{corner}_{rc_name}.log"
            log_path.write_text(run.stdout)
            delay = measurement(run.stdout, "decoder_delay")
            slew = measurement(run.stdout, "rwl_slew")
            rows.append({
                "corner": corner, "temperature_c": temperature,
                "vdd_v": vdd, "rc_corner": rc_name,
                "rwl_r_ohm": resistance, "rwl_wire_c_ff": capacitance_ff,
                "decoder_delay_ps": delay * 1e12,
                "rwl_10_90_slew_ps": slew * 1e12,
                "pass": delay > 0 and slew > 0,
            })
            print(f"{corner:14s} {rc_name:3s}: {delay*1e12:8.2f} ps, "
                  f"slew {slew*1e12:8.2f} ps")

    output = HERE / "custom_decoder_pvt.csv"
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
