#!/usr/bin/env python3
"""Propagate GF180 NLDM tables through the cache read critical paths.

This is a deterministic, dependency-free timing calculation.  It uses the
official GF180 standard-cell Liberty tables, explicit fanout capacitances, the
measured 10T read-access gate capacitance, and OpenRCX M3 RC scaled to the
448 um local wordline.  It is pre-layout timing, not extracted signoff.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path


HERE = Path(__file__).resolve().parent
PDK = Path(
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"
)
LIBDIR = PDK / "libs.ref/gf180mcu_fd_sc_mcu9t5v0/lib"
PREFIX = "gf180mcu_fd_sc_mcu9t5v0__"

# Official libraries available for the 3.3 V nominal standard-cell family.
CORNERS = {
    "ss_n40_3v00": "gf180mcu_fd_sc_mcu9t5v0__ss_n40C_3v00.lib",
    "ss_125_3v00": "gf180mcu_fd_sc_mcu9t5v0__ss_125C_3v00.lib",
    "tt_25_3v30": "gf180mcu_fd_sc_mcu9t5v0__tt_025C_3v30.lib",
    "ff_125_3v60": "gf180mcu_fd_sc_mcu9t5v0__ff_125C_3v60.lib",
}

# OpenRCX values for a 1.000 mm, minimum-width M3 coupon, scaled to 448 um.
RC_1MM = {
    "min": (225.699, 0.073786),
    "nom": (325.127, 0.0771655),
    "max": (516.323, 0.080855),
}
RWL_LENGTH_SCALE = 0.448
ACCESS_GATE_CAP_PF = 0.001452683  # ngspice charge integration, W/L=0.7/0.5 um
PREDECODE_WIRE_CAP_PF = 0.046  # 0.6 mm-class local spine, conservative M3 estimate
FINAL_OUTPUT_LOAD_PF = 0.020
INPUT_SLEW_NS = 0.050


def matching_brace(text: str, open_at: int) -> int:
    depth = 0
    for pos in range(open_at, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return pos
    raise ValueError("unterminated Liberty group")


def group(text: str, pattern: str, start: int = 0) -> str:
    match = re.search(pattern, text[start:])
    if not match:
        raise KeyError(pattern)
    begin = start + match.start()
    open_at = text.find("{", begin)
    return text[begin : matching_brace(text, open_at) + 1]


def groups(text: str, pattern: str) -> list[str]:
    result = []
    offset = 0
    while True:
        match = re.search(pattern, text[offset:])
        if not match:
            break
        begin = offset + match.start()
        open_at = text.find("{", begin)
        end = matching_brace(text, open_at) + 1
        result.append(text[begin:end])
        offset = end
    return result


def numbers(quoted: str) -> list[float]:
    return [float(value) for value in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", quoted)]


def table(block: str, name: str) -> tuple[list[float], list[float], list[list[float]]]:
    tab = group(block, rf"\b{name}\s*\([^)]*\)\s*\{{")
    x = numbers(re.search(r"index_1\s*\(\s*\"([^\"]+)\"\s*\)", tab).group(1))
    y = numbers(re.search(r"index_2\s*\(\s*\"([^\"]+)\"\s*\)", tab).group(1))
    values_match = re.search(r"values\s*\((.*?)\)\s*;", tab, re.S)
    flat = []
    for quoted_row in re.findall(r'"([^"]*)"', values_match.group(1), re.S):
        flat.extend(numbers(quoted_row))
    if len(flat) != len(x) * len(y):
        raise ValueError(f"bad {name} table: {len(flat)} values, expected {len(x)*len(y)}")
    rows = [flat[i * len(y) : (i + 1) * len(y)] for i in range(len(x))]
    return x, y, rows


def interpolate(axis: list[float], value: float) -> tuple[int, int, float]:
    value = min(max(value, axis[0]), axis[-1])
    for hi in range(1, len(axis)):
        if value <= axis[hi]:
            lo = hi - 1
            frac = (value - axis[lo]) / (axis[hi] - axis[lo])
            return lo, hi, frac
    return len(axis) - 2, len(axis) - 1, 1.0


def lookup(tab: tuple[list[float], list[float], list[list[float]]], xval: float, yval: float) -> float:
    x, y, vals = tab
    x0, x1, fx = interpolate(x, xval)
    y0, y1, fy = interpolate(y, yval)
    v0 = vals[x0][y0] * (1 - fy) + vals[x0][y1] * fy
    v1 = vals[x1][y0] * (1 - fy) + vals[x1][y1] * fy
    return v0 * (1 - fx) + v1 * fx


@dataclass
class Library:
    text: str

    def cell(self, suffix: str) -> str:
        return group(self.text, rf"\bcell\({re.escape(PREFIX + suffix)}\)\s*\{{")

    def area(self, suffix: str) -> float:
        return float(re.search(r"\barea\s*:\s*([0-9.eE+-]+)", self.cell(suffix)).group(1))

    def cap(self, suffix: str, pin_name: str) -> float:
        pin = group(self.cell(suffix), rf"\bpin\({re.escape(pin_name)}\)\s*\{{")
        return float(re.search(r"\bcapacitance\s*:\s*([0-9.eE+-]+)", pin).group(1))

    def arc(self, suffix: str, related_pin: str, edge: str, slew: float, load: float) -> tuple[float, float]:
        cell = self.cell(suffix)
        output_names = ("ZN", "Z")
        arc_blocks = []
        for output in output_names:
            try:
                pin = group(cell, rf"\bpin\({output}\)\s*\{{")
            except KeyError:
                continue
            for timing in groups(pin, r"\btiming\s*\(\s*\)\s*\{"):
                rel = re.search(r"related_pin\s*:\s*\"([^\"]+)\"", timing)
                if rel and rel.group(1) == related_pin:
                    arc_blocks.append(timing)
        if not arc_blocks:
            raise KeyError(f"no {suffix}:{related_pin} timing arc")
        delay_name = "cell_rise" if edge == "rise" else "cell_fall"
        slew_name = "rise_transition" if edge == "rise" else "fall_transition"
        candidates = []
        for arc_block in arc_blocks:
            try:
                delay = lookup(table(arc_block, delay_name), slew, load)
                out_slew = lookup(table(arc_block, slew_name), slew, load)
            except KeyError:
                continue
            candidates.append((delay, out_slew))
        if not candidates:
            raise KeyError(f"no tabulated {suffix}:{related_pin}:{edge} arc")
        return max(candidates, key=lambda item: item[0])


def stage(lib: Library, name: str, pin: str, edge: str, slew: float, load: float, rows: list[dict]) -> tuple[float, float]:
    delay, out_slew = lib.arc(name, pin, edge, slew, load)
    rows.append({
        "stage": name, "related_pin": pin, "edge": edge,
        "load_pf": load, "input_slew_ns": slew,
        "delay_ns": delay, "output_slew_ns": out_slew,
    })
    return delay, out_slew


def decoder_path(lib: Library, rc_name: str) -> tuple[float, list[dict], float]:
    wire_r_1mm, wire_c_1mm = RC_1MM[rc_name]
    wire_r = wire_r_1mm * RWL_LENGTH_SCALE
    wire_c = wire_c_1mm * RWL_LENGTH_SCALE
    rwl_load = wire_c + 64 * ACCESS_GATE_CAP_PF
    rows = []
    slew = INPUT_SLEW_NS
    total = 0.0
    stages = (
        ("inv_4", "I", "rise", 2 * lib.cap("nand2_4", "A1")),
        ("nand2_4", "A1", "fall", 4 * lib.cap("buf_4", "I")),
        ("buf_4", "I", "fall", 4 * lib.cap("nor4_4", "A1") + PREDECODE_WIRE_CAP_PF / 4),
        ("nor4_4", "A1", "rise", lib.cap("buf_4", "I")),
        ("buf_4", "I", "rise", lib.cap("buf_12", "I")),
        ("buf_12", "I", "rise", rwl_load),
    )
    for name, pin, edge, load in stages:
        delay, slew = stage(lib, name, pin, edge, slew, load, rows)
        total += delay
    # Far-end Elmore term for uniformly distributed RWL gate and wire loading.
    wire_elmore_ns = 0.5 * wire_r * rwl_load * 1e-3
    total += wire_elmore_ns
    return total, rows, wire_elmore_ns


def tag_path_to_hit(lib: Library) -> tuple[float, list[dict]]:
    rows = []
    slew = INPUT_SLEW_NS
    total = 0.0
    stages = (
        ("aoi22_4", "A1", "fall", lib.cap("or4_4", "A1")),
        ("or4_4", "A1", "fall", lib.cap("nor4_4", "A1")),
        ("nor4_4", "A1", "rise", lib.cap("buf_4", "I")),
        ("buf_4", "I", "rise", 4 * lib.cap("buf_12", "I")),
        ("buf_12", "I", "rise", 16 * lib.cap("aoi22_4", "A2")),
    )
    for name, pin, edge, load in stages:
        delay, slew = stage(lib, name, pin, edge, slew, load, rows)
        total += delay
    return total, rows


def way_mux_from_data(lib: Library, input_slew: float = 0.10) -> tuple[float, list[dict]]:
    rows = []
    total = 0.0
    delay, slew = stage(lib, "aoi22_4", "A1", "fall", input_slew,
                        lib.cap("nand2_4", "A1"), rows)
    total += delay
    delay, slew = stage(lib, "nand2_4", "A1", "rise", slew,
                        FINAL_OUTPUT_LOAD_PF, rows)
    total += delay
    return total, rows


def way_mux_from_hit(lib: Library, hit_slew: float) -> tuple[float, list[dict]]:
    rows = []
    total = 0.0
    delay, slew = stage(lib, "aoi22_4", "A2", "fall", hit_slew,
                        lib.cap("nand2_4", "A1"), rows)
    total += delay
    delay, slew = stage(lib, "nand2_4", "A1", "rise", slew,
                        FINAL_OUTPUT_LOAD_PF, rows)
    total += delay
    return total, rows


def area_summary(lib: Library) -> list[tuple[str, float]]:
    decoder = (7 * lib.area("inv_4") + 12 * lib.area("nand2_4") +
               48 * lib.area("buf_4") +
               64 * lib.area("nor4_4") + 64 * lib.area("buf_4") +
               64 * lib.area("buf_12"))
    waymux = 128 * lib.area("aoi22_4") + 64 * lib.area("nand2_4")
    write_bit = lib.area("inv_4") + 2 * lib.area("bufz_16")
    tag_way = (14 * lib.area("aoi22_4") + 4 * lib.area("or4_4") +
               lib.area("nor4_4") + lib.area("buf_4") +
               4 * lib.area("buf_12") + lib.area("tiel"))
    return [
        ("one_64row_decoder", decoder),
        ("one_64bit_way_mux", waymux),
        ("one_write_driver_bit", write_bit),
        ("one_14bit_tag_way", tag_way),
    ]


def main() -> None:
    summary_rows = []
    detail_rows = []
    for corner, filename in CORNERS.items():
        lib = Library((LIBDIR / filename).read_text())
        tag_delay, tag_stages = tag_path_to_hit(lib)
        hit_slew = tag_stages[-1]["output_slew_ns"]
        hit_mux_delay, hit_mux_stages = way_mux_from_hit(lib, hit_slew)
        data_mux_delay, data_mux_stages = way_mux_from_data(lib)
        for rc_name in RC_1MM:
            decode_delay, decode_stages, elmore = decoder_path(lib, rc_name)
            summary_rows.append({
                "corner": corner,
                "rc_corner": rc_name,
                "decoder_to_rwl_ps": 1000 * decode_delay,
                "decoder_wire_elmore_ps": 1000 * elmore,
                "tag_to_waymux_out_ps": 1000 * (tag_delay + hit_mux_delay),
                "sense_data_to_waymux_out_ps": 1000 * data_mux_delay,
                "rwl_load_ff": 1000 * decode_stages[-1]["load_pf"],
            })
            for path_name, path_rows in (
                ("decoder", decode_stages),
                ("tag", tag_stages),
                ("way_mux_from_hit", hit_mux_stages),
                ("way_mux_from_data", data_mux_stages),
            ):
                for index, row in enumerate(path_rows):
                    detail_rows.append({"corner": corner, "rc_corner": rc_name,
                                        "path": path_name, "stage_index": index, **row})

    with (HERE / "periphery_timing_summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)
    with (HERE / "periphery_timing_stages.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=detail_rows[0].keys())
        writer.writeheader()
        writer.writerows(detail_rows)

    tt = Library((LIBDIR / CORNERS["tt_25_3v30"]).read_text())
    with (HERE / "periphery_cell_area.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("block", "stdcell_area_um2"))
        writer.writerows(area_summary(tt))

    print(f"wrote {HERE / 'periphery_timing_summary.csv'}")
    print(f"wrote {HERE / 'periphery_timing_stages.csv'}")
    print(f"wrote {HERE / 'periphery_cell_area.csv'}")
    for row in summary_rows:
        if row["rc_corner"] == "max":
            print(
                f"{row['corner']:14s} maxRC decoder={row['decoder_to_rwl_ps']:.1f} ps "
                f"tag+waymux={row['tag_to_waymux_out_ps']:.1f} ps "
                f"data-waymux={row['sense_data_to_waymux_out_ps']:.1f} ps"
            )


if __name__ == "__main__":
    main()
