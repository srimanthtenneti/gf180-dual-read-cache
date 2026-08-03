#!/usr/bin/env python3
"""Run deterministic PVT checks for the extracted 10T cell plus dual SAs."""

from __future__ import annotations

import bisect
import csv
import subprocess
from pathlib import Path


ROOT = Path("/home/srimanth/cache_tile")
SA_DIR = ROOT / "sense_amp"
BASE_TB = SA_DIR / "tb_extracted_cell_dual_sa_ss_m25_40ff.spice"

CORNERS = (
    ("ss_m25", "s", "s", -25),
    ("tt_25", "t", "t", 25),
    ("ff_125", "f", "f", 125),
)


def crossing(rows, column, threshold, rising, start=0.0):
    for left, right in zip(rows, rows[1:]):
        if right[0] < start:
            continue
        hit = (
            left[column] < threshold <= right[column]
            if rising
            else left[column] > threshold >= right[column]
        )
        if hit:
            return left[0] + (threshold - left[column]) * (
                right[0] - left[0]
            ) / (right[column] - left[column])
    return None


def value_at(rows, when, column):
    times = [row[0] for row in rows]
    index = bisect.bisect_left(times, when)
    left, right = rows[index - 1], rows[index]
    return left[column] + (right[column] - left[column]) * (
        when - left[0]
    ) / (right[0] - left[0])


def read_wrdata(path):
    rows = []
    keep = (0, 3, 5, 7, 9, 11, 13, 15, 17, 19)
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) >= 20:
            rows.append(tuple(float(fields[index]) for index in keep))
    return rows


def main():
    base = BASE_TB.read_text()
    results = []
    for name, nfet, pfet, temperature in CORNERS:
        tb_path = SA_DIR / f"generated_integrated_sa_{name}.spice"
        log_path = SA_DIR / f"integrated_sa_{name}.log"
        data_path = SA_DIR / f"integrated_sa_{name}_waveforms.dat"

        deck = base.replace("nfet_03v3_s", f"nfet_03v3_{nfet}")
        deck = deck.replace("pfet_03v3_s", f"pfet_03v3_{pfet}")
        deck = deck.replace(".temp -25", f".temp {temperature}")
        deck = deck.replace(
            str(SA_DIR / "extracted_cell_dual_sa_ss_m25_40ff_waveforms.dat"),
            str(data_path),
        )
        tb_path.write_text(deck)
        with log_path.open("w") as log_file:
            completed = subprocess.run(
                ["ngspice", "-b", str(tb_path)],
                stdout=log_file,
                stderr=subprocess.STDOUT,
                check=False,
            )
        if completed.returncode != 0 or not data_path.exists():
            raise RuntimeError(f"ngspice failed for {name}; inspect {log_path}")

        rows = read_wrdata(data_path)
        rwl50 = crossing(rows, 1, 1.65, True)
        sen50 = crossing(rows, 2, 1.65, True)
        q1_port0_90 = crossing(rows, 6, 2.97, True, sen50)
        q1_port1_90 = crossing(rows, 8, 2.97, True, sen50)
        q0_port0_max = max(row[7] for row in rows if sen50 <= row[0] <= 2.1e-9)
        q0_port1_max = max(row[9] for row in rows if sen50 <= row[0] <= 2.1e-9)
        q1_valid = q1_port0_90 is not None and q1_port1_90 is not None
        results.append(
            {
                "corner": name,
                "temperature_c": temperature,
                "rwl_to_sen_ps": (sen50 - rwl50) * 1e12,
                "q1_margin_mv": (value_at(rows, sen50, 5) - value_at(rows, sen50, 3))
                * 1e3,
                "q0_margin_mv": (value_at(rows, sen50, 4) - value_at(rows, sen50, 5))
                * 1e3,
                "port0_rwl_to_90_ps": (
                    (q1_port0_90 - rwl50) * 1e12 if q1_valid else ""
                ),
                "port1_rwl_to_90_ps": (
                    (q1_port1_90 - rwl50) * 1e12 if q1_valid else ""
                ),
                "q0_port0_max_v": q0_port0_max,
                "q0_port1_max_v": q0_port1_max,
                "pass": q0_port0_max < 0.33
                and q0_port1_max < 0.33
                and q1_valid,
            }
        )

    csv_path = SA_DIR / "integrated_sa_characterization.csv"
    with csv_path.open("w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    for result in results:
        print(result)
    print(csv_path)


if __name__ == "__main__":
    main()
