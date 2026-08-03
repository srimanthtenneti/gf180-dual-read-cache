# Complete GF180 local cache-macro contract

## Scope

The physical target is one self-contained local cache macro, not the full
256 MiB hierarchy.  It contains four ways, 64 rows per way, one 64-bit beat
per row, two independent read ports, and one write port.  Replication of this
verified local macro implements the larger bank/group/mat hierarchy.

Each physical way stores 64 data bits, 14 tag bits, and one valid bit in every
row.  The complete macro therefore contains 20,224 dual-read 10T cells:

`4 ways * 64 rows * (64 data + 14 tag + 1 valid) = 20,224 cells`.

The data capacity is 2 KiB.  Tag and valid storage add 480 bytes of physical
metadata but do not change the advertised data capacity.

## Electrical interface

The hard macro uses externally timed analog phases.  Each read port receives
six true/complement row-address rails, fourteen true/complement query-tag
rails, request/tile-enable, read-bitline precharge, tag-match precharge/eval,
and sense enable.  Each port returns a 64-bit data word, hit, and multi-hit.

The write port receives six true/complement row-address rails, a two-bit
one-hot-decoded way selection, 64 data bits, 14 tag bits, a valid value, a
write mask, and complementary write enable.  Its row decoder is physically
independent from both read decoders.

Read port 0 and read port 1 may access unrelated rows simultaneously.  A write
may overlap reads to other rows.  Read-during-write to the same physical row
is intentionally unspecified and must be interlocked by the controller.

## Physical implementation

Every way has three independent 64-row decoder banks, 79 columns of 10T
storage, 79 precharge and sense lanes per read port, local write drivers,
dynamic dual-rail tag comparison, and valid gating.  Both read ports sense all
four ways in parallel.  One-hot complementary hit rails control the two
64-bit transmission-gate selector banks.

Power and ground are explicit routed nets.  Repeated labels or legal placement
alone do not count as connectivity.

## Acceptance criteria

The macro is complete only when all of the following are current and passing:

1. Full GF180MCU-D DRC on the final routed GDS.
2. Top-level LVS against the generated hierarchical transistor netlist.
3. Extracted hold, write-zero, write-one, read-zero, read-one, miss, and
   simultaneous independent dual-read tests.
4. One-hot and no-hit way-selection tests, with multi-hit detection checked.
5. Critical SS/-25 C, TT/25 C, and FF/125 C voltage/RC corners.
6. A rendered image generated from the exact GDS used for signoff.

Leaf-cell DRC/LVS or schematic-only timing does not satisfy these macro-level
criteria.
