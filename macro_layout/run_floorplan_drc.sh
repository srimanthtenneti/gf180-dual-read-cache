#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PDK_ROOT="${GF180_PDK_ROOT:-/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD}"
KLAYOUT_ROOT="$ROOT/tools/klayout-0.30.10"
KLAYOUT_BIN="$KLAYOUT_ROOT/usr/bin/klayout"
SIGNOFF_PY="$ROOT/.venv-signoff/bin/python"
RUN_DIR="$HERE/signoff_floorplan_drc_current"

export PATH="$KLAYOUT_ROOT/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="$KLAYOUT_ROOT/usr/lib/klayout${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

"$KLAYOUT_BIN" -b -r "$HERE/build_gf180_cache_4way_2r_floorplan.py"
QT_QPA_PLATFORM=offscreen "$KLAYOUT_BIN" -z \
  -r "$HERE/render_gf180_cache_floorplan.py"
"$SIGNOFF_PY" "$PDK_ROOT/libs.tech/klayout/tech/drc/run_drc.py" \
  --path="$HERE/gf180_cache_4way_2r_local_tile_floorplan.gds" \
  --variant=D --topcell=gf180_cache_4way_2r_local_tile_floorplan \
  --run_mode=deep --run_dir="$RUN_DIR" --no_offgrid
