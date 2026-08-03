#!/usr/bin/env python3
"""Run the compact LVS-extracted sense amp at the three anchor corners."""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = HERE / "tb_layout_extracted_sa_compact_ss_m25.spice"
CORNERS = (
    ("ss_m25", "s", "s", -25),
    ("tt_25", "t", "t", 25),
    ("ff_125", "f", "f", 125),
)


def measurement(log: str, name: str) -> float:
    match = re.search(rf"^{name}\s*=\s*([-+0-9.eE]+)", log, re.MULTILINE)
    if not match:
        raise RuntimeError(f"measurement {name} is missing")
    return float(match.group(1))


base = BASE.read_text()
results = []
for name, nfet, pfet, temperature in CORNERS:
    deck_path = HERE / f"generated_compact_sa_{name}.spice"
    log_path = HERE / f"compact_sa_{name}.log"
    data_path = HERE / f"compact_sa_{name}_waveforms.dat"
    deck = base.replace("nfet_03v3_s", f"nfet_03v3_{nfet}")
    deck = deck.replace("pfet_03v3_s", f"pfet_03v3_{pfet}")
    deck = deck.replace(".temp -25", f".temp {temperature}")
    deck = deck.replace(
        str(HERE / "layout_extracted_sa_compact_ss_m25_waveforms.dat"),
        str(data_path),
    )
    deck_path.write_text(deck)
    completed = subprocess.run(
        ["ngspice", "-b", "-o", str(log_path), str(deck_path)],
        check=False,
    )
    log = log_path.read_text()
    if completed.returncode != 0 or "ngspice-42 done" not in log:
        raise RuntimeError(f"ngspice failed for {name}; inspect {log_path}")
    q1_delay = measurement(log, "q1_delay")
    q0_value = measurement(log, "q0_value")
    results.append(
        {
            "corner": name,
            "temperature_c": temperature,
            "q1_sen50_to_dout90_ps": q1_delay * 1e12,
            "q0_at_1p45ns_mv": q0_value * 1e3,
            "pass": q1_delay > 0 and q1_delay < 0.5e-9 and q0_value < 0.33,
        }
    )

csv_path = HERE / "compact_sa_extracted_pvt.csv"
with csv_path.open("w", newline="") as csv_file:
    writer = csv.DictWriter(csv_file, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)
for result in results:
    print(result)
print(csv_path)
