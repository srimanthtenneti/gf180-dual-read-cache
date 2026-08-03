# GF180 four-way dual-read cache

This repository is a transistor-level GF180MCU-D implementation study for a
read-optimized, four-way set-associative cache with **two independent 64-bit
read ports**, one write port, and 32-byte cache lines. The architectural target
is a 256 MiB hierarchy. Physical design is developed and verified as repeatable
2 KiB local macros.

> **Status:** the bitcell, sense amplifier, decoder, precharge, write driver,
> tag comparator, one-bit way mux, and one complete 64x79 storage-way array have
> physical implementations and block-level verification. The complete routed
> four-way macro is not yet top-level LVS/PEX or tapeout clean.

## Architecture at a glance

| Property | Value |
|---|---:|
| Technology | GF180MCU-D, 3.3 V devices |
| Data capacity target | 256 MiB |
| Associativity | 4 ways |
| Cache-line size | 32 bytes |
| Read interface | Two independent 64-bit ports |
| Write interface | One 64-bit port with mask |
| Local rows | 64 per way |
| Columns per physical way | 64 data + 14 tag + 1 valid = 79 |
| Local four-way data capacity | 2 KiB |
| Address width used | 40 bits |
| Tag width | 14 bits |

The 256 MiB hierarchy is composed as:

```text
1024 banks x 8 row groups x 4 row mats x 4 beat slices x 2 KiB = 256 MiB
```

| Address bits | Function |
|---|---|
| `[2:0]` | Byte within a 64-bit beat |
| `[4:3]` | One of four beats in the 32-byte line |
| `[10:5]` | One of 64 rows in a local macro |
| `[12:11]` | Row-mat selection |
| `[15:13]` | Row-group selection |
| `[25:16]` | One of 1024 banks |
| `[39:26]` | 14-bit tag |

```mermaid
flowchart LR
    A[40-bit address] --> H[Bank / group / mat / beat selection]
    H --> D0[Read decoder 0]
    H --> D1[Read decoder 1]
    H --> DW[Write decoder]
    D0 --> R0[RWL0]
    D1 --> R1[RWL1]
    DW --> WWL[Write WL]
    P[Precharge] --> AR[Four 10T way arrays]
    R0 --> AR
    R1 --> AR
    WWL --> AR
    AR --> SA[Single-ended sense amplifiers]
    A --> TC[Parallel tag comparators]
    SA --> M[One-hot 4:1 TG way mux]
    TC --> M
    M --> Q[64-bit data + hit + multi-hit]
```

## Design methodology

1. **Partition the capacity hierarchically.** A small 64-row local slice keeps
   wordlines short. Banks, groups, mats, and beat selection are resolved before
   the local row decode.
2. **Decouple reads from storage.** A 10T cell adds a separate two-transistor
   read stack for each port, permitting unrelated simultaneous reads with much
   lower read-disturb sensitivity than a shared 6T read path.
3. **Read all four ways in parallel.** Data sensing and tag comparison proceed
   together. A one-hot post-sense transmission-gate mux selects the matching
   way. This spends area and dynamic energy to minimize latency.
4. **Use custom 3.3 V critical-path circuits.** The installed 5 V-tolerant
   standard-cell baseline is too slow for the target. Custom predecode, tapered
   wordline drive, dynamic tag matching, sensing, and TG selection are used.
5. **Match the bitcell pitch.** The bitcell is 7 um wide; precharge is also
   7 um wide so it can abut each column without pitch expansion.
6. **Optimize layout without changing device intent.** Diffusion sharing,
   device folding, mirrored regenerative halves, shared wells, and shared
   routing trunks recover area while preserving the characterized W/L values.
7. **Verify in increasing levels of realism.** RTL function is followed by
   transistor simulation, GF180-D DRC, LVS circuit comparison, device-extracted
   simulation, PVT/load/RC brackets, and finally top-level routed PEX. The last
   integration stage remains open.

## Concrete use case: an LLM KV hot-block cache

A practical use for this design is a **small on-chip cache for frequently used
key/value (KV) blocks** beside an LLM attention engine. HBM or external DRAM
still stores the complete KV state; one or more instances of this macro retain
the token blocks that the accelerator is consuming now or expects to consume
next. This is a better fit for the present 2 KiB local macro than treating it as
the complete KV store, which can be hundreds of MiB or several GiB for a real
model and context.

