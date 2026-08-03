#!/usr/bin/env python3
"""Render the final compact GF180 10T GDS with the PDK layer palette."""

import pya


GDS = "/home/srimanth/cache_tile/layout/gf180_10t_dualread_compact.gds"
LYP = (
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD/"
    "libs.tech/klayout/tech/gf180mcu.lyp"
)
PNG = "/home/srimanth/cache_tile/layout/gf180_10t_dualread_compact.png"

app = pya.Application.instance()
window = app.main_window()
window.load_layout(GDS, 0)
view = window.current_view()
view.load_layer_props(LYP)
for layer_prop in view.each_layer():
    if layer_prop.source_layer == 63:
        layer_prop.visible = False
view.max_hier()
view.zoom_fit()
view.save_image(PNG, 1800, 1800)
print(f"wrote {PNG}")
app.exit(0)
