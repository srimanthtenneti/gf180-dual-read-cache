# GF180 64x79 dual-read way-array functional verification

## Result

The available **array-core** model passes the executed functional matrix: 7,426
of 7,426 analog read observations passed.  At nominal conditions every one of
the 5,056 storage locations was written and observed through a read port.  The
weakest measured stored-zero/stored-one read-bitline separation was 0.461460 V,
against a 0.198 V requirement.

This result applies to `gf180_cache_way_array_64x79.gds`, a 64-row by 79-column
array of 5,056 dual-read 10T cells.  It is not functional signoff of the future
four-way cache macro because the decoder, write drivers, precharge, sense
amplifiers, tag comparators, and way selectors are not integrated in this GDS.

## Model and pass criterion

The testbench simulates the GF180 LVS-extracted device netlist, containing
5,056 cell instances and 50,560 MOS transistors.  It drives the array pins
directly, adds a 12 um PMOS precharge device and the stated capacitive load to
each read bitline, and samples the two independent single-ended read ports.

The written data pattern is

```text
((row * 13) XOR (column * 7) XOR (row >> 2) XOR (column >> 1)) AND 1
```

so adjacent rows, adjacent columns, and array boundaries contain both values.
For each simultaneously sensed row/port group, the pass requirement is

```text
min(RBL for stored 0) - max(RBL for stored 1) >= max(0.180 V, 0.06 * VDD)
```

and every individual RBL must be on the correct side of the midpoint between
those worst-case levels.  This analog-separation criterion is used because the
array produces a single-ended dynamic RBL level, not a rail-to-rail logic
output.

## Executed matrix

| Test | Corner / voltage | RBL load | Observations | Failures | Required separation | Minimum separation |
|---|---:|---:|---:|---:|---:|---:|
| All 64 rows x 79 columns | TT, 25 C, 3.3 V | 40 fF | 5,056 | 0 | 0.198 V | 0.461460 V |
| Boundary rows, dual read | TT, 25 C, 3.3 V | 20 fF | 158 | 0 | 0.198 V | 1.736718 V |
| Boundary rows, dual read | TT, 25 C, 3.3 V | 40 fF | 158 | 0 | 0.198 V | 1.686083 V |
| Boundary rows, dual read | TT, 25 C, 3.3 V | 80 fF | 158 | 0 | 0.198 V | 1.460518 V |
| Boundary rows, dual read | SS, -25 C, 3.0 V | 40 fF | 158 | 0 | 0.180 V | 0.927013 V |
| Boundary rows, dual read | SS, -25 C, 3.3 V | 40 fF | 158 | 0 | 0.198 V | 0.980782 V |
| Boundary rows, dual read | FF, 125 C, 3.6 V | 40 fF | 158 | 0 | 0.216 V | 1.315141 V |
| Eight repeated same-row dual-port reads | TT, 25 C, 3.3 V | 40 fF | 1,264 | 0 | 0.198 V | 0.510115 V |
| Delayed boundary-row hold/read | TT, 25 C, 3.3 V | 40 fF | 158 | 0 | 0.198 V | 1.687929 V |

The exhaustive test sequentially writes all rows before reading them.  Thus,
the final readback also detects corruption of previously written rows while
the other 63 wordlines are half-selected during later writes.  Simultaneous
different-row reads exercise both read ports independently; the repeated
same-row test exercises both ports together and checks read disturb.

Static inspection of the extracted hierarchy found exactly 5,056 unique
row/column instances, complete coverage of all 64 x 79 coordinate pairs, and
no wordline or bitline mapping errors.

## Physical and modeling boundary

- The GF180-D deep DRC run is clean.
- Both LVS circuit-pair comparisons report `Match`.  However, the LVS database
  also contains a top-level `vss` must-connect extraction error because the
  standalone array exposes supply shapes intended to be joined by higher-level
  power routing.  The simulation explicitly ties all extracted `vss` pins to
  ground.  Therefore this array should not be called standalone LVS-signoff
  clean until that physical supply connection is closed or waived at the
  integrating hierarchy.
- The simulated netlist includes extracted device geometry, but not distributed
  interconnect RC.  The explicit 20/40/80 fF RBL loads bracket capacitance; they
  do not replace routed RC extraction.
- Retention over long time scales, statistical mismatch/Monte Carlo, power-ramp
  behavior, supply noise, and the absent periphery are outside this result.

## Reproduce

Run the complete matrix with:

```bash
cd /home/srimanth/cache_tile
./macro_layout/run_way_array_full_functional.sh
```

Each case produces its generated SPICE deck, raw ngspice log, per-observation
CSV, and summary under `macro_layout/functional_way_array_64x79/`.