```mermaid
flowchart LR
    Q[Attention address generator] --> C[Four-way KV hot-block cache]
    H["HBM / DRAM<br/>complete KV state"] -->|miss fill: four 64-bit beats| C
    C -->|miss request| H
    C -->|read port 0: current K beat| K[Q x K stage]
    C -->|read port 1: next K or V beat| V[Prefetch / V pipeline]
    N[Newly generated K / V data] -->|one 64-bit write port| C
```

The cache controller forms an address from the layer, attention head,
sequence, token block, and 64-bit beat. The exact field encoding may be changed
by the accelerator's address generator; the cache only requires a stable
mapping to bank, set, tag, and beat. The four ways reduce conflict misses when
several sequences, heads, or paged-attention blocks map to the same local set.

A representative access proceeds as follows:

1. The scheduler issues up to two independent KV addresses, one on each read
   port.
2. Each port decodes its local row. All four ways are sensed while their tags
   are compared in parallel.
3. On a hit, the matching way returns one 64-bit beat. The two ports can
   therefore return **128 payload bits per cache cycle in aggregate** when both
   hit; this statement is an interface rate, not a signed-off clock-frequency
   or bandwidth claim.
4. On a miss, the controller requests the 32-byte block from HBM/DRAM and fills
   it through four 64-bit write beats before, or while, retrying the read.
5. As the model generates a new token, its K or V data is inserted through the
   write port. Same-row read/write hazards must be detected and stalled or
   bypassed by the controller.

Read port 0 can continuously supply the current K block for the `Q x K` dot
product. Read port 1 can independently prefetch the next K block or fetch a V
beat for another pipelined attention tile. The benefit is concurrency between
attention work and data preparation; the two ports do not imply that every K
and V operand for an entire token is delivered in one cycle. The `multi-hit`
output should be treated as an integrity fault because a set must not contain
two valid copies of the same tag.

This organization is most useful for sliding-window attention, paged
attention, shared prefixes, and multi-sequence batching, where recently used
blocks are likely to be reused but their locations are not perfectly
predictable. It can reduce HBM transactions and hide part of the memory latency
while providing a physically local, deterministic interface to the compute
pipeline.

| Workload or control model | Better local-memory organization |
|---|---|
| Irregular, paged, or shared KV blocks | This four-way tagged cache |
| Fully deterministic compiler-managed tiling | A tagless banked scratchpad |

For an accelerator product, the local macro would normally be replicated into
banks and given a wider 256- to 1024-bit interface. A complete implementation
also needs a miss-status/fill engine, replacement policy, DMA connection,
parity or ECC, read/write hazard handling, optional KV quantization, and
top-level PEX, timing, power, and reliability signoff. The current GF180 design
is therefore a transistor-level prototype and hierarchy building block—not a
drop-in, model-scale KV-cache subsystem.

## Read and write operation

Each read port has independent decode, RWL, RBL, sense, tag, and mux paths.

1. Drive `precharge_n=0` while every RWL and sense enable is low.
2. Release precharge and assert one selected RWL.
3. A stored one discharges its single-ended RBL; a stored zero keeps it near
   precharge. The other read port may select a different row at the same time.
4. At the characterized sense instant, compare RBL with a PVT-tracking replica
   and regenerate a rail-to-rail result.
5. Compare all four stored tags in parallel and use the one-hot hit rails to
   select one already-sensed 64-bit word.

Writes use differential `BL/BR` and a separate write wordline. Read-during-write
to the same physical row is intentionally unspecified and must be interlocked
by the cache controller.

## 10T dual-read bitcell

<p align="center">
  <img src="layout/gf180_10t_dualread_compact.png" width="480" alt="Compact GF180 10T dual-read bitcell layout">
</p>

The cell contains a differential storage/write core plus two independent,
single-ended, two-transistor read stacks. `RBL0/RWL0` and `RBL1/RWL1` are
electrically separate; `BL/BR/WL` are shared by the write port.

| Characteristic | Result |
|---|---:|
| Devices | 10 MOSFETs |
| Boundary | 7.00 x 9.28 um |
| Area | 64.96 um2 |
| Reduction from first floorplan | 86.9% |
| Full GF180-D DRC | Clean |
| 2x2 abutment DRC | Clean |
| LVS circuit comparison | Match* |

The one-way extracted array built from this cell passes all 5,056-cell nominal
readbacks and the PVT/load/read-disturb checks summarized below.

## Single-ended latch sense amplifier

<p align="center">
  <img src="sense_amp/layout/gf180_se_latch_sa_compact.png" width="520" alt="Compact GF180 single-ended latch sense amplifier layout">
