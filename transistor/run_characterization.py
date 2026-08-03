#!/usr/bin/env python3
"""Generate the requested pre-layout PVT/voltage/RC sweep manifest.

The simulator invocation is intentionally kept separate until the Sky130
corner include convention is finalized; this prevents silently mixing model
corners with the wrong temperature or voltage.
"""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent
rows = []
for proc, temp in (("ss", -25), ("tt", 25), ("ff", 125)):
    for vdd in (1.62, 1.80, 1.98):
        for rc, rscale, cscale in (("typ", 1.0, 1.0), ("rmax", 1.25, 1.0), ("cmax", 1.0, 1.25)):
            rows.append((proc, temp, vdd, rc, rscale, cscale))

out = ROOT / "characterization_manifest.csv"
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(("process", "temperature_C", "vdd_V", "rc_case", "r_scale", "c_scale"))
    w.writerows(rows)
print(f"wrote {len(rows)} pre-layout PVT/RC points to {out}")
print("Monte Carlo is a separate post-layout stage; use the same points with mismatch enabled.")
