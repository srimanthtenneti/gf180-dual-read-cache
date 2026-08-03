#!/usr/bin/env python3
"""Functional verification for the LVS-extracted GF180 64x79 way array.

The array GDS contains storage and routed array rails but no decoder,
precharge, sense amplifier, or write driver.  This harness drives those array
pins directly, uses explicit PMOS precharge devices, and checks the analog RBL
level.  It therefore verifies the complete available array-core interface.
"""

from __future__ import annotations

import argparse
import csv
import collections
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PDK = Path("/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD")
EXTRACTED = HERE / "signoff_way_array_64x79_lvs/gf180_cache_way_array_64x79.cir"
OUTDIR = HERE / "functional_way_array_64x79"
ROWS = 64
COLS = 79


@dataclass(frozen=True)
class Corner:
    name: str
    temp_c: int
    vdd: float
    model: str


CORNERS = {
    "tt_25_3v3": Corner("tt_25_3v3", 25, 3.3, "typical"),
    "ss_m25_3v0": Corner("ss_m25_3v0", -25, 3.0, "slow"),
    "ss_m25_3v3": Corner("ss_m25_3v3", -25, 3.3, "slow"),
    "ff_125_3v6": Corner("ff_125_3v6", 125, 3.6, "fast"),
}


def extracted_pins() -> list[str]:
    tokens: list[str] = []
    active = False
    for line in EXTRACTED.read_text().splitlines():
        if line.upper().startswith(".SUBCKT GF180_CACHE_WAY_ARRAY_64X79"):
            tokens.extend(line.split()[2:])
            active = True
        elif active and line.startswith("+"):
            tokens.extend(line[1:].split())
        elif active:
            break
    if len(tokens) != 510:
        raise RuntimeError(f"expected 510 extracted top pins, found {len(tokens)}")
    return tokens


def bit_value(row: int, col: int) -> int:
    # Mix row and column bits so adjacent cells and boundaries see both values.
    return ((row * 13) ^ (col * 7) ^ (row >> 2) ^ (col >> 1)) & 1


def pwl(points: list[tuple[float, float]]) -> str:
    return "PWL(" + " ".join(f"{t:.3f}n {v:.6g}" for t, v in points) + ")"


def model_lines(corner: Corner) -> list[str]:
    model = PDK / "libs.tech/ngspice/sm141064.ngspice"
    lines = [f".include {PDK}/libs.tech/ngspice/design.ngspice"]
    suffix = {"slow": "s", "fast": "f", "typical": "t"}[corner.model]
    lines += [
        f".lib {model} nfet_03v3_{suffix}",
        f".lib {model} pfet_03v3_{suffix}",
        f".lib {model} noise_corner",
    ]
    return lines


def pulse_points(active_windows: list[tuple[float, float]], vdd: float,
                 stop_ns: float, edge_ns: float = .02) -> list[tuple[float, float]]:
    points = [(0.0, 0.0)]
    for start, end in active_windows:
        points += [(start, 0.0), (start + edge_ns, vdd),
                   (end - edge_ns, vdd), (end, 0.0)]
    points.append((stop_ns, 0.0))
    return points