</p>

The selected 11-transistor clocked latch samples `RBL` against `RBL_REF`,
isolates the bitlines during regeneration, and uses output inverters so the
external load does not disturb the regenerative nodes. `DOUT=1` corresponds
to a stored one that discharged the selected RBL.

| Characteristic | Result |
|---|---:|
| Boundary | 23.0 x 14.0 um |
| Area | 322 um2 |
| Tail NMOS | 12 um / 0.28 um, six fingers |
| Latch NMOS / PMOS | 2 um / 4 um |
| Output load tested | 20 fF |
| RBL load tested | 40 fF |
| Full GF180-D DRC | Clean |
| LVS circuit comparison | Match* |

Integrated extracted-bitcell results use sense enable 120 ps after RWL reaches
50%:

| Device corner | RWL-to-DOUT 90% | Q=1 margin | Q=0 margin |
|---|---:|---:|---:|
| SS, -25 C | 417.94 ps | 97.98 mV | 161.95 mV |
| TT, 25 C | 390.55 ps | 102.26 mV | 165.99 mV |
| FF, 125 C | 377.77 ps | 132.50 mV | 130.04 mV |

## Tracking read-bitline reference

<p align="center">
  <img src="sense_amp/layout/gf180_tracking_rbl_ref.png" width="360" alt="GF180 tracking read-bitline reference layout">
</p>

The reference uses two series read devices at 0.47 um width, approximately 67%
of the bitcell's 0.70 um read-stack strength. This setting balanced the stored-0
and stored-1 margins across the deterministic SS/TT/FF anchor corners.

| Characteristic | Result |
|---|---:|
| Devices | 2 MOSFETs |
| Boundary | 8.5 x 7.0 um |
| Area | 59.5 um2 |
| Full GF180-D DRC | Clean |
| LVS circuit comparison | Match* |

## Read-bitline precharge

<p align="center">
  <img src="periphery/layout/gf180_rbl_precharge.png" width="360" alt="GF180 read-bitline precharge layout">
</p>

A 12 um / 0.28 um PMOS precharges one single-ended 40 fF RBL. Its 7 um width
matches one bitcell column.

| Corner | Device-extracted precharge to 90% |
|---|---:|
| SS, -25 C, 3.0 V | 91.22 ps |
| SS, -25 C, 3.3 V | 83.83 ps |
| TT, 25 C, 3.3 V | 79.81 ps |
| FF, 125 C, 3.6 V | 76.92 ps |

Boundary: **7.0 x 7.0 um, 49.0 um2**. GF180-D DRC is clean and LVS comparison
is a match.

## Custom row decoder

<p align="center">
  <img src="periphery/layout/gf180_cache_predecode3.png" width="360" alt="GF180 3-to-8 predecoder layout">
  <img src="periphery/layout/gf180_cache_row_driver.png" width="480" alt="GF180 tapered row-driver layout">
</p>

Two active-high 3-to-8 predecoders cover the six local row-address bits. Their
outputs are locally buffered into final three-input decode gates and tapered
inverters. Four 16-row segments implement a complete 64-row decoder while
limiting predecode fanout and wordline RC.

<p align="center">
  <img src="periphery/layout/gf180_cache_decoder16_seg0.png" width="390" alt="One GF180 16-row decoder segment layout">
</p>

| Physical block | Boundary | Area |
|---|---:|---:|
| 3-to-8 predecoder | 22 x 16 um | 352 um2 |
| Tapered row-driver leaf | 50 x 20 um | 1,000 um2 |
| One 16-row segment | 190 x 390 um | 74,100 um2 |

The following device-extracted delays include a modeled 448 um M3 RWL, 64
measured access-gate loads, and the stated maximum wire-RC bracket:

| Corner | Address-to-far-RWL | RWL 10-90 slew |
|---|---:|---:|
| SS, -25 C, 3.0 V, max RC | 562.93 ps | 117.82 ps |
| SS, -25 C, 3.3 V, max RC | 514.37 ps | 111.25 ps |
| TT, 25 C, 3.3 V, max RC | 471.53 ps | 109.20 ps |
| FF, 125 C, 3.6 V, max RC | 446.05 ps | 111.79 ps |

Decoder leaves and all four segments are GF180-D DRC clean; circuit-pair LVS
comparisons match.*

## Differential write driver

<p align="center">
  <img src="periphery/layout/gf180_cache_write_driver.png" width="650" alt="GF180 differential tri-state write-driver layout">
