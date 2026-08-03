#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
KR="$ROOT/tools/klayout-0.30.10"
PY="$ROOT/.venv-signoff/bin/python"
export PATH="$KR/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="$KR/usr/lib/klayout${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

"$KR/usr/bin/klayout" -b -r "$HERE/build_gf180_way_array_64x79.py"
python3 "$HERE/generate_way_array_64x79_netlist.py"
"$PY" "$PDK_ROOT/libs.tech/klayout/tech/drc/run_drc.py" \
  --path="$HERE/gf180_cache_way_array_64x79.gds" --variant=D \
  --topcell=gf180_cache_way_array_64x79 --run_mode=deep \
  --run_dir="$HERE/signoff_way_array_64x79_drc" --no_offgrid
"$PY" "$PDK_ROOT/libs.tech/klayout/tech/lvs/run_lvs.py" \
  --layout="$HERE/gf180_cache_way_array_64x79.gds" \
  --netlist="$HERE/gf180_cache_way_array_64x79_lvs.spice" --variant=D \
  --topcell=gf180_cache_way_array_64x79 --run_mode=deep \
  --run_dir="$HERE/signoff_way_array_64x79_lvs" \
  --lvs_sub=vss --schematic_simplify
