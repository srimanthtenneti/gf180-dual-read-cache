#!/usr/bin/env bash
set -euo pipefail

LAYOUT_DIR="/home/srimanth/cache_tile/layout"
PDK_ROOT="/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"
KLAYOUT_ROOT="/home/srimanth/cache_tile/tools/klayout-0.30.10"
KLAYOUT_BIN="${KLAYOUT_ROOT}/usr/bin/klayout"
SIGNOFF_PY="/home/srimanth/cache_tile/.venv-signoff/bin/python"

if [[ ! -x "${KLAYOUT_BIN}" ]]; then
    echo "Missing project-local KLayout 0.30.10: ${KLAYOUT_BIN}" >&2
    exit 2
fi
if [[ ! -x "${SIGNOFF_PY}" ]]; then
    echo "Missing project-local signoff Python environment: ${SIGNOFF_PY}" >&2
    exit 2
fi

export GF180_PDK_ROOT="${PDK_ROOT}"
export PATH="${KLAYOUT_ROOT}/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="${KLAYOUT_ROOT}/usr/lib/klayout${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"

"${KLAYOUT_BIN}" -b -r "${LAYOUT_DIR}/build_gf180_10t_klayout.py"

"${SIGNOFF_PY}" "${PDK_ROOT}/libs.tech/klayout/tech/drc/run_drc.py" \
    --path="${LAYOUT_DIR}/gf180_10t_dualread_klayout.gds" \
    --variant=D \
    --topcell=gf180_sram10t_2r \
    --run_mode=deep \
    --run_dir="${LAYOUT_DIR}/signoff_10t_drc_final" \
    --no_offgrid

"${SIGNOFF_PY}" "${PDK_ROOT}/libs.tech/klayout/tech/lvs/run_lvs.py" \
    --layout="${LAYOUT_DIR}/gf180_10t_dualread_klayout.gds" \
    --netlist="${LAYOUT_DIR}/gf180_10t_dualread_lvs.spice" \
    --variant=D \
    --topcell=gf180_sram10t_2r \
    --run_mode=deep \
    --run_dir="${LAYOUT_DIR}/signoff_10t_lvs_final" \
    --lvs_sub=vss \
    --schematic_simplify

ngspice -b -o "${LAYOUT_DIR}/extracted_q0.log" "${LAYOUT_DIR}/tb_extracted_q0.spice"
ngspice -b -o "${LAYOUT_DIR}/extracted_q1.log" "${LAYOUT_DIR}/tb_extracted_q1.spice"

QT_QPA_PLATFORM=offscreen "${KLAYOUT_BIN}" -z -r "${LAYOUT_DIR}/render_gf180_10t.py"

echo "GF180 10T KLayout flow completed."
echo "GDS: ${LAYOUT_DIR}/gf180_10t_dualread_klayout.gds"
echo "DRC: ${LAYOUT_DIR}/signoff_10t_drc_final"
echo "LVS: ${LAYOUT_DIR}/signoff_10t_lvs_final"
echo "Q=0 simulation: ${LAYOUT_DIR}/extracted_q0.log"
echo "Q=1 simulation: ${LAYOUT_DIR}/extracted_q1.log"
echo "Rendered layout: ${LAYOUT_DIR}/gf180_10t_dualread_klayout.png"