</p>

The tri-state driver forces complementary `BL/BR` levels when enabled and
releases both bitlines outside the write window. The critical physical test
uses the extracted driver and extracted 10T storage cell at SS, -25 C, 3.3 V
with 40 fF on each write bitline.

| Characteristic | Result |
|---|---:|
| Boundary | 52 x 24 um |
| Area | 1,248 um2 |
| Write-zero storage-node crossing | 113.70 ps |
| Write-one storage-node crossing | 177.84 ps |
| Full GF180-D DRC | Clean |
| LVS circuit comparison | Match* |

## Fourteen-bit dynamic tag comparator

<p align="center">
  <img src="periphery/layout/gf180_cache_tag_match14.png" width="900" alt="GF180 14-bit dynamic tag comparator layout">
</p>

All 14 true/complement query bits evaluate a dynamic dual-rail matchline in
parallel. Valid gating suppresses hits for invalid entries. A one-mismatch
replica establishes a safe evaluation point instead of a fixed digital delay.

| Characteristic at SS, -25 C, 3.3 V | Result |
|---|---:|
| Boundary | 265 x 92 um |
| Area | 24,380 um2 |
| Exact-match output | 3.300 V |
| One-bit-mismatch output | 0.254 V |
| Invalid-entry output | 3.58 mV |
| Mismatch evaluation-to-hit crossing | 611.18 ps |
| Full GF180-D DRC | Clean |
| LVS circuit comparison | Match* |

## One-hot transmission-gate way mux

<p align="center">
  <img src="periphery/layout/gf180_tg_way_mux_bit.png" width="520" alt="GF180 one-bit four-way transmission-gate mux layout">
</p>

Four complementary-control transmission gates share one output node. The tag
hit rails select exactly one already-sensed way without an encoder or static
AOI reduction in the data path. Two 64-bit banks are required for the complete
two-read-port macro; the current leaf is a correctness-first one-bit layout.

| Corner, 20 fF output load | Device-extracted data-to-Q 50% |
|---|---:|
| SS, -25 C, 3.0 V | 48.34 ps |
| SS, -25 C, 3.3 V | 43.68 ps |
| TT, 25 C, 3.3 V | 39.72 ps |
| FF, 125 C, 3.6 V | 36.91 ps |

Boundary: **24.0 x 18.5 um, 444 um2**. GF180-D DRC is clean and the LVS
circuit comparison matches.* Shared rails and control trunks should recover
substantial area in the final 64-bit banks.

## Complete 64x79 one-way storage array

<p align="center">
  <img src="macro_layout/gf180_cache_way_array_64x79.png" width="720" alt="GF180 64-row by 79-column storage-way array layout">
</p>

The array integrates 64 rows by 64 data, 14 tag, and one valid column. It
exposes independent `RWL0/RBL0` and `RWL1/RBL1` networks, differential write
bitlines, write wordlines, and M5 supply trunks.

| Characteristic | Result |
|---|---:|
| Boundary | 565.00 x 593.92 um |
| Area | 0.335565 mm2 |
| 10T cells | 5,056 |
| MOSFETs | 50,560 |
| Full GF180-D DRC | Clean |
| LVS circuit-pair comparisons | Match* |
| Extracted-device functional observations | 7,426 / 7,426 pass |
| Weakest observed RBL separation | 461.46 mV |
| Requirement at that condition | 198 mV |

Verification covers every storage location at nominal conditions, half-select
integrity, simultaneous different-row dual reads, same-row dual-port reads,
eight repeated read-disturb cycles, delayed hold/read, SS/TT/FF anchors, and
20/40/80 fF RBL loads.

## Component timing budget

Data sensing and tag comparison run in parallel. Using current block-level
device-extracted values and the modeled maximum RWL-RC bracket gives:

| Corner | Decoder | Cell + sense | TG mux | Component sum |
|---|---:|---:|---:|---:|
| SS, -25 C, 3.3 V | 514.37 ps | 417.94 ps | 43.68 ps | **976.00 ps** |
| TT, 25 C, 3.3 V | 471.53 ps | 390.55 ps | 39.72 ps | **901.80 ps** |
| FF, 125 C, 3.6 V | 446.05 ps | 377.77 ps | 36.91 ps | **860.72 ps** |

These are sums of separately simulated components, not an end-to-end routed
macro measurement. Only the decoder number includes a modeled distributed
wordline-RC bracket; other block tests use explicit lumped loads.

## Four-way placement baseline

