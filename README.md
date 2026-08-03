# GF180 four-way dual-read cache

This repository contains a transistor-level GF180MCU-D implementation study
for a read-optimized, four-way set-associative cache with two independent
64-bit read ports and one write port. The architectural target is a 256 MiB
hierarchy with 32-byte cache lines. Physical implementation is developed and
verified as repeatable 2 KiB local macros.

## Current implementation

- Compact 10T dual-read bitcell: 7.00 um x 9.28 um.
- Compact 11-transistor single-ended latch sense amplifier.
- Custom 64-row decoder, RBL precharge, differential write driver,
  14-bit dynamic tag comparator, and one-hot transmission-gate way mux.
- One complete 64-row x 79-column storage-way array containing 5,056 cells.
- RTL models for address partitioning, four-way lookup, simultaneous dual
  reads, hit/multi-hit handling, masked writes, and analog phase control.

The one-way array passes 7,426 of 7,426 extracted-device functional
observations. Its current GDS is GF180-D DRC clean and its LVS circuit pairs
match, with a documented top-level VSS must-connect integration condition.

The complete four-way routed macro is **not** tapeout ready. Top-level routing,
power closure, LVS, distributed RC extraction, integrated PVT simulation, and
Monte Carlo/yield analysis remain.

## Documentation

- [`macro_layout/COMPLETE_MACRO_SPEC.md`](macro_layout/COMPLETE_MACRO_SPEC.md):
  final local-macro interface and acceptance criteria.
- [`periphery/ARCHITECTURE.md`](periphery/ARCHITECTURE.md): 256 MiB hierarchy,
  address mapping, read path, and decoder organization.
- [`periphery/RESULTS.md`](periphery/RESULTS.md): characterized timing tables.
- [`macro_layout/STATUS.md`](macro_layout/STATUS.md): current physical status.
- [`macro_layout/WAY_ARRAY_FUNCTIONAL_VERIFICATION.md`](macro_layout/WAY_ARRAY_FUNCTIONAL_VERIFICATION.md):
  exhaustive array-core verification and limitations.

## Useful entry points

Run the RTL smoke test:

```bash
iverilog -g2012 -s cache_tile_tb -o /tmp/cache_tile_tb \
  rtl/cache_tile_4way_2r.sv tb/cache_tile_tb.sv
vvp /tmp/cache_tile_tb
```

Run periphery checks:

```bash
./periphery/run_periphery_checks.sh
```

Re-run the full one-way extracted-device functional matrix:

```bash
./macro_layout/run_way_array_full_functional.sh
```

Rebuild and sign off the 64x79 way-array GDS:

```bash
./macro_layout/run_way_array_64x79_signoff.sh
```

The signoff scripts expect a local GF180MCU-D PDK installation and KLayout
0.30.10-compatible Python bindings. Local virtual environments and tool
binaries are intentionally excluded from version control.
