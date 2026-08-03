#!/usr/bin/env python3
"""Characterize custom dynamic tag match and one-hot data mux at PVT."""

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
SCHEMATIC = HERE / "spice/gf180_3v3_dynamic_tag_and_mux.spice"
PVT = {
    "ss_m25_3v00": ("s", -25, 3.0),
    "ss_m25_3v30": ("s", -25, 3.3),
    "tt_25_3v30": ("t", 25, 3.3),
    "ff_125_3v60": ("f", 125, 3.6),
}
GUARD_PS = 40.0


def header(title: str, suffix: str, temp: int) -> str:
    return f""".title {title}
.include {SCHEMATIC}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{suffix}
.lib {MODEL} pfet_03v3_{suffix}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temp}
"""


def run_deck(path: Path, content: str) -> str:
    path.write_text(content)
    run = subprocess.run(["ngspice", "-b", str(path)], text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         check=True)
    return run.stdout


def meas(log: str, name: str) -> float:
    match = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", log, re.M)
    if not match:
        raise RuntimeError(f"missing {name}")
    return float(match.group(1))


def replica_deck(corner: str, suffix: str, temp: int, vdd: float) -> str:
    return header(f"dynamic tag replica {corner}", suffix, temp) + f"""
Vvdd vdd 0 {vdd}
Vpch pch_n 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Veval eval 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Vmis mismatch 0 {vdd}
Vvalidn valid_n 0 0
Xref pch_n eval valid_n mismatch ml_ref vdd 0 cache_tag_matchline
.control
set noaskquit
tran 0.5p 2n
meas tran eval50 when v(eval)={vdd/2} rise=1
meas tran ml50 when v(ml_ref)={vdd/2} fall=1
meas tran replica_delay trig v(eval) val={vdd/2} rise=1 targ v(ml_ref) val={vdd/2} fall=1
quit
.endc
.end
"""


def full_deck(corner: str, suffix: str, temp: int, vdd: float,
              sense_start_ns: float) -> str:
    waveform = HERE / "results" / f"tag_mux_{corner}.dat"
    return header(f"dynamic tag and custom mux {corner}", suffix, temp) + f"""
Vvdd vdd 0 {vdd}
Vpch pch_n 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Veval eval 0 PULSE(0 {vdd} 1n 20p 20p 3n 8n)
Vsense sense 0 PULSE(0 {vdd} {sense_start_ns}n 20p 20p 2n 8n)
Vmatch match0 0 0
Vmismatch mismatch1 0 {vdd}
Vvalidn valid_n 0 0
Xmatch pch_n eval valid_n match0 ml_match vdd 0 cache_tag_matchline
Xmiss pch_n eval valid_n mismatch1 ml_miss vdd 0 cache_tag_matchline
Xhit_match ml_match sense hit_match vdd 0 cache_tag_hit_lane HIT_C=100f
Xhit_miss ml_miss sense hit_miss vdd 0 cache_tag_hit_lane HIT_C=100f

* Selected data rises while h0 is already valid.  The custom one-bit mux
* drives a 20 fF local output/register load.
Vd0 d0 0 PULSE(0 {vdd} 1.5n 20p 20p 2n 8n)
Vd1 d1 0 0
Vd2 d2 0 0
Vd3 d3 0 0
Vh0 h0 0 {vdd}
Vh0n h0n 0 0
Vh1 h1 0 0
Vh1n h1n 0 {vdd}
Vh2 h2 0 0
Vh2n h2n 0 {vdd}
Vh3 h3 0 0
Vh3n h3n 0 {vdd}
Xmux d0 d1 d2 d3 h0 h0n h1 h1n h2 h2n h3 h3n q vdd 0 cache_tg_way_mux_bit
Cq q 0 20f

.control
set noaskquit
tran 0.5p 3n
meas tran eval50 when v(eval)={vdd/2} rise=1
meas tran hit50 when v(hit_match)={vdd/2} rise=1
meas tran tag_hit_delay trig v(eval) val={vdd/2} rise=1 targ v(hit_match) val={vdd/2} rise=1
meas tran miss_hit_max max v(hit_miss) from={sense_start_ns}n to=2.5n
meas tran match_ml_min min v(ml_match) from=1.05n to=2.5n
meas tran d50 when v(d0)={vdd/2} rise=1
meas tran q50 when v(q)={vdd/2} rise=1
meas tran mux_delay trig v(d0) val={vdd/2} rise=1 targ v(q) val={vdd/2} rise=1
wrdata {waveform} time v(eval) v(sense) v(ml_match) v(ml_miss) v(hit_match) v(hit_miss) v(d0) v(q)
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
        replica_path = generated / f"tag_replica_{corner}.spice"
        replica_log = run_deck(replica_path, replica_deck(corner, suffix, temp, vdd))
        (results / f"tag_replica_{corner}.log").write_text(replica_log)
        replica_delay = meas(replica_log, "replica_delay")
        # eval 50% is at 1.010 ns.  Add a 40 ps guard beyond replica 50%.
        sense_start_ns = 1.010 + replica_delay * 1e9 + GUARD_PS * 1e-3
        full_path = generated / f"tag_mux_{corner}.spice"
        full_log = run_deck(full_path, full_deck(corner, suffix, temp, vdd,
                                                sense_start_ns))
        (results / f"tag_mux_{corner}.log").write_text(full_log)
        tag_delay = meas(full_log, "tag_hit_delay")
        mux_delay = meas(full_log, "mux_delay")
        miss_max = meas(full_log, "miss_hit_max")
        match_min = meas(full_log, "match_ml_min")
        row = {
            "corner": corner, "temperature_c": temp, "vdd_v": vdd,
            "replica_eval_to_ml50_ps": replica_delay * 1e12,
            "replica_guard_ps": GUARD_PS,
            "eval_to_hit50_ps": tag_delay * 1e12,
            "data_to_mux_out50_ps": mux_delay * 1e12,
            "mismatch_hit_max_mv": miss_max * 1e3,
            "matchline_min_v": match_min,
            "pass": miss_max < 0.1 * vdd and match_min > 0.8 * vdd,
        }
        rows.append(row)
        print(f"{corner:14s}: replica={row['replica_eval_to_ml50_ps']:7.2f} ps "
              f"tag-hit={row['eval_to_hit50_ps']:7.2f} ps "
              f"mux={row['data_to_mux_out50_ps']:7.2f} ps pass={row['pass']}")

    output = HERE / "custom_tag_mux_pvt.csv"
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