<p align="center">
  <img src="macro_layout/gf180_cache_4way_2r_local_tile_floorplan.png" width="620" alt="GF180 four-way dual-read placement baseline">
</p>

The 1570 x 3335.5 um, 5.2367 mm2 GDS is a latency-first **placement baseline**
using an earlier 64-data-column organization. Its full-chip GF180-D DRC is
clean, but top-level electrical routing and LVS are absent. It must not be
treated as the completed 79-column data+tag+valid macro or as a final area.

## Verification ladder and signoff boundary

| Level | Current evidence |
|---|---|
| RTL | Address partition, exhaustive local decode, dual reads, four way choices, hit/multi-hit, and write behavior |
| Transistor schematic | Read, write, sense, precharge, tag, and mux functional simulations |
| Layout legality | GF180MCU-D DRC-clean GDS for the implemented leaves, array, and placement baseline |
| LVS | Circuit-pair comparisons match; see VSS condition below |
| Extracted-device simulation | Recovered device geometry plus explicit loads; deterministic PVT/load results |
| Distributed interconnect RC | Modeled for decoder wordline; not yet extracted for the integrated macro |
| Full macro signoff | Not complete |

`*` Several LVS databases report matching circuit pairs and also a top-level
`vss` must-connect extraction error. Separate ground shapes are intended to be
joined by higher-level power routing. Until that physical connection is closed
and top-level LVS is rerun, these blocks should be described as **LVS circuit
comparison matched**, not standalone LVS-signoff clean.

Still required before a silicon-ready claim:

- integrate all four 79-column ways and all periphery;
- route wordlines, bitlines, controls, replica paths, outputs, VDD, and VSS;
- close the VSS must-connect condition and run top-level LVS;
- extract distributed interconnect RC from the final routed GDS;
- run end-to-end extracted read, write, miss, multi-hit, and simultaneous dual-read tests;
- characterize SS/TT/FF voltage/RC corners on the integrated macro;
- run cell-mismatch, sense-offset, and Monte Carlo yield analysis;
- check power-up, supply noise, long retention, EM/IR, and antenna constraints.

## Engineering learnings

The following conclusions come from the implemented GF180 blocks and the
verification evidence above. They are design lessons, not additional signoff
claims.

### Architecture

- **Independent read ports require independent paths.** Adding a second read
  stack to the 10T cell is only part of the solution. Each port also needs its
  own RWL decode, RBL, precharge, sense timing, and output path; otherwise a
  shared peripheral becomes the true throughput limit.
- **Decoupled read stacks greatly simplify read stability.** The storage nodes
  are not directly disturbed by an asserted read wordline. This allowed
  simultaneous same-row and different-row reads, repeated read-disturb tests,
  and half-select checks to pass in the current extracted-device matrix. The
  cost is four extra transistors per cell plus duplicated read routing.
- **Parallel way access is a deliberate latency-for-energy trade.** Sensing all
  four ways while comparing tags removes a serial tag-then-data step, but it
  activates four arrays to return one matching word. Way prediction or a
  sequential lookup could reduce dynamic energy if the application can accept
  an extra stage or occasional replay.
- **A single write port still needs explicit scheduling.** Two reads can
  proceed independently, but a same-row read/write collision is not inherently
  resolved by the cell. The controller must stall, forward, or define the
  returned value.
- **Small local arrays are easier to drive and characterize.** The 64-row slice
  limits wordline and bitline length; the 256 MiB target is obtained by banking
  these slices rather than building one monolithic array. The bank-selection
  and interconnect hierarchy must eventually be included in the latency and
  power budget.

### Circuit and layout

- **Bitcell pitch becomes a hard physical interface.** Matching the precharge
  cell to the 7 um bitcell width avoids column-pitch expansion. Decoder,
  sensing, write, tag, and mux placement should likewise be planned from array
  pitch and routing demand, not optimized as unrelated rectangles.
- **Critical paths benefited from custom 3.3 V circuits.** In this environment,
  the available 5 V-tolerant standard-cell baseline did not meet the intended
  latency. Custom predecode, tapered wordline drive, sensing, dynamic tag
  comparison, and transmission-gate selection produced a block-level component
  sum of 860.72 to 976.00 ps across the characterized anchors. That sum is a
  useful budget, not a routed-macro timing result.
- **A tracking reference is only useful when timing tracks too.** The replica
  RBL helps the sense amplifier follow process, voltage, temperature, and load,
  but precharge release, wordline assertion, reference development, and sense
  enable must remain ordered with margin. Extracted control-net skew can undo
  the benefit of a well-matched replica circuit.
