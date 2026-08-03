# GF180 four-way dual-read local-tile layout status

> The earlier 64-column assembly described below is retained as a placement
> baseline.  Work on the electrically complete 79-column data+tag+valid macro
> is governed by `COMPLETE_MACRO_SPEC.md`; it must not reuse the placement-only
> GDS filename as if that file had become routed.

## Generated assembly

`gf180_cache_4way_2r_local_tile_floorplan.gds` is a transistor-level physical
floorplan for a 2 KiB local cache tile: four 64-row by 64-bit ways, two read
ports, 64-bit output width, and a shared post-sense four-way selector. The
four ways use symmetric 2x2 placement. Each way contains two fully replicated
four-segment custom row decoders, 4096 compact 10T cells, 128 precharge cells,
and 128 latch sense amplifiers. Two shared 64-bit TG-mux banks sit on opposite
edges for the two read ports.

The floorplan is 1570 um by 3335 um, or 5.23595 mm2. This is a latency-first,
correctness-first assembly and is not area optimal. Most of the current area
comes from conservatively routed custom decoder and sense/mux leaves.

## Signoff distinction

The following instantiated leaves have independent GF180-D DRC-clean and
LVS-matched evidence:

- compact 10T dual-read bitcell;
- compact single-ended latch sense amplifier;
- 7 um-pitch read-bitline precharge;
- one-bit four-way transmission-gate mux;
- custom 3-input predecode and tapered row-driver leaves;
- all four 16-row decoder segments.

The complete placed assembly passes the GF180MCU-D full-chip DRC deck in deep
mode with zero reported violations. The clean evidence is
`signoff_floorplan_drc_r2/drc_run_2026_08_03_16_03_33.log`. This proves that
the placed geometry and cell-abutment choices are design-rule legal; it does
not prove electrical connectivity.

The assembly GDS is a placement milestone, not a completed routed macro. Top-level
wordline mapping, bitline-to-sense routing, sense-to-mux routing, power mesh,
tag storage/CAM matchline, write-driver layout, control/replica routing,
top-level LVS, RC extraction, and integrated PVT simulation remain open. The
existing approximately 1 ns local read number must not be presented as timing
for this unrouted assembly.

## Complete-macro implementation progress

The differential tri-state write-driver layout is 52 um by 24 um.  The latest
GF180-D runs are DRC clean and LVS matched.  An SS/-25 C/3.3 V extracted-driver
test driving the extracted 10T devices with 40 fF on BL and BR successfully
writes both polarities.  The measured storage-node crossing delays are
113.70 ps for write zero and 177.84 ps for write one.

The dynamic 14-bit dual-rail tag comparator layout is 265 um by 92 um.  It is
also GF180-D DRC clean and LVS matched.  Its extracted SS/-25 C/3.3 V test
passes exact match, one-bit mismatch, and invalid-entry cases.  The one-bit
mismatch evaluation-to-hit crossing delay is 611.18 ps in that leaf test.

These two results close missing leaf blocks only.  The complete 20,224-cell
four-way macro has not yet reached top-level routing, LVS, PEX, or functional
signoff.

The first large hierarchical block is also complete: one 64-row by 79-column
way array containing 5,056 abutted 10T cells, unique read/write bitline and
wordline pins, and explicit M5 VDD/VSS trunks.  Its boundary is 565.00 um by
593.92 um (0.335565 mm2).  Full GF180-D DRC is clean and both LVS circuit-pair
comparisons match.  The standalone LVS database nevertheless reports a
top-level VSS must-connect extraction error for supply shapes intended to be
joined by the integrating power network, so this block is not yet standalone
LVS-signoff clean.  Extracted-device functional simulation passes 7,426 of
7,426 observations, including nominal readback of all 5,056 cells, dual-port
and read-disturb checks, and PVT/load boundary tests.  Details and limitations
are in `WAY_ARRAY_FUNCTIONAL_VERIFICATION.md`.  Decoder-to-array,
precharge/sense, write-driver, tag-comparator, and four-way selector
integration remain.

The custom decoder device layouts were also checked independently. Both leaf
cells and all four 16-row segments are DRC clean and LVS matched. With extracted
device geometry plus the modeled 448 um row-wire RC and 64 access-gate loads,
the worst measured decoder delay in the current PVT table is 562.93 ps at
SS/-25 C/3.0 V/max-RC. This is a decoder-only result, not top-macro timing.

## Reproduce

```bash
cd /home/srimanth/cache_tile
./macro_layout/run_floorplan_drc.sh
```

For independent leaf LVS/DRC regeneration, run
`periphery/layout/run_decoder_leaves_signoff.sh` and
`periphery/layout/run_decoder16_segments_signoff.sh` before the floorplan
wrapper.
