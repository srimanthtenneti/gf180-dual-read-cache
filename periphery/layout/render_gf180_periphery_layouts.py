#!/usr/bin/env python3
"""Render implemented GF180 periphery cells from their current GDS files."""

from pathlib import Path
import os

import pya


HERE = Path(__file__).resolve().parent
PDK_ROOT = Path(os.environ.get(
    "GF180_PDK_ROOT",
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD",
))
LYP = PDK_ROOT / "libs.tech/klayout/tech/gf180mcu.lyp"

# GDS, cell, PNG, width, height.  Decoder GDS files contain several top cells,
# so the selected cell is explicit rather than relying on GUI load order.
RENDERS = (
    ("gf180_cache_decoder_leaves.gds", "gf180_cache_predecode3",
     "gf180_cache_predecode3.png", 1800, 1350),
    ("gf180_cache_decoder_leaves.gds", "gf180_cache_row_driver",
     "gf180_cache_row_driver.png", 2400, 1100),
    ("gf180_cache_decoder16_segments.gds", "gf180_cache_decoder16_seg0",
     "gf180_cache_decoder16_seg0.png", 1500, 2600),
    ("gf180_rbl_precharge.gds", "gf180_rbl_precharge",
     "gf180_rbl_precharge.png", 1200, 1200),
    ("gf180_tg_way_mux_bit.gds", "gf180_tg_way_mux_bit",
     "gf180_tg_way_mux_bit.png", 1800, 1400),
    ("gf180_cache_write_driver.gds", "gf180_cache_write_driver",
     "gf180_cache_write_driver.png", 2400, 1250),
    ("gf180_cache_tag_match14.gds", "gf180_cache_tag_match14",
     "gf180_cache_tag_match14.png", 2800, 1100),
)


def render(gds_name: str, cell_name: str, png_name: str,
           width: int, height: int) -> None:
    app = pya.Application.instance()
    window = app.main_window()
    window.load_layout(str(HERE / gds_name), 0)
    view = window.current_view()
    cell_index = view.active_cellview().layout().cell_by_name(cell_name)
    if cell_index < 0:
        raise RuntimeError(f"cell {cell_name} not found in {gds_name}")
    view.select_cell(cell_index, 0)
    view.load_layer_props(str(LYP))
    for layer_prop in view.each_layer():
        if layer_prop.source_layer == 63:  # hide abstract cell boundary
            layer_prop.visible = False
    view.max_hier()
    view.zoom_fit()
    output = HERE / png_name
    view.save_image(str(output), width, height)
    print(f"wrote {output}")
    window.close_current_view()


for args in RENDERS:
    render(*args)
pya.Application.instance().exit(0)
