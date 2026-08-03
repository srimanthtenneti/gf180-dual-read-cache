#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
KR="/home/srimanth/cache_tile/tools/klayout-0.30.10"; KB="$KR/usr/bin/klayout"; PY="/home/srimanth/cache_tile/.venv-signoff/bin/python"
export PATH="$KR/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"; export LD_LIBRARY_PATH="$KR/usr/lib/klayout${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
"$KB" -b -r "$HERE/build_gf180_tg_way_mux_bit.py"
"$PY" "$PDK_ROOT/libs.tech/klayout/tech/drc/run_drc.py" --path="$HERE/gf180_tg_way_mux_bit.gds" --variant=D --topcell=gf180_tg_way_mux_bit --run_mode=deep --run_dir="$HERE/signoff_tg_mux_drc_r1" --no_offgrid
"$PY" "$PDK_ROOT/libs.tech/klayout/tech/lvs/run_lvs.py" --layout="$HERE/gf180_tg_way_mux_bit.gds" --netlist="$HERE/gf180_tg_way_mux_bit_lvs.spice" --variant=D --topcell=gf180_tg_way_mux_bit --run_mode=deep --run_dir="$HERE/signoff_tg_mux_lvs_r1" --lvs_sub=vss --schematic_simplify
python3 "$HERE/run_extracted_tg_mux_pvt.py"
