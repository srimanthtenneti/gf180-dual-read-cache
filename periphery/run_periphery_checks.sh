#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
SC_VERILOG="$PDK_ROOT/libs.ref/gf180mcu_fd_sc_mcu9t5v0/verilog/gf180mcu_fd_sc_mcu9t5v0.v"

iverilog -g2012 -s cache_periphery_tb -o /tmp/cache_periphery_tb.vvp \
  "$ROOT_DIR/rtl/cache_local_row_decoder.sv" \
  "$ROOT_DIR/rtl/cache_local_row_decoder_2r.sv" \
  "$ROOT_DIR/rtl/cache_way_mux_2r.sv" \
  "$ROOT_DIR/tb/cache_periphery_tb.sv"
vvp /tmp/cache_periphery_tb.vvp

iverilog -g2012 -s cache_read_slice_2r_tb -o /tmp/cache_read_slice_2r_tb.vvp \
  "$ROOT_DIR/rtl/cache_address_partition.sv" \
  "$ROOT_DIR/rtl/cache_local_row_decoder.sv" \
  "$ROOT_DIR/rtl/cache_local_row_decoder_2r.sv" \
  "$ROOT_DIR/rtl/cache_way_mux_2r.sv" \
  "$ROOT_DIR/rtl/cache_read_slice_2r.sv" \
  "$ROOT_DIR/tb/cache_read_slice_2r_tb.sv"
vvp /tmp/cache_read_slice_2r_tb.vvp

iverilog -g2012 -DFUNCTIONAL -s gf180_periphery_gate_tb \
  -o /tmp/gf180_periphery_gate_tb.vvp \
  "$SC_VERILOG" \
  "$ROOT_DIR/rtl/gf180_cache_local_row_decoder.sv" \
  "$ROOT_DIR/rtl/gf180_cache_way_mux.sv" \
  "$ROOT_DIR/rtl/gf180_cache_write_driver.sv" \
  "$ROOT_DIR/rtl/gf180_cache_tag_match14.sv" \
  "$ROOT_DIR/tb/gf180_periphery_gate_tb.sv"
vvp /tmp/gf180_periphery_gate_tb.vvp

python3 "$ROOT_DIR/periphery/characterize_liberty_paths.py"
python3 "$ROOT_DIR/periphery/run_custom_decoder_pvt.py"
python3 "$ROOT_DIR/periphery/run_custom_tag_mux_pvt.py"
python3 "$ROOT_DIR/periphery/run_custom_precharge_write_pvt.py"
