#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
KLAYOUT_ROOT="/home/srimanth/cache_tile/tools/klayout-0.30.10"
KLAYOUT_BIN="$KLAYOUT_ROOT/usr/bin/klayout"
SIGNOFF_PY="/home/srimanth/cache_tile/.venv-signoff/bin/python"
export PATH="$KLAYOUT_ROOT/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="$KLAYOUT_ROOT/usr/lib/klayout${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

"$KLAYOUT_BIN" -b -r "$HERE/build_gf180_rbl_precharge.py"
"$SIGNOFF_PY" "$PDK_ROOT/libs.tech/klayout/tech/drc/run_drc.py" \
  --path="$HERE/gf180_rbl_precharge.gds" --variant=D \
  --topcell=gf180_rbl_precharge --run_mode=deep \
  --run_dir="$HERE/signoff_rbl_precharge_drc_r2" --no_offgrid
"$SIGNOFF_PY" "$PDK_ROOT/libs.tech/klayout/tech/lvs/run_lvs.py" \
  --layout="$HERE/gf180_rbl_precharge.gds" \
  --netlist="$HERE/gf180_rbl_precharge_lvs.spice" --variant=D \
  --topcell=gf180_rbl_precharge --run_mode=deep \
  --run_dir="$HERE/signoff_rbl_precharge_lvs_r2" \
  --lvs_sub=vss --schematic_simplify
python3 "$HERE/run_extracted_precharge_pvt.py"
