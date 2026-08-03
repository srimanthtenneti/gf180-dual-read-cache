# GF180 dual-read single-ended sense amplifier

## Selected implementation

The selected circuit is `gf180_singleended_latch_sa.spice`.  Each read port
uses an 11-transistor clocked voltage-latch sense amplifier.  It compares the
single-ended data read bitline (`RBL`) against a PVT-tracking replica
(`RBL_REF`).  The latch is based on the same voltage-sampling principle used
by OpenRAM sense amplifiers, adapted to GF180 3.3 V devices and this 10T
cell's read polarity.

When `SEN=0`, two PMOS input devices sample the near-VDD bitline voltages onto
the symmetric latch nodes.  When `SEN` rises, the bitlines are isolated and a
cross-coupled CMOS latch regenerates the sampled difference.  Separate output
inverters provide rail-to-rail `DOUT/DOUT_B` without placing the external load
directly on the regenerative nodes.  `DOUT=1` means the selected cell stored
`Q=1` and discharged its read bitline.

The latch uses legal minimum-length 3.3 V devices (`L=0.28 um`), a `12 um`
tail device, symmetric `2 um` NMOS / `4 um` PMOS latch devices, `3 um` PMOS
sampling devices, and `2 um` NMOS / `4 um` PMOS output inverters.  Each output
was tested with 20 fF load.

The selected reference is `gf180_tracking_rbl_reference.spice`.  Its two
series read devices are `0.47 um`, versus `0.70 um` in the bitcell read stack.
This 67% replica strength was selected to balance the stored-0 and stored-1
margins over the anchor corners; the earlier half-width replica failed the
FF/125 C stored-0 glitch criterion.

## Timing contract

- Precharge the data and reference bitlines before the read cycle.
- Assert `RWL` for the selected read port.
- Assert `SEN` 120 ps after the RWL 50% crossing.
- Treat `DOUT` as rail-valid when it has crossed 90% VDD.
- Return `SEN` low before the next decision to reset both latch nodes.

## Deterministic extracted-cell results

The data bitcell netlist is the KLayout-LVS device extraction of
`gf180_10t_dualread_compact.gds`.  Every data and reference bitline has 40 fF
load; both sense outputs have 20 fF load.  Both independent read ports and
both stored polarities are exercised simultaneously.

| Corner | Temperature | Q=1 margin | Q=0 margin | RWL50 to DOUT=90% | Result |
|---|---:|---:|---:|---:|---:|
| SS | -25 C | 97.98 mV | 161.95 mV | 417.94 ps | PASS |
| TT | 25 C | 102.26 mV | 165.99 mV | 390.55 ps | PASS |
| FF | 125 C | 132.50 mV | 130.04 mV | 377.77 ps | PASS |

Reproduce these results with:

```bash
cd /home/srimanth/cache_tile
python3 sense_amp/run_integrated_sa_characterization.py
```

The detailed values are written to `integrated_sa_characterization.csv`, and
each corner retains its generated testbench, ngspice log, and waveform data.

## Physical implementation

The `layout/` directory contains reproducible GF180 PCell layouts for both
circuits:

| Cell | Devices | Boundary | Area | Full GF180 DRC | LVS |
|---|---:|---:|---:|---:|---:|
| `gf180_se_latch_sa_compact` (selected) | 11 | 23.0 um x 14.0 um | 322.0 um2 | CLEAN | MATCH |
| `gf180_se_latch_sa` (baseline) | 11 | 38.4 um x 22.0 um | 844.8 um2 | CLEAN | MATCH |
| `gf180_tracking_rbl_ref` | 2 | 8.5 um x 7.0 um | 59.5 um2 | CLEAN | MATCH |

The selected compact layout recovers 522.8 um2, or 61.9% of the baseline
boundary area, without changing the schematic W/L values.  It folds the 12 um
tail into six 2 um fingers and the 4 um PMOS devices into two 2 um fingers,
uses shared diffusion inside each logical device, places PMOS and NMOS in two
rows, merges the equipotential PMOS wells, and routes PMOS drops on M4 while
retaining the ordered horizontal M3 buses.  The data and reference halves are
geometrically mirrored around the tail.  Output inverters still isolate the
regenerative nodes from output loading.

The KLayout-LVS extracted amplifier netlist was also simulated at the critical
SS/-25 C, 3.3 V point with 20 fF output loads and a 50 mV differential input.
The compact extraction reaches 90% VDD 287.182 ps after the SEN 50% crossing,
versus 293.649 ps for the baseline extraction.  Its opposite decision is
0.086 mV at 1.45 ns.  The compact extracted netlist also passes the same 50 mV
decision at all three anchor corners:

| Corner | SEN50 to DOUT=90% | Opposite output at 1.45 ns | Result |
|---|---:|---:|---:|
| SS/-25 C | 287.182 ps | 0.086 mV | PASS |
| TT/25 C | 267.349 ps | 0.063 mV | PASS |
| FF/125 C | 271.815 ps | 0.190 mV | PASS |

The reproducible PVT script and result table are
`layout/run_compact_sa_extracted_pvt.py` and
`layout/compact_sa_extracted_pvt.csv`.

## Validation boundary

The current evidence proves full foundry-runset DRC cleanliness, schematic
connectivity equivalence, and device-extracted deterministic function.  The
LVS extraction includes device geometry/parasitic source-drain areas and
perimeters, but it is not a distributed interconnect-RC extraction.  Column
integration, extracted interconnect RC, mismatch/offset Monte Carlo, and yield
analysis remain separate steps before a silicon-ready SRAM macro claim.
