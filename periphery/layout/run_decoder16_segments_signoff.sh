#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
KR="/home/srimanth/cache_tile/tools/klayout-0.30.10"
KB="$KR/usr/bin/klayout"
PY="/home/srimanth/cache_tile/.venv-signoff/bin/python"
export PATH="$KR/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="$KR/usr/lib/klayout${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

"$KB" -b -r "$HERE/build_gf180_decoder16_segments.py"
python3 "$HERE/generate_decoder16_segment_netlists.py"
for segment in 0 1 2 3; do
  cell="gf180_cache_decoder16_seg${segment}"
  "$PY" "$PDK_ROOT/libs.tech/klayout/tech/drc/run_drc.py" \
    --path="$HERE/gf180_cache_decoder16_segments.gds" --variant=D \
    --topcell="$cell" --run_mode=deep \
    --run_dir="$HERE/signoff_${cell}_drc_r0" --no_offgrid
  "$PY" "$PDK_ROOT/libs.tech/klayout/tech/lvs/run_lvs.py" \
    --layout="$HERE/gf180_cache_decoder16_segments.gds" \
    --netlist="$HERE/${cell}_lvs.spice" --variant=D --topcell="$cell" \
    --run_mode=deep --run_dir="$HERE/signoff_${cell}_lvs_r0" \
    --lvs_sub=vss --schematic_simplify
done