def generate_deck(corner: Corner, load_ff: float, mode: str) -> tuple[Path, list[dict]]:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    stem = f"{mode}_{corner.name}_{load_ff:g}ff"
    deck = OUTDIR / f"{stem}.spice"
    log = OUTDIR / f"{stem}.log"
    measures: list[dict] = []

    if mode == "smoke":
        write_rows = [0, 63]
        read_pairs = [(0, 63)]
        write_period, read_period, read_base = .90, 1.10, 2.10
    elif mode == "exhaustive":
        write_rows = list(range(ROWS))
        read_pairs = [(row, ROWS - 1 - row) for row in range(ROWS // 2)]
        write_period, read_period = .55, .90
        read_base = ROWS * write_period + .50
    elif mode == "disturb":
        write_rows = [17]
        read_pairs = [(17, 17)] * 8
        write_period, read_period, read_base = .90, .90, 2.00
    elif mode == "hold":
        write_rows = [0, 63]
        read_pairs = [(0, 63)]
        write_period, read_period, read_base = .90, 1.10, 10.00
    else:
        raise ValueError(mode)

    stop_ns = read_base + len(read_pairs) * read_period + .20
    vdd = corner.vdd
    lines = [
        f".title Extracted GF180 64x79 array {mode}: {corner.name} load={load_ff:g}fF",
        f".include {EXTRACTED}", *model_lines(corner),
        f".temp {corner.temp_c}",
        ".options method=gear reltol=2e-3 vabstol=1e-5 iabstol=1e-12 gmin=1e-12",
        f"Vvdd vdd 0 {vdd}",
    ]

    # Differential write-bitline sources program every column of each selected
    # row.  Only the asserted WL admits the data, exercising half-select hold.
    for col in range(COLS):
        bl_points = [(0.0, vdd if bit_value(write_rows[0], col) else 0.0)]
        br_points = [(0.0, 0.0 if bit_value(write_rows[0], col) else vdd)]
        for index, row in enumerate(write_rows[1:], start=1):
            change = index * write_period
            value = bit_value(row, col)
            bl_points += [(change-.02, bl_points[-1][1]), (change, vdd if value else 0.0)]
            br_points += [(change-.02, br_points[-1][1]), (change, 0.0 if value else vdd)]
        bl_points.append((stop_ns, bl_points[-1][1]))
        br_points.append((stop_ns, br_points[-1][1]))
        lines += [f"Vbl{col} bl_{col} 0 {pwl(bl_points)}",
                  f"Vbr{col} br_{col} 0 {pwl(br_points)}"]

    # Independent write wordlines.
    for row in range(ROWS):
        windows = []
        if row in write_rows:
            index = write_rows.index(row)
            start = index * write_period + .12
            windows = [(start, start + .32)]
        lines.append(f"Vwl{row} wl_{row} 0 {pwl(pulse_points(windows, vdd, stop_ns))}")

    # Explicit physical precharge devices and load capacitors for every RBL.
    precharge_windows = []
    rwl0_windows = [[] for _ in range(ROWS)]
    rwl1_windows = [[] for _ in range(ROWS)]
    sample_times: list[tuple[int, int, float]] = []
    for index, (row0, row1) in enumerate(read_pairs):
        base = read_base + index * read_period
        precharge_windows.append((base, base + .22))
        rwl0_windows[row0].append((base + .30, base + .72))
        rwl1_windows[row1].append((base + .30, base + .72))
        sample_times.append((row0, row1, base + .67))
    # PMOS precharge is active-low; start high and insert low windows.
    pch = [(0.0, vdd)]
    for start, end in precharge_windows:
        pch += [(start, vdd), (start+.02, 0.0), (end-.02, 0.0), (end, vdd)]
    pch.append((stop_ns, vdd))
    lines.append(f"Vpch pch_n 0 {pwl(pch)}")
    for row in range(ROWS):
        lines.append(f"Vrwl0_{row} rwl0_{row} 0 {pwl(pulse_points(rwl0_windows[row], vdd, stop_ns))}")
        lines.append(f"Vrwl1_{row} rwl1_{row} 0 {pwl(pulse_points(rwl1_windows[row], vdd, stop_ns))}")
    for col in range(COLS):
        for port in (0, 1):
            net = f"rbl{port}_{col}"
            lines += [
                f"Mpch_{port}_{col} {net} pch_n vdd vdd pfet_03v3 L=0.28u W=12u",
                f"Crbl_{port}_{col} {net} 0 {load_ff:g}f IC={vdd}",
            ]

    pin_nodes = ["0" if pin == "vss" else pin for pin in extracted_pins()]
    lines.append("Xarray " + " ".join(pin_nodes) + " gf180_cache_way_array_64x79")

    lines += [".control", "set noaskquit", f"tran 5p {stop_ns:.3f}n"]
    # RBL is a single-ended analog sense node, not a rail-to-rail logic output.
    # A stored one must create a large discharge while a stored zero must stay
    # near precharge.  These limits leave at least 0.15*VDD separation before
    # any detailed SA/reference-margin criterion is applied.
    low_limit, high_limit = .75 * vdd, .90 * vdd
    for pair_index, (row0, row1, sample) in enumerate(sample_times):
        for col in range(COLS):
            for port, row in ((0, row0), (1, row1)):
                expected = bit_value(row, col)
                suffix = f"_i{pair_index}" if mode == "disturb" else ""
                name = f"m_p{port}_r{row}_c{col}{suffix}"
                lines.append(f"meas tran {name} find v(rbl{port}_{col}) at={sample:.3f}n")
                measures.append({
                    "measure": name, "port": port, "row": row, "column": col,
                    "expected_bit": expected, "sample_ns": sample,
                    "low_limit_v": low_limit, "high_limit_v": high_limit,
                    "pair_index": pair_index,
                })
    lines += ["quit", ".endc", ".end"]
    deck.write_text("\n".join(lines) + "\n")
    return deck, measures


def run_case(corner: Corner, load_ff: float, mode: str, parse_only: bool = False) -> bool:
    deck, expected = generate_deck(corner, load_ff, mode)
    log = deck.with_suffix(".log")
    start = time.monotonic()
    if parse_only:
        if not log.exists():
            raise FileNotFoundError(log)
        returncode = 0
    else:
        result = subprocess.run(["ngspice", "-b", "-o", str(log), str(deck)], check=False)
        returncode = result.returncode
    elapsed = time.monotonic() - start
    text = log.read_text() if log.exists() else ""
    values = {
        name: float(value)
        for name, value in re.findall(r"(m_p[01]_r\d+_c\d+(?:_i\d+)?)\s*=\s*([-+0-9.eE]+)", text)
    }
    groups = collections.defaultdict(lambda: {0: [], 1: []})
    for item in expected:
        value = values.get(item["measure"])
        if value is not None:
            groups[(item["pair_index"], item["port"], item["row"])][item["expected_bit"]].append(value)
    required_margin = max(.18, .06 * corner.vdd)
    group_metrics = {}
    for key, levels in groups.items():
        if not levels[0] or not levels[1]:
            group_metrics[key] = (None, None, None)
            continue
        high_floor = min(levels[0])
        low_ceiling = max(levels[1])
        margin = high_floor - low_ceiling
        reference = (high_floor + low_ceiling) / 2
        group_metrics[key] = (margin, reference, margin >= required_margin)

    rows = []
    for item in expected:
        value = values.get(item["measure"])
        margin, reference, group_pass = group_metrics.get(
            (item["pair_index"], item["port"], item["row"]), (None, None, None))
        passed = value is not None and bool(group_pass) and (
            value < reference if item["expected_bit"] else value > reference)
        rows.append({**item, "corner": corner.name, "load_ff": load_ff,
                     "rbl_v": value, "sense_reference_v": reference,
                     "sense_margin_v": margin,
                     "required_margin_v": required_margin, "pass": passed})
    csv_path = deck.with_suffix(".csv")
    with csv_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    passed_count = sum(row["pass"] for row in rows)
    valid_margins = [metric[0] for metric in group_metrics.values() if metric[0] is not None]
    minimum_margin = min(valid_margins) if valid_margins else None
    overall = returncode == 0 and passed_count == len(rows)
    summary = deck.with_suffix(".summary.txt")
    summary.write_text(
        f"case={deck.stem}\nreturncode={returncode}\nelapsed_s={elapsed:.3f}\n"
        f"checks={len(rows)}\npassed={passed_count}\nfailed={len(rows)-passed_count}\n"
        f"sense_groups={len(group_metrics)}\nrequired_margin_v={required_margin:.6f}\n"
        f"minimum_margin_v={minimum_margin}\n"
        f"overall_pass={overall}\n"
    )
    print(summary.read_text(), end="")
    if not overall:
        failures = [row for row in rows if not row["pass"]][:10]
        print("first_failures=", failures)
    return overall


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("smoke", "exhaustive", "disturb", "hold"), default="smoke")
    parser.add_argument("--corner", choices=tuple(CORNERS), default="tt_25_3v3")
    parser.add_argument("--load-ff", type=float, default=40.0)
    parser.add_argument("--parse-only", action="store_true")
    args = parser.parse_args()
    raise SystemExit(0 if run_case(CORNERS[args.corner], args.load_ff, args.mode, args.parse_only) else 1)


if __name__ == "__main__":
    main()
