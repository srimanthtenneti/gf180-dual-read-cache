#!/usr/bin/env bash
set -euo pipefail

LAYOUT_DIR="/home/srimanth/cache_tile/layout"
PDK_ROOT="/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"
KLAYOUT_ROOT="/home/srimanth/cache_tile/tools/klayout-0.30.10"
KLAYOUT_BIN="${KLAYOUT_ROOT}/usr/bin/klayout"
SIGNOFF_PY="/home/srimanth/cache_tile/.venv-signoff/bin/python"

export PATH="${KLAYOUT_ROOT}/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="${KLAYOUT_ROOT}/usr/lib/klayout${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"

"${KLAYOUT_BIN}" -b -r "${LAYOUT_DIR}/build_gf180_10t_compact.py"
"${KLAYOUT_BIN}" -b -r "${LAYOUT_DIR}/build_gf180_10t_compact_abutment.py"

"${SIGNOFF_PY}" "${PDK_ROOT}/libs.tech/klayout/tech/drc/run_drc.py" \
    --path="${LAYOUT_DIR}/gf180_10t_dualread_compact.gds" \
    --variant=D --topcell=gf180_sram10t_2r_compact --run_mode=deep \
    --run_dir="${LAYOUT_DIR}/signoff_10t_compact_drc_final_pitch" --no_offgrid \
    2>&1 | tee "${LAYOUT_DIR}/compact_drc_release.stdout.log"

"${SIGNOFF_PY}" "${PDK_ROOT}/libs.tech/klayout/tech/drc/run_drc.py" \
    --path="${LAYOUT_DIR}/gf180_10t_dualread_compact_abutment_2x2.gds" \
    --variant=D --topcell=gf180_sram10t_2r_compact_abutment_2x2 --run_mode=deep \
    --run_dir="${LAYOUT_DIR}/signoff_10t_compact_abutment_drc_final_pitch" --no_offgrid \
    2>&1 | tee "${LAYOUT_DIR}/compact_abutment_drc_release.stdout.log"

"${SIGNOFF_PY}" "${PDK_ROOT}/libs.tech/klayout/tech/lvs/run_lvs.py" \
    --layout="${LAYOUT_DIR}/gf180_10t_dualread_compact.gds" \
    --netlist="${LAYOUT_DIR}/gf180_10t_dualread_compact_lvs.spice" \
    --variant=D --topcell=gf180_sram10t_2r_compact --run_mode=deep \
    --run_dir="${LAYOUT_DIR}/signoff_10t_compact_lvs_final_pitch" \
    --lvs_sub=vss --schematic_simplify \
    2>&1 | tee "${LAYOUT_DIR}/compact_lvs_release.stdout.log"

ngspice -b -o "${LAYOUT_DIR}/compact_q0_final_pitch.log" \
    "${LAYOUT_DIR}/tb_compact_extracted_q0.spice"
ngspice -b -o "${LAYOUT_DIR}/compact_q1_final_pitch.log" \
    "${LAYOUT_DIR}/tb_compact_extracted_q1.spice"

QT_QPA_PLATFORM=offscreen "${KLAYOUT_BIN}" -z -r \
    "${LAYOUT_DIR}/render_gf180_10t_compact.py"

"${SIGNOFF_PY}" "${LAYOUT_DIR}/validate_gf180_10t_compact.py"
