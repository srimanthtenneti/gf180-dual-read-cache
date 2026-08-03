#!/usr/bin/env python3
"""Render the final GF180 sense-amplifier and replica-reference GDS cells."""

from pathlib import Path

import pya


HERE = Path(__file__).resolve().parent
LYP = Path(
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD/"
    "libs.tech/klayout/tech/gf180mcu.lyp"
)

RENDERS = (
    ("gf180_se_latch_sa.gds", "gf180_se_latch_sa.png", 2300, 1450),
    ("gf180_se_latch_sa_compact.gds", "gf180_se_latch_sa_compact.png", 2100, 1500),
    ("gf180_tracking_rbl_ref.gds", "gf180_tracking_rbl_ref.png", 1700, 1450),
)


def render(gds_name: str, png_name: str, width: int, height: int) -> None:
    app = pya.Application.instance()
    window = app.main_window()
    window.load_layout(str(HERE / gds_name), 0)
    view = window.current_view()
    view.load_layer_props(str(LYP))
    for layer_prop in view.each_layer():
        if layer_prop.source_layer == 63:  # hide the abstract cell boundary
            layer_prop.visible = False
    view.max_hier()
    view.zoom_fit()
    view.save_image(str(HERE / png_name), width, height)
    print(f"wrote {HERE / png_name}")
    window.close_current_view()


for args in RENDERS:
    render(*args)
pya.Application.instance().exit(0)