- **Leaf compaction does not predict final macro area.** Diffusion sharing,
  folding, and shared routing recovered substantial block area, but the final
  size will be dominated by array tiling, power delivery, control routing,
  pin access, and spacing between repeated structures. The 5.2367 mm2 GDS is
  therefore retained as a placement experiment, not advertised as the final
  four-way macro area.
- **Power connectivity must be designed across hierarchy boundaries.** A block
  may be geometrically DRC clean and have matching extracted circuit pairs
  while still failing the top-level `vss` must-connect requirement. Higher-level
  VDD/VSS straps and legal connection points need to be part of the floorplan,
  not left as a post-layout repair.

### Verification

- **DRC, LVS, extraction, and functional simulation answer different
  questions.** DRC checks geometry, LVS compares connectivity, extracted-device
  simulation exercises recovered transistors, and PEX adds the routed
  interconnect parasitics that determine final delay. Passing one level cannot
  substitute for the next.
- **Exhaustive local tests found more than a few directed vectors would.** The
  64x79 one-way array was checked across all 5,056 storage locations and 7,426
  extracted-device observations, including dual-port, disturb, hold, PVT, and
  load cases. Exhaustive testing is practical at this hierarchy level and
  should be preserved as ways and banks are integrated.
- **Report margin, not only pass/fail.** The weakest observed RBL separation was
  461.46 mV against a 198 mV requirement. Keeping both values makes regression
  visible before a test crosses the failure threshold.
- **Mixed PVT anchors do not isolate temperature dependence.** The current
  anchors change process, voltage, and temperature together. They bracket named
  operating cases, but a separate one-variable sweep is required to attribute
  a change specifically to temperature, supply, or process.
- **Explicit lumped loads are a stepping stone, not final RC evidence.** They
  are valuable for sensitivity and bracketing, while only the fully routed
  macro PEX can expose coupling, control skew, asymmetric routes, and the real
  distributed wordline/bitline behavior.
- **Deterministic corners do not establish yield.** The remaining Monte Carlo
  work is necessary to measure bitcell mismatch, sense-amplifier offset, and
  low-probability failures. Nominal and SS/TT/FF success should not be converted
  into a yield claim.

## Source and evidence map

| Area | Primary files |
|---|---|
| Architecture and contract | [`periphery/ARCHITECTURE.md`](periphery/ARCHITECTURE.md), [`macro_layout/COMPLETE_MACRO_SPEC.md`](macro_layout/COMPLETE_MACRO_SPEC.md) |
| RTL and testbenches | [`rtl/`](rtl/), [`tb/`](tb/) |
| 10T cell | [`transistor/`](transistor/), [`layout/`](layout/) |
| Sense amplifier/reference | [`sense_amp/`](sense_amp/) |
| Decoder/precharge/tag/mux/write | [`periphery/`](periphery/) |
| 64x79 array and floorplan | [`macro_layout/`](macro_layout/) |
| Current physical status | [`macro_layout/STATUS.md`](macro_layout/STATUS.md) |
| Array verification | [`macro_layout/WAY_ARRAY_FUNCTIONAL_VERIFICATION.md`](macro_layout/WAY_ARRAY_FUNCTIONAL_VERIFICATION.md) |

## Reproduce

Run the RTL smoke test:

```bash
iverilog -g2012 -s cache_tile_tb -o /tmp/cache_tile_tb \
  rtl/cache_tile_4way_2r.sv tb/cache_tile_tb.sv
vvp /tmp/cache_tile_tb
```

Run the periphery checks and PVT characterization:

```bash
./periphery/run_periphery_checks.sh
```

Run the complete one-way extracted-device functional matrix:

```bash
./macro_layout/run_way_array_full_functional.sh
```

Rebuild and check the current 64x79 array:

```bash
./macro_layout/run_way_array_64x79_signoff.sh
```

Regenerate the periphery images from the current GDS files:

```bash
QT_QPA_PLATFORM=offscreen \
LD_LIBRARY_PATH="$PWD/tools/klayout-0.30.10/usr/lib/klayout" \
  "$PWD/tools/klayout-0.30.10/usr/bin/klayout" -z \
  -r periphery/layout/render_gf180_periphery_layouts.py
```

The signoff scripts require a local GF180MCU-D PDK and KLayout 0.30.10-compatible
Python bindings. Machine-local tool binaries and virtual environments are
intentionally excluded from version control.
