#!/usr/bin/env python3
"""Validate compact-bitcell release artifacts and emit a JSON summary."""

import json
import os
import re
import sys

import klayout.db as kdb


HERE = os.path.dirname(__file__)
GDS = os.path.join(HERE, "gf180_10t_dualread_compact.gds")
ARRAY_GDS = os.path.join(HERE, "gf180_10t_dualread_compact_abutment_2x2.gds")
NETLIST = os.path.join(
    HERE, "signoff_10t_compact_lvs_final_pitch", "gf180_10t_dualread_compact.cir"
)
LVSDB = os.path.join(
    HERE, "signoff_10t_compact_lvs_final_pitch", "gf180_10t_dualread_compact.lvsdb"
)
DRC_STDOUT = os.path.join(HERE, "compact_drc_release.stdout.log")
ARRAY_DRC_STDOUT = os.path.join(HERE, "compact_abutment_drc_release.stdout.log")
LVS_STDOUT = os.path.join(HERE, "compact_lvs_release.stdout.log")
Q0_LOG = os.path.join(HERE, "compact_q0_final_pitch.log")
Q1_LOG = os.path.join(HERE, "compact_q1_final_pitch.log")
OUT_JSON = os.path.join(HERE, "gf180_10t_compact_release_summary.json")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as stream:
        return stream.read()


def bbox(path, top_name):
    layout = kdb.Layout()
    layout.read(path)
    cell = layout.cell(top_name)
    if cell is None:
        raise AssertionError(f"missing top cell {top_name} in {path}")
    b = cell.bbox()
    return round(b.width() * layout.dbu, 6), round(b.height() * layout.dbu, 6)


def measured(log_text, name):
    match = re.search(rf"^{re.escape(name)}\s*=\s*([+\-0-9.eE]+)", log_text, re.M)
    if not match:
        raise AssertionError(f"missing measurement {name}")
    return float(match.group(1))


def main():
    cell_bbox = bbox(GDS, "gf180_sram10t_2r_compact")
    array_bbox = bbox(ARRAY_GDS, "gf180_sram10t_2r_compact_abutment_2x2")
    assert cell_bbox == (7.0, 9.28), cell_bbox
    assert array_bbox == (14.0, 18.56), array_bbox

    drc_text = read(DRC_STDOUT)
    array_drc_text = read(ARRAY_DRC_STDOUT)
    lvs_text = read(LVS_STDOUT)
    assert "Klayout DRC run is clean. GDS has no DRC violations." in drc_text
    assert "Klayout DRC run is clean. GDS has no DRC violations." in array_drc_text
    assert "Congratulations! Netlists match." in lvs_text

    netlist_text = read(NETLIST)
    subckt = re.search(r"^\.SUBCKT\s+(\S+)\s+(.+)$", netlist_text, re.M)
    assert subckt
    ports = subckt.group(2).split()
    expected_ports = ["bl", "br", "rbl0", "rbl1", "rwl0", "rwl1", "vdd", "vss", "wl"]
    assert ports == expected_ports, ports
    devices = [line for line in netlist_text.splitlines() if line.startswith("M$")]
    assert len(devices) == 10, len(devices)
    assert sum("pfet_03v3" in line and "W=1.2U" in line for line in devices) == 2
    assert sum("nfet_03v3" in line and "W=0.8U" in line for line in devices) == 2
    assert sum("nfet_03v3" in line and "W=0.7U" in line for line in devices) == 6
    assert all("L=0.5U" in line for line in devices)

    q0_text = read(Q0_LOG)
    q1_text = read(Q1_LOG)
    q0 = [measured(q0_text, "rbl0_q0"), measured(q0_text, "rbl1_q0")]
    q1 = [measured(q1_text, "rbl0_q1"), measured(q1_text, "rbl1_q1")]
    assert min(q0) > 2.9, q0
    assert max(q1) < 0.1, q1
    assert abs(q0[0] - q0[1]) < 1e-6, q0
    assert abs(q1[0] - q1[1]) < 1e-6, q1

    lvsdb_text = read(LVSDB)
    advisory = "Must-connect subnets of vss must be connected further up in the hierarchy" in lvsdb_text
    area = cell_bbox[0] * cell_bbox[1]
    baseline_area = 496.510
    summary = {
        "top": "gf180_sram10t_2r_compact",
        "cell_um": {"width": cell_bbox[0], "height": cell_bbox[1], "area": area},
        "baseline_area_um2": baseline_area,
        "area_reduction_percent": 100.0 * (baseline_area - area) / baseline_area,
        "drc_clean": True,
        "abutment_2x2_drc_clean": True,
        "lvs_match": True,
        "ports": ports,
        "device_count": len(devices),
        "tt_3v3_25c_read_volts": {"q0": q0, "q1": q1},
        "hierarchical_vss_advisory": advisory,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"PASS: wrote {OUT_JSON}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise
