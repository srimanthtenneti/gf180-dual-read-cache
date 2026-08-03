# Low-latency 256 MiB, four-way, dual-read cache hierarchy

## Fixed organization

The cache contains 256 MiB of data, 32-byte lines, four ways, and two
independent 64-bit read ports.  It therefore contains 8,388,608 lines and
2,097,152 sets.  A byte address is divided as follows (bit 0 is the least
significant bit):

| Field | Address bits | Width |
|---|---:|---:|
| Byte within 64-bit beat | `[2:0]` | 3 |
| 64-bit beat within line | `[4:3]` | 2 |
| Row within local tile | `[10:5]` | 6 |
| Row-mat selection | `[12:11]` | 2 |
| Row-group selection | `[15:13]` | 3 |
| Bank selection | `[25:16]` | 10 |
| Tag | `[ADDR_W-1:26]` | `ADDR_W-26` |

This gives 1024 banks of 256 KiB each.  Inside one bank there are eight row
groups, four row mats per group, four beats per line, and four ways.  The
physical leaf is a 64-row by 64-bit tile (4096 bits, 512 bytes).  The capacity
identity is:

`1024 banks * 8 groups * 4 mats * 4 beats * 4 ways * 512 B = 256 MiB`.

## Read path chosen for minimum latency

Both ports have separate predecode, local row decode, read wordlines, read
bitlines, sense amplifiers, and output muxes.  The selected row is read from all
four ways in parallel.  There is no data-column mux between a bitcell and its
sense amplifier: a 64-bit beat has 64 local read bitlines and 64 sense
amplifiers per active way and read port.  Tag comparison occurs in parallel
with data sensing.  Four sensed way values feed a two-level 4:1 mux controlled
by the one-hot tag hit.

With the implemented 40-bit physical address interface, the tag is 14 bits.
The static fallback stores both tag polarities and uses per-bit AOI22 mismatch
detection.  Four OR4 reductions and a NOR4 produce hit.  Four buffered hit
lanes each drive only 16 data-selector bits.  The latency implementation under
development replaces this static reduction with a precharged dynamic
matchline: all 14 mismatches evaluate in parallel and a replica matchline sets
the safe sense instant.  Its complementary hit rails directly control a
one-hot transmission-gate post-sense selector.  This removes the encoder and
the two static AOI/NAND levels from the custom critical path; the AOI/NAND
selector remains the fully static fallback.

The deliberate trade is area and dynamic energy for latency.  Serial way
selection or a pre-sense column mux would save circuitry, but both add delay to
the most sensitive analog part of the read path.

## Decoder topology

The synthesizable and standard-cell fallback divides the six local row bits
into three two-bit groups.  Its measured hot-slow delay is too large for the
latency target because the installed standard cells use 5 V-tolerant devices.
The read-critical custom implementation instead uses two 3-to-8 active-high
predecoders.  A three-input final NAND combines one output from each predecoder
with tile enable, followed by a tapered inverter chain to the 64-cell RWL.

Each predecode output is replicated through four local `buf_4` branches.  A
branch drives only four final NOR inputs instead of one NAND output driving all
16.  The extra buffer stage reduces the characterized worst-corner decoder
delay enough to justify its area in this latency-first design.

The intended gate path is:

`true/complement address -> NAND3+INV predecode -> NAND3 final -> tapered INV chain -> RWL`.

Only 64 cells load a local read wordline.  The larger bank, group, mat, and beat
selection is resolved hierarchically before (and physically close to) the
local decoder.  The two ports use duplicated, geometrically matched paths so
one port cannot slow the other through a shared decoder node.

## Timing contract

The SRAM macro uses three externally generated phases per read port:

1. `precharge_n=0`: read bitlines precharge; every read wordline and sense
   enable is low.
2. `wordline_window=1`: the selected local read wordline rises and the selected
   cell develops a bitline differential relative to the tracking reference.
3. `sense_window=1`: the sense amplifier resolves; the tag hit selects one of
   four already-sensed way values.

The RTL control shell in this directory preserves this combinational critical
path.  It does not pretend that a digital delay statement is a production pulse
generator.  The final phase timing must come from extracted transient
characterization and a tracking replica path.

## Current verified physical building blocks

* 10T dual-read bitcell: 7.00 um by 9.28 um (64.96 um2), DRC clean and LVS
  matched.
* Compact single-ended latch sense amplifier: 23.0 um by 14.0 um (322 um2),
  DRC clean and LVS matched.
* Per-column read-bitline precharge: 7.0 um by 7.0 um (49.0 um2), DRC clean
  and LVS matched; it abuts the 7.0 um bitcell pitch.
* One-bit one-hot transmission-gate way selector: 24.0 um by 18.5 um
  (444.0 um2), DRC clean and LVS matched. This is the first functional leaf;
  its 64-bit form requires shared-rail/control-trunk area recovery.

The decoder, dynamic tag comparator, and write driver are implemented in RTL
and transistor schematics and have PVT characterization, but their full GDS
is still pending. RTL compilation is functional checking only; transistor
simulation, device extraction, RC extraction, DRC, and LVS are reported
separately and must not be conflated.
