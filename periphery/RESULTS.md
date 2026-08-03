# GF180 cache periphery implementation and timing

## Outcome

The two-port functional slice and the transistor-level read-critical
periphery are implemented.  The low-latency path uses custom 3.3 V devices;
the GF180 9-track standard-cell implementation is retained as a static
fallback and as a logic/layout reference.

At SS, -25 C, 3.3 V, and maximum extracted M3 RC, the custom decoder reaches
the far end of the 64-cell RWL in **514.84 ps**.  The dynamic tag hit is ready
in **703.38 ps**, and the one-hot transmission-gate way selector adds
**44.78 ps** for a 20 fF output load.

Using the previously integrated extracted bitcell+sense result of 417.94 ps
from RWL to data-valid, the component-summed SS/-25 C/3.3 V/max-RC read estimate
is:

`514.84 ps decoder + 417.94 ps cell/sense + 44.78 ps way mux = 977.56 ps`.

The tag is evaluated in parallel and is ready before the sensed data in that
case (`703.38 ps < 514.84 + 417.94 ps`).  This is a timing budget assembled from
independently simulated components, not yet one post-layout, co-simulated
measurement.

At TT, 25 C, 3.3 V, and maximum RC, the corresponding component sum is
`471.98 + 390.55 + 40.77 = 903.30 ps`.

## Implemented blocks

| Block | Implementation |
|---|---|
| Address partition | 10 bank + 3 group + 2 mat + 6 row set hierarchy |
| Local row decode | Custom dual 3-to-8 predecode, NAND3 final, tapered RWL driver |
| Read ports | Fully duplicated decoder, RWL, RBL, sense, tag, and mux paths |
| Tag compare | 14-bit dual-rail dynamic matchline with one-mismatch replica |
| Way selection | One-hot complementary-control transmission-gate 4:1 mux |
| Read precharge | 12 um/0.28 um PMOS per single-ended RBL |
| Write driver | Differential tri-state CMOS driver, 40 fF/side characterized |
| Static fallback | GF180 9t5v0 standard-cell decoder/tag/mux/write driver |
| Read control | Explicit precharge, wordline, and sense phase contract |

## Custom decoder PVT and RC

The RWL is 448 um M3. RC values are scaled from independently extracted 1 mm
minimum-width M3 coupons. The load also includes 64 measured 0.7/0.5 um
read-access gates (1.452683 fF each).

| Device corner | VDD | RC | Address-to-far-RWL | RWL 10-90 slew |
|---|---:|---|---:|---:|
| SS, -25 C | 3.0 V | min / nom / max | 555.46 / 558.25 / 563.38 ps | 106.04 / 110.62 / 120.21 ps |
| SS, -25 C | 3.3 V | min / nom / max | 506.85 / 509.64 / 514.84 ps | 98.95 / 103.59 / 113.41 ps |
| TT, 25 C | 3.3 V | min / nom / max | 463.75 / 466.61 / 471.98 ps | 96.49 / 101.24 / 111.32 ps |
| FF, 125 C | 3.6 V | min / nom / max | 437.88 / 440.86 / 446.49 ps | 99.23 / 103.91 / 113.93 ps |

All 12 runs produced valid delay and slew measurements. Raw decks, logs, and
waveforms are in `generated/` and `results/`; the machine-readable summary is
`custom_decoder_pvt.csv`.

## Dynamic tag and custom mux PVT

The sense instant is set 40 ps after a one-mismatch replica matchline crosses
50%. The pass criterion requires mismatch hit below 10% VDD and the matched
line above 80% VDD.

| Device corner | Replica fall | Eval-to-hit | Data-to-mux-out | Result |
|---|---:|---:|---:|---|
| SS, -25 C, 3.0 V | 410.92 ps | 755.38 ps | 49.54 ps | pass |
| SS, -25 C, 3.3 V | 382.48 ps | 703.38 ps | 44.78 ps | pass |
| TT, 25 C, 3.3 V | 362.85 ps | 660.70 ps | 40.77 ps | pass |
| FF, 125 C, 3.6 V | 359.78 ps | 644.33 ps | 37.92 ps | pass |

## Precharge and write-driver PVT (40 fF)

| Device corner | RBL precharge to 90% | BL write to 90% | BR write to 10% |
|---|---:|---:|---:|
| SS, -25 C, 3.0 V | 92.89 ps | 231.08 ps | 113.18 ps |
| SS, -25 C, 3.3 V | 85.35 ps | 212.58 ps | 106.76 ps |
| TT, 25 C, 3.3 V | 81.30 ps | 201.40 ps | 105.31 ps |
| FF, 125 C, 3.6 V | 78.39 ps | 195.75 ps | 110.35 ps |

## Why the custom read path is necessary

The official 9t5v0 Liberty baseline is much slower at this supply because its
cells use 5 V-tolerant devices. At hot-slow 3.0 V and max RC, the branched
standard-cell decoder is 3.34 ns and the static tag-plus-way-mux path is 5.20
ns. Those numbers are valid baseline timing, but they miss the low-latency
goal. The custom 3.3 V decoder improves the comparable worst case to 563 ps,
and the dynamic tag plus TG mux removes the long static reduction path.

## Verification completed

* Exhaustive 64-row decode on both ports.
* All four one-hot way choices on both ports, including multi-hit detection.
* GF180 gate-mapped fallback decoder/tag/mux/write-driver functional test.
* Integrated two-port slice test with independent simultaneous addresses,
  rows, tags, ways, and data.
* Custom decoder: four device/voltage points times three RC corners.
* Dynamic tag, TG mux, precharge, and write driver: four device/voltage points.
* Per-column RBL precharge GDS: 7.00 um by 7.00 um (49.00 um2), GF180-D
  DRC clean and LVS matched.
* One-bit 4:1 TG way-mux GDS: 24.0 um by 18.5 um (444.0 um2), GF180-D
  DRC clean and LVS matched.

The device-extracted leaf timings below use the transistor geometries recovered
by LVS. They include layout-dependent source/drain geometry but do not include
interconnect RC; they must not be described as RC-PEX results.

| Device corner | Extracted RBL precharge, 40 fF | Extracted TG mux, 20 fF |
|---|---:|---:|
| SS, -25 C, 3.0 V | 91.22 ps | 48.34 ps |
| SS, -25 C, 3.3 V | 83.83 ps | 43.68 ps |
| TT, 25 C, 3.3 V | 79.81 ps | 39.72 ps |
| FF, 125 C, 3.6 V | 76.92 ps | 36.91 ps |

Run everything with:

```bash
cd /home/srimanth/cache_tile
./periphery/run_periphery_checks.sh
```

Rebuild and sign off the two physical custom leaves independently with:

```bash
./periphery/layout/run_rbl_precharge_signoff.sh
./periphery/layout/run_tg_way_mux_signoff.sh
```

## Signoff boundary

The existing bitcell and compact sense-amplifier GDS cells are DRC clean and
LVS matched. The custom RBL precharge and one-bit TG mux now also have DRC-clean,
LVS-matched GDS and device-extracted PVT timing. The custom decoder, dynamic
tag comparator, write driver, multi-bit mux abutment, and their global routes
do **not** yet have placed/routed GDS or extracted interconnect RC. The current
444 um2 one-bit TG mux is a correctness-first leaf, not an area-optimal 64-bit
implementation; a multi-bit layout must share rails and control trunks before
macro integration. Consequently the 977.56 ps number remains a component-sum
budget, not final macro signoff or a co-simulated post-layout measurement.
